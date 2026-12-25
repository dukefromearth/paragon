"""The production read path uses SQLite only, even with an empty home."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

import library


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "index.db"
        self.items = [
            (1, 1, "Steering", "Lateral acceleration adjusts the turn."),
            (1, 2, "Braking", "Braking preserves the direction."),
            (2, 1, "Sensing", "Check a sensor."),
        ]
        library.build(
            self.items,
            [("worlds", "driving", 1), ("engineering", "touch", 2)],
            self.path,
        )
        self.db = library.connect(self.path)
        self.addCleanup(self.db.close)

    def test_exact_body_offline(self):
        rows = library.lexical(self.db, "lateral acceleration")
        self.assertEqual(rows[0], 1)
        self.assertEqual(library.read(self.db, rows[0])["text"], self.items[0][-1])
        self.assertEqual(set(library.read(self.db, 1)), {"id", "heading", "text"})
        self.assertEqual(library.lexical(self.db, "sensor", domain="worlds"), [])
        self.assertEqual(library.lexical(self.db, "-:(*"), [])

    def test_show_neighbors_stop_at_document(self):
        self.assertEqual(
            [r["id"] for r in library.context(self.db, 2, 3)], ["p1", "p2"]
        )
        with self.assertRaises(ValueError):
            library.read(self.db, 100)

    def test_no_invalid_replacement(self):
        with self.assertRaises(ValueError):
            library.build([(1, 1, "", "")], [("worlds", "driving", 1)], self.path)
        db = library.connect(self.path)
        self.addCleanup(db.close)
        self.assertEqual(library.read(db, 1)["text"], self.items[0][-1])
        with self.assertRaises(sqlite3.OperationalError):
            db.execute("DELETE FROM passages")

    def test_rank_fusion(self):
        self.assertEqual(library.fuse([1, 2], [3, 2])[0], 2)

    def test_changed_body_must_fail_term_check(self):
        with sqlite3.connect(self.path) as write:
            write.execute("UPDATE passages SET text='A different article.' WHERE id=1")
        write.close()
        with self.assertRaisesRegex(ValueError, "text index"):
            library.verify(self.db)
