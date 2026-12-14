"""Take a consistent snapshot and preserve the collector's observed versions."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from itertools import groupby
from pathlib import Path


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def backup(source, destination):
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as live:
        with closing(sqlite3.connect(destination)) as frozen:
            live.backup(frozen, pages=256)


def initialize(db):
    db.executescript("""
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY, source_sha256 TEXT NOT NULL,
        first_ts INTEGER NOT NULL, last_ts INTEGER NOT NULL,
        config TEXT NOT NULL, started_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS snapshots (
        ts INTEGER PRIMARY KEY, interval_s INTEGER NOT NULL,
        http_status INTEGER, observation_count INTEGER NOT NULL, issue TEXT
    );
    CREATE TABLE IF NOT EXISTS versions (
        id TEXT PRIMARY KEY, story_id INTEGER NOT NULL, title TEXT NOT NULL,
        url TEXT NOT NULL, domain TEXT, first_ts INTEGER NOT NULL,
        title_hash TEXT NOT NULL, annotation_input TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS observations (
        ts INTEGER REFERENCES snapshots, story_id INTEGER NOT NULL,
        version_id TEXT NOT NULL REFERENCES versions, is_job INTEGER NOT NULL,
        PRIMARY KEY (ts, story_id)
    );
    CREATE TABLE IF NOT EXISTS run_versions (
        run_id TEXT REFERENCES runs, version_id TEXT REFERENCES versions,
        first_ts INTEGER NOT NULL, is_story INTEGER NOT NULL,
        PRIMARY KEY (run_id, version_id)
    );
    CREATE TABLE IF NOT EXISTS model_configs (
        id TEXT PRIMARY KEY, settings TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS embeddings (
        input_hash TEXT, config_hash TEXT, dimension INTEGER NOT NULL,
        vector BLOB NOT NULL, generated_at TEXT NOT NULL,
        PRIMARY KEY (input_hash, config_hash)
    );
    CREATE TABLE IF NOT EXISTS annotations (
        input_hash TEXT, config_hash TEXT, status TEXT NOT NULL,
        result TEXT, attempts TEXT NOT NULL, generated_at TEXT NOT NULL,
        PRIMARY KEY (input_hash, config_hash)
    );
    """)


def import_snapshot(db, snapshot: Path, config):
    with snapshot.open("rb") as file:
        checksum = hashlib.file_digest(file, "sha256").hexdigest()
    run_id = digest([checksum, config])
    with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro", uri=True)) as source, db:
        if source.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("Source SQLite backup failed quick_check")
        first, last = source.execute("SELECT min(ts), max(ts) FROM polls").fetchone()
        if first is None:
            raise ValueError("Source contains no polls")
        db.execute("INSERT OR IGNORE INTO runs VALUES (?, ?, ?, ?, ?, ?)",
                   (run_id, checksum, first, last, canonical(config), now()))
        rows = source.execute("""
            SELECT p.ts, p.interval_s, p.status, p.error, o.rank, o.story_id,
                   o.title, o.url, o.domain, o.is_job
            FROM polls p LEFT JOIN observations o ON p.ts = o.ts
            ORDER BY p.ts, o.rank
        """)
        for ts, group in groupby(rows, key=lambda row: row[0]):
            audit_poll(db, run_id, ts, list(group))
    return run_id


def audit_poll(db, run_id, ts, rows):
    _, interval, status, issue, *_ = rows[0]
    observations = [row[4:] for row in rows if row[4] is not None]
    ranks = [row[0] for row in observations]
    stories = {row[1] for row in observations}
    if issue is None and (status != 200 or ranks != list(range(1, 31)) or len(stories) != 30):
        issue = "Invalid or incomplete page"
    poll = (interval, status, len(observations), issue)
    prior = db.execute("""
        SELECT interval_s, http_status, observation_count, issue FROM snapshots WHERE ts = ?
    """, (ts,)).fetchone()
    if prior is not None and prior != poll:
        raise ValueError(f"Conflicting poll at timestamp {ts}")
    if prior is not None and issue is None:
        expected = {
            (story_id, digest([story_id, title, url, domain]), is_job)
            for _, story_id, title, url, domain, is_job in observations
        }
        existing = set(db.execute(
            "SELECT story_id, version_id, is_job FROM observations WHERE ts = ?", (ts,)
        ))
        if existing != expected:
            raise ValueError(f"Conflicting observations at timestamp {ts}")
    db.execute("INSERT OR IGNORE INTO snapshots VALUES (?, ?, ?, ?, ?)", (ts, *poll))
    if issue is not None:
        return
    for _, story_id, title, url, domain, is_job in observations:
        version_id = digest([story_id, title, url, domain])
        db.execute("""
            INSERT INTO versions VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET first_ts = min(first_ts, excluded.first_ts)
        """, (version_id, story_id, title, url, domain, ts, digest(title), digest([title, domain])))
        db.execute("""
            INSERT INTO run_versions VALUES (?, ?, ?, ?)
            ON CONFLICT(run_id, version_id) DO UPDATE SET
                first_ts = min(first_ts, excluded.first_ts),
                is_story = max(is_story, excluded.is_story)
        """, (run_id, version_id, ts, int(not is_job)))
        if prior is None:
            db.execute("INSERT INTO observations VALUES (?, ?, ?, ?)", (ts, story_id, version_id, is_job))


def versions_for(db, run_id):
    return db.execute("""
        SELECT v.id, v.story_id, v.title, v.url, v.domain, r.first_ts,
               v.title_hash, v.annotation_input
        FROM run_versions r JOIN versions v ON v.id = r.version_id
        WHERE r.run_id = ? AND r.is_story = 1 ORDER BY r.first_ts, v.story_id, v.id
    """, (run_id,)).fetchall()
