"""End-to-end checks with only the standard library, an empty home and no model cache."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import catalog
import vectors


class OfflineCLI(unittest.TestCase):
    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as home:
            raw = subprocess.check_output(
                [sys.executable, "-BS", str(catalog.ROOT / "paragon"), *args, "--json"],
                cwd=home,
                env=dict(os.environ, HOME=home, HF_HOME=home),
            )
        return json.loads(raw)

    def test_complete_index(self):
        d = catalog.load()
        export = self.run_cli("index", "--vectors")
        for key, value in d.items():
            self.assertEqual(export[key], value, key)
        self.assertEqual(export["summary"]["citations"], len(d["sources"]))
        self.assertEqual(
            export["summary"]["citation_links"],
            sum(len(c["refs"]) for c in d["cards"].values()),
        )
        self.assertEqual(len(export["evidence"]), 5)
        self.assertTrue(export["research"])
        self.assertEqual(len(export["examples"]), 5)
        expected = set(catalog.passages(d))
        for r in export["passages"]:
            expected.remove((r["owner"], r["facet"], r["passage"]))
            self.assertEqual(len(r["embedding"]), vectors.DIM)
        self.assertFalse(expected)

    def test_preserved_reference_tools(self):
        d = catalog.load()
        self.assertEqual(self.run_cli("sources", "--excluded"), d["excluded"])
        self.assertEqual(self.run_cli("notes")["research"], d["research"])
        c = d["cards"]["split-roles"]
        self.assertEqual(set(self.run_cli("sources", c["title"])), set(c["refs"]))
        self.assertEqual(set(self.run_cli("sources", "split-roles")), set(c["refs"]))

    def test_worked_example(self):
        result = self.run_cli("examples", "dry-spell", "tries=2", "rate=50")
        self.assertAlmostEqual(result["results"]["no_drop_percent"], 25.0)

    def test_changed_content_rejected(self):
        import shutil

        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "index.db"
            for statement in (
                "UPDATE terms SET body='' WHERE id='belief'",
                "UPDATE cards SET entry='{}' WHERE id='belief'",
                "UPDATE metadata SET value='[]' WHERE key='tree'",
                "UPDATE sources SET url='invalid'",
            ):
                with self.subTest(change=statement):
                    shutil.copyfile(catalog.DB, path)
                    db = sqlite3.connect(path)
                    with db:
                        db.execute(statement)
                    db.close()
                    with self.assertRaises(ValueError):
                        vectors.verify(catalog.load(), path)
