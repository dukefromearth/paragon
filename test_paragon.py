"""Offline artifact, retrieval and editing contracts, independent of the model runtime."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import catalog
import search
import vectors


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = catalog.load()
        cls.db = vectors.connect(cls.data)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_database(self):
        vectors.verify(self.data)
        for table, field in (("cards", "entry"), ("sources", "record")):
            rows = self.db.execute(f"select id, {field} from {table}")
            self.assertEqual({k: json.loads(v) for k, v in rows}, self.data[table])

    def test_html(self):
        html = (catalog.ROOT / "Paragon.html").read_text(encoding="utf-8")
        payload = json.loads(
            html.split('<script id="dataset" type="application/json">')[1].split(
                "</script>"
            )[0]
        )
        matrix = payload.pop("vectors")
        self.assertEqual(payload, self.data)
        self.assertEqual(set(matrix), set(self.data["cards"]))
        for v in matrix.values():
            self.assertEqual(len(v), vectors.DIM)
            self.assertTrue(any(v))
        self.assertNotIn("/*JS*/", html)

    def test_tree_reaches_every_entry_once(self):
        ids = [
            cid
            for branch in self.data["tree"].values()
            for group in branch["groups"].values()
            for cid in group
        ]
        self.assertCountEqual(ids, self.data["cards"].keys())

    def test_citations_have_evidence(self):
        rows = self.db.execute(
            "select distinct source from citations join vectors on card=owner where facet='evidence'"
        )
        self.assertEqual(set(k for (k,) in rows), set(self.data["sources"]))

    def test_ambiguous_tag_and_filters(self):
        rows = search.find(self.data, self.db, "alpha player")
        self.assertEqual(rows[0]["id"], "split-roles")
        self.assertIn("cooperate", rows[0]["guides"])
        filtered = search.find(self.data, self.db, "alpha player", domain="engineering")
        self.assertTrue(filtered)
        self.assertTrue(all(r["domain"] == "engineering" for r in filtered))

    def test_query_punctuation(self):
        self.assertEqual(search.find(self.data, self.db, '-":()'), [])
        self.assertEqual(
            search.find(self.data, self.db, "A* heuristic")[0]["id"], "heuristic"
        )

    def test_semantic_matches_are_labeled_without_word_overlap(self):
        class SimulatedEncoder:
            def search(self, text):
                return [("reconfigure", "topic", 0.22)]

        rows = search.find(
            self.data, self.db, "How do I boil soup?", SimulatedEncoder()
        )
        self.assertFalse(rows[0]["keyword_overlap"])
        self.assertIn("warning", rows[0])

    def test_vector_neighbors(self):
        rows = search.related(self.data, self.db, "dry-spell")
        self.assertNotIn("dry-spell", {r["id"] for r in rows})
        self.assertEqual(len(rows) + 1, len(self.data["cards"]))
        self.assertTrue(all(-1 <= r["similarity"] <= 1 for r in rows))

    def test_guide_hint_outside_checkout(self):
        with tempfile.TemporaryDirectory() as other:
            output = subprocess.check_output(
                [
                    sys.executable,
                    "-S",
                    str(catalog.ROOT / "paragon"),
                    "find",
                    "alpha player",
                    "-n",
                    "1",
                ],
                cwd=other,
                text=True,
            )
            self.assertEqual(
                output.splitlines()[-1].strip(), "paragon guides cooperate"
            )

    def test_read_only_cli_without_third_party_libraries(self):
        def run(*args):
            result = subprocess.check_output(
                [sys.executable, "-S", str(catalog.ROOT / "paragon"), *args, "--json"],
                cwd=catalog.ROOT.parent,
            )
            return json.loads(result)

        entry = run("show", "nonogram-overlap")
        self.assertEqual(set(entry["citations"]), set(entry["refs"]))
        self.assertIn("answer-uniqueness", entry["see"])
        self.assertTrue(run("find", "quarterbacking"))
        self.assertTrue(run("near", "snowball"))

    def test_reject_bad_data(self):
        with tempfile.TemporaryDirectory() as temp:
            dst = Path(temp)
            shutil.copytree(catalog.ROOT / "data", dst / "data")
            shutil.copy(catalog.ROOT / "paths.json", dst)
            path = dst / "data/systems.json"
            original = path.read_text(encoding="utf-8")
            for key, bad in [
                ("see", ["no-such-topic"]),
                ("refs", ["missing"]),
                ("refs", []),
                ("claim", ""),
                ("kind", "fact"),
            ]:
                with self.subTest(key=key, bad=bad):
                    source = json.loads(original)
                    source["cards"][0][key] = bad
                    path.write_text(json.dumps(source), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        catalog.load(dst)
            path.write_text(
                original.replace("https://", "javascript:", 1), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                catalog.load(dst)

    def test_stale_index(self):
        changed = dict(self.data, paths=[])
        with self.assertRaisesRegex(ValueError, "changed"):
            vectors.connect(changed)


if __name__ == "__main__":
    unittest.main()
