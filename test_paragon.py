"""Acceptance tests against real imported documents when installed."""

import json
import unittest

import ingest
import library


class Discovery(unittest.TestCase):
    def test_every_topic_can_resolve(self):
        docs = ingest.manifest()
        topics = json.loads((library.ROOT / "topics.json").read_text())
        seen = set()
        for k, info in topics.items():
            self.assertRegex(k, r"^[a-z][a-z0-9-]*$")
            self.assertTrue(info["search"])
            self.assertTrue(info["documents"])
            seen.update(info["documents"])
        self.assertEqual(seen, set(docs))
        for path in json.loads((library.ROOT / "paths.json").read_text()).values():
            self.assertTrue(set(path) <= set(topics))


@unittest.skipUnless(library.DB.is_file(), "Import and build the local collection")
class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = library.connect()
        cls.addClassCleanup(cls.db.close)

    def test_no_provenance_projection(self):
        for i, h, t in self.db.execute("SELECT id,heading,text FROM passages"):
            self.assertNotRegex(h + t, r"(?i)https?:\s*//|www\.", f"p{i}")
        self.assertFalse(
            self.db.execute(
                "SELECT name FROM sqlite_master WHERE name in ('cards','citations','sources')"
            ).fetchall()
        )

    def test_all_topics_have_text_and_vectors(self):
        report = library.verify(self.db)
        self.assertEqual(report["vectors"], report["passages"])
        actual = {t for (t,) in self.db.execute("SELECT DISTINCT topic FROM topics")}
        self.assertEqual(
            actual, set(json.loads((library.ROOT / "topics.json").read_text()))
        )

    def test_real_text_search(self):
        for q, expected in [
            ("coyote time", "after leaving a ledge"),
            ("b2Shape", "b2Shape"),
            ("failure attribution", "attribution"),
        ]:
            with self.subTest(q=q):
                rows = library.lexical(self.db, q, limit=5)
                self.assertIn(
                    expected.lower(),
                    " ".join(library.read(self.db, k)["text"] for k in rows).lower(),
                )
