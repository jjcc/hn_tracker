import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from hn import init, record
from measurement.models import annotate, validate_annotation
from measurement.report import nearest_titles
from measurement.store import import_snapshot, initialize, versions_for
from test_hn import fixture


class MeasurementTest(unittest.TestCase):
    def test_import_preserves_edited_and_reverted_titles_and_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory, "source.sqlite3")
            with sqlite3.connect(snapshot) as source:
                init(source)
                original = fixture()
                edited = original.replace(b"A &amp; B", b"An edited title", 1)
                for ts, raw in [(60, original), (120, edited), (180, original), (600, b"bad")]:
                    record(source, ts, 60, 200, raw)
                source.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            with sqlite3.connect(":memory:") as measure:
                initialize(measure)
                run = import_snapshot(measure, snapshot, {"test": 1})
                self.assertEqual(import_snapshot(measure, snapshot, {"test": 1}), run)
                self.assertEqual(measure.execute("SELECT count(*) FROM observations").fetchone(), (90,))
                original_id, edited_id, reverted_id = [
                    row[0] for row in measure.execute("""
                        SELECT version_id FROM observations WHERE story_id = 1 ORDER BY ts
                    """)
                ]
                self.assertNotEqual(original_id, edited_id)
                self.assertEqual(original_id, reverted_id)
                self.assertEqual(len(versions_for(measure, run)), 30)
                self.assertEqual(measure.execute("SELECT count(*) FROM snapshots WHERE issue IS NOT NULL").fetchone(), (1,))
                source.execute("UPDATE observations SET story_id = 999 WHERE ts = 60 AND rank = 1")
                source.commit()
                source.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                with self.assertRaisesRegex(ValueError, "Conflicting observations"):
                    import_snapshot(measure, snapshot, {"test": 1})
                self.assertEqual(measure.execute("SELECT count(*) FROM observations").fetchone(), (90,))
                self.assertEqual(measure.execute("SELECT count(*) FROM runs").fetchone(), (1,))

    def test_neighbor_results_use_distinct_other_stories(self):
        def version(key, story, title):
            return (key, story, title, "", "", 0, key, "")

        focal = version("a", 1, "First")
        candidates = [focal, version("b", 1, "Edit"), version("c", 2, "Second"),
                      version("d", 2, "Another edit"), version("e", 3, "Third")]
        vectors = {"a": [1, 0], "b": [1, 0], "c": [1, 0], "d": [0, 1], "e": [0, 1]}
        self.assertEqual([entry[3] for entry in nearest_titles(focal, candidates, vectors)], [2, 3])

    def test_validation_checks_evidence_and_distinguishes_null_from_zero(self):
        annotation = {
            "topics": ["topic.ai"], "format": None, "events": [], "entities": [],
            "scores": {"specialist_knowledge": None, "conflict": 0, "practical": None},
            "evidence": ["learning AI"], "needs_review": False,
        }
        title = "Technical books for learning AI?"
        self.assertEqual(validate_annotation(json.dumps(annotation), title, None), annotation)
        annotation["evidence"] = ["invented phrase"]
        with self.assertRaises(ValueError):
            validate_annotation(json.dumps(annotation), title, None)

    def test_annotation_retry_and_quarantine_are_cached(self):
        versions = [("version", 1, "Headline", "", None, 0, "text", "input")]
        client = Mock(identity={"model": "test", "revision": "test-v1"})
        client.request.return_value = {"choices": [{"message": {"content": "{}"}}]}
        with sqlite3.connect(":memory:") as db:
            initialize(db)
            annotate(db, versions, client)
            annotate(db, versions, client)
            status, attempts = db.execute("SELECT status, attempts FROM annotations").fetchone()
        self.assertEqual(status, "quarantined")
        self.assertEqual(len(json.loads(attempts)), 2)
        self.assertEqual(client.request.call_count, 2)
