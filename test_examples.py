"""Behavior of the five offline design experiments."""

import json
import unittest

from examples import EXAMPLES, format_parameters, format_result, run


class ExampleTests(unittest.TestCase):
    def test_default_runs_are_reproducible(self):
        for cid, example in EXAMPLES.items():
            with self.subTest(cid=cid):
                result = run(cid, [])
                self.assertEqual(json.loads(json.dumps(result)), result)
                self.assertIn(example["title"], format_result(cid, result))
                for name, spec in example["parameters"].items():
                    self.assertEqual(result["parameters"][name], spec["default"])
                    self.assertIn(name + "=", format_parameters(cid))

    def test_bigger_win_costs_points_only_with_selective_carryover(self):
        cid = "carryover-incentives"
        small = run(cid, [])["results"]
        big = run(cid, ["goals=4"])["results"]
        self.assertEqual((small["qualifiers"], small["points"]), (["A", "C"], 3))
        self.assertEqual((big["qualifiers"], big["points"]), (["A", "B"], 0))
        for goals in range(3, 8):
            result = run(cid, ["carry=half", f"goals={goals}"])
            self.assertEqual(result["results"]["points"], 1.5)

    def test_unique_answer_with_multiple_arrangements(self):
        cid = "answer-uniqueness"
        self.assertEqual(run(cid, [])["results"]["answers"], ["Ada"])
        last = run(cid, ["seat=2"])["results"]
        self.assertEqual(last["arrangements"], ["ABC", "ACB"])
        self.assertEqual(last["answers"], ["Cy", "Bo"])
        self.assertEqual(run(cid, ["bo=true"])["results"]["arrangements"], ["ABC"])
        self.assertEqual(len(run(cid, ["ada=false"])["results"]["arrangements"]), 6)

    def test_nonogram_forced_positions_are_shared_by_all_placements(self):
        cid = "nonogram-overlap"
        self.assertEqual(run(cid, ["len=2"])["parameters"]["run"], 2)
        for length in range(2, 13):
            for size in range(1, length + 1):
                rows = run(cid, [f"run={size}", f"len={length}"])["results"]
                self.assertEqual(len(rows["placements"]), length - size + 1)
                self.assertEqual(
                    rows["forced_positions"], list(range(length - size + 1, size + 1))
                )
                for row in rows["placements"]:
                    self.assertEqual(len(row), length)
                    self.assertIn("#" * size, row)
                    self.assertEqual(row.count("#"), size)

    def test_dry_spell_preserves_small_nonzero_probabilities(self):
        cid = "dry-spell"
        self.assertAlmostEqual(run(cid, [])["results"]["no_drop_percent"], 12.15766546)
        self.assertEqual(run(cid, ["rate=0"])["results"]["no_drop_percent"], 100)
        self.assertEqual(run(cid, ["rate=100"])["results"]["no_drop_percent"], 0)
        tiny = run(cid, ["rate=99", "tries=100"])
        self.assertGreater(tiny["results"]["no_drop_percent"], 0)
        self.assertIn("<0.01%", format_result(cid, tiny))

    def test_gap_includes_initial_round_and_equal_grants(self):
        gaps = run("snowball", [])["results"]
        self.assertEqual(gaps["reinvested_gaps"], [2, 3, 4.5])
        self.assertEqual(gaps["equal_grants_gap"], 2)
        self.assertEqual(
            run("snowball", ["share=0"])["results"]["reinvested_gaps"], [2] * 3
        )

    def test_invalid_inputs(self):
        for cid, args in [
            ("unknown", []),
            ("nonogram-overlap", ["len=5", "run=6"]),
            ("dry-spell", ["tries=0"]),
            ("dry-spell", ["rate=1.5"]),
            ("answer-uniqueness", ["bo=maybe"]),
            ("carryover-incentives", ["carry=full"]),
            ("snowball", ["share"]),
            ("snowball", ["share=20", "share=10"]),
            ("snowball", ["rate=5"]),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                run(cid, args)
