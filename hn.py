"""Record public Hacker News front-page snapshots. Python 3.10+."""
import argparse
import gzip
import logging
import re
import sqlite3
import time
from datetime import datetime, timezone
from http.client import HTTPException
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlsplit

HOME = "https://news.ycombinator.com/"


class FrontPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.field = None
        self.section = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get("class", "").split()
        if tag == "tr":
            self.section = self.field = None
            if "athing" in classes:
                self.rows.append(dict(id=int(a["id"]), job=int("job" in classes)))
                self.section = "story"
                self.link_pending = False
        if not self.rows:
            return
        row = self.rows[-1]
        if tag == "td" and "subtext" in classes:
            self.section = "meta"
        if self.section == "story":
            if "rank" in classes:
                self.field = "rank"
            elif "titleline" in classes:
                self.link_pending = True
            elif tag == "a" and self.link_pending:
                self.link_pending = False
                self.field = "title"
                row["url"] = urljoin(HOME, a["href"])
        elif self.section == "meta":
            if "score" in classes:
                self.field = "score"
            elif "hnuser" in classes:
                self.field = "author"
            elif "age" in classes:
                row["stamp"] = a.get("title", "")
            elif tag == "a" and a.get("href") == f"item?id={row['id']}":
                self.field = "discussion"
                row["discussion"] = ""

    def handle_data(self, data):
        if self.field:
            r = self.rows[-1]
            r[self.field] = r.get(self.field, "") + data

    def handle_endtag(self, tag):
        if tag in ("span", "a", "td", "tr"):
            self.field = None
        if tag == "tr":
            self.section = None


def parse(raw):
    page = FrontPage()
    page.feed(raw.decode("utf-8"))
    page.close()
    if len(page.rows) != 30 or len({r["id"] for r in page.rows}) != 30:
        raise ValueError("Expected 30 distinct entries")
    result = []
    for rank, r in enumerate(page.rows, 1):
        title = r["title"].strip()
        if r["rank"].strip() != f"{rank}." or not title:
            raise ValueError("Invalid rank or title")
        stamp = r["stamp"].split()
        submitted = (int(stamp[-1]) if stamp[-1].isdigit() else
                     int(datetime.fromisoformat(stamp[0].rstrip("Z")).replace(tzinfo=timezone.utc).timestamp()))
        score = comments = None
        if not r["job"]:
            score = int(r["score"].split()[0])
            label = " ".join(r["discussion"].split())
            if label == "discuss":
                comments = 0
            elif re.fullmatch(r"\d+ comments?", label):
                comments = int(label.split()[0])
            else:
                raise ValueError(f"Unexpected comment label {label!r}")
        result.append((rank, r["id"], title, r["url"], urlsplit(r["url"]).hostname,
                       r.get("author"), submitted, score, comments, r["job"]))
    return result


def init(db):
    db.executescript("""
    PRAGMA journal_mode=WAL;
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS polls(
        ts INTEGER PRIMARY KEY, interval_s INTEGER, status INTEGER,
        error TEXT, html_gz BLOB);
    CREATE TABLE IF NOT EXISTS observations(
        ts INTEGER REFERENCES polls, rank INTEGER, story_id INTEGER, title TEXT,
        url TEXT, domain TEXT, author TEXT, submitted INTEGER, points INTEGER,
        comments INTEGER, is_job INTEGER,
        PRIMARY KEY(ts,rank), UNIQUE(ts,story_id));
    CREATE INDEX IF NOT EXISTS history ON observations(story_id,ts);
    CREATE VIEW IF NOT EXISTS changes AS
    WITH pairs AS (
      SELECT ts, lead(ts) OVER (ORDER BY ts) AS next_ts, interval_s, error
      FROM polls
    )
    SELECT a.*, p.next_ts, p.next_ts-a.ts AS elapsed_s,
           b.rank AS next_rank, b.rank-a.rank AS places_lost,
           b.points-a.points AS points_delta, b.comments-a.comments AS comments_delta,
           CASE WHEN b.rank IS NULL THEN 'exit' ELSE 'visible' END AS outcome
    FROM pairs p JOIN polls q ON q.ts=p.next_ts
    JOIN observations a ON a.ts=p.ts
    LEFT JOIN observations b ON b.ts=q.ts AND b.story_id=a.story_id
    WHERE p.error IS NULL AND q.error IS NULL
      AND p.next_ts-p.ts BETWEEN 30 AND p.interval_s*1.5;
    """)


def record(db, ts, interval, status, raw, error=None):
    rows = []
    if error is None:
        try:
            rows = parse(raw)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
    with db:
        db.execute("INSERT INTO polls VALUES(?,?,?,?,?)",
                   (ts, interval, status, error, gzip.compress(raw) if raw else None))
        db.executemany("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       [(ts, *row) for row in rows])
    return error


def collect(db, interval):
    ts = int(time.time())
    try:
        req = Request(HOME, headers={"User-Agent": "HNFrontPageResearch/1.0"})
        with urlopen(req, timeout=20) as response:
            raw = response.read()
            status = response.status
    except (OSError, HTTPException) as exc:
        return record(db, ts, interval, getattr(exc, "code", None), None, str(exc))
    return record(db, ts, interval, status, raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["once", "run", "status"])
    parser.add_argument("--db", default=Path(__file__).resolve().parent / "data" / "hn.sqlite3")
    parser.add_argument("--interval", type=int, default=120)
    args = parser.parse_args()
    if args.interval < 30:
        parser.error("Minimum interval is 30 seconds")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if args.command == "status" and not Path(args.db).exists():
        parser.error("Database does not exist")
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(args.db, timeout=15)
    init(db)
    if args.command == "status":
        print("Successful polls, failures, last success (UTC):",
              db.execute("""SELECT count(*) FILTER(WHERE error IS NULL),count(error),
              datetime(max(ts) FILTER(WHERE error IS NULL),'unixepoch') FROM polls""").fetchone())
        print("Rows, distinct stories:", db.execute(
            "SELECT count(*),count(distinct story_id) FROM observations").fetchone())
        for row in db.execute("SELECT datetime(ts,'unixepoch'),status,error FROM polls ORDER BY ts DESC LIMIT 3"):
            print(row)
        return
    last = db.execute("SELECT max(ts) FROM polls").fetchone()[0]
    if last:
        time.sleep(max(0, last + 31 - time.time()))
    failures = 0
    while True:
        start = time.monotonic()
        error = collect(db, args.interval)
        if error:
            logging.error("%s", error)
            failures += 1
        else:
            logging.info("Saved 30 entries")
            failures = 0
        if args.command == "once":
            return int(bool(error))
        delay = max(args.interval, min(1800, args.interval * 2**min(failures, 6)))
        time.sleep(max(0, delay - (time.monotonic() - start)))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        pass
