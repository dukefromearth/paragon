import unittest

from passages import chunks, clean


class Passages(unittest.TestCase):
    def test_sections_table_code_and_page_boundaries(self):
        pages = [
            "# Movement\n\nRun\n\n## Jump\n\n|key|effect|\n|---|---|\n|A|Leap|\n\n```lua\nreturn jump()\n```",
            "Later",
        ]
        parts = list(chunks(pages, len, 128))
        self.assertEqual(len(parts), 3)
        self.assertEqual(parts[1][0:2], (1, "Movement › Jump"))
        self.assertIn("return jump()", parts[1][2])
        self.assertIn("|A|Leap|", parts[1][2])
        self.assertEqual(parts[-1][0], 2)

    def test_bounds_do_not_truncate(self):
        text = " ".join("player" + str(i) for i in range(100))
        pieces = list(chunks([text], len, 60))
        self.assertTrue(all(len(piece) <= 60 for _, _, piece in pieces))
        self.assertEqual(" ".join(t for _, _, t in pieces), text)

    def test_links_keep_the_words_only(self):
        self.assertEqual(
            clean("Play [the game](https://example.org) with a controller."),
            "Play the game with a controller.",
        )
        self.assertNotIn("http", clean("See https://example.org/c?a=b."))

    def test_do_not_rank_a_parent_heading_in_isolation(self):
        parts = list(
            chunks(["# Camera\n\n## Tracking\n\nFollow the subject."], len, 80)
        )
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0][1], "Camera › Tracking")
        self.assertIn("Follow the subject.", parts[0][2])

    def test_compact_sibling_instructions_can_share_a_passage(self):
        parts = list(chunks(["# Controls\n\n## Leap\n\nA.\n\n## Duck\n\nB."], len, 384))
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0][1], "Controls")
