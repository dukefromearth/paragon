"""CLI behavior with a small, offline research collection."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import library


class OfflineCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for file in ("library.py", "paragon", "examples.py"):
            shutil.copy(library.ROOT / file, self.root)
        library.build(
            [
                (1, 1, "Physics", "Recover from a bad landing."),
                (1, 1, "Physics", "Use the buffer."),
            ],
            [("systems", "landing", 1)],
            self.root / ".research" / "paragon.db",
        )
        (self.root / "topics.json").write_text('{"landing":{"search":"landing"}}')

    def cli(self, *args):
        raw = subprocess.check_output(
            [sys.executable, "-BS", str(self.root / "paragon"), *args, "--json"],
            env={"HOME": str(self.root)},
            cwd=self.root,
        )
        return json.loads(raw)

    def test_research_not_cards(self):
        result = self.cli("find", "bad landing")[0]
        self.assertEqual(
            result,
            {"id": "p1", "heading": "Physics", "text": "Recover from a bad landing."},
        )
        self.assertEqual(self.cli("show", "landing")[0], result)
        self.assertEqual(
            self.cli("show", "p1", "--context", "1")[1]["text"], "Use the buffer."
        )
        self.assertEqual(self.cli("index")[0], result)
        self.assertEqual(self.cli("tree"), {"systems": ["landing"]})

    def test_check_requires_semantic_coverage(self):
        result = subprocess.run(
            [sys.executable, "-BS", str(self.root / "paragon"), "check"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("semantic index", result.stderr)

    def test_examples_still_local(self):
        self.assertAlmostEqual(
            self.cli("examples", "dry-spell", "tries=2", "rate=50")["results"][
                "no_drop_percent"
            ],
            25,
        )
