"""HTML importer contracts using original fixtures, entirely offline."""

import unittest
from importlib.util import find_spec

from web_text import markdown


@unittest.skipUnless(find_spec("trafilatura"), "Install requirements-web.txt")
class WebTextTests(unittest.TestCase):
    def test_uses_visible_article_preserving_headings_and_link_text(self):
        body = b"""
        <title>noise</title><nav>noise</nav>
        <main><article>
        <div hidden><p>Access to this page requires authorization.</p></div>
        <h1>Discovery</h1>
        <p>Find a <a href="https://example.org">working route</a> with visible clues.</p>
        <h2>Recovery</h2><p>Measure whether visitors can see the alternative.</p>
        <p aria-hidden="true">noise</p><div style="display: none"><b>noise</b></div>
        <div class="modal"><p>noise</p></div>
        <script>noise</script><!--noise--><footer>noise</footer>
        </article></main><p>noise</p>"""
        text = markdown(body)
        self.assertTrue(text.startswith("# Discovery"))
        self.assertIn("working route", text)
        self.assertIn("## Recovery", text)
        self.assertNotRegex(text, "noise|authorization|example.org|^---")

    def test_short_rule_with_table_and_code(self):
        text = markdown(b"""
        <html><body><main><h1>Rules</h1>
        <p>Turn left to increase the cost of the route.</p>
        <table><tr><th>Cost</th><th>Reward</th></tr>
        <tr><td>two</td><td>three</td></tr></table>
        <pre>if a &lt; b:\n    return 3</pre></main></body></html>""")
        self.assertIn("| Cost | Reward |", text)
        self.assertIn("| two | three |", text)
        self.assertIn("if a < b:\n    return 3", text)

    def test_bom_and_collapsed_rule_and_code_panels(self):
        text = markdown(b"""\xef\xbb\xbf<!doctype html><html><body><main>
        <h1>Match rules</h1>
        <article><h2>Scoring</h2>
        <div class="rules-accordion-content" style="display:none">
        <p>The first team to score five goals wins the game.</p></div></article>
        <article><h2>Restarts</h2>
        <div hidden role="tabpanel"><p>Play can resume after the timeout.</p></div>
        <div style="display:none"><p>noise</p></div>
        <p aria-hidden="true" style="color:blue">noise</p>
        </article></main></body></html>""")
        self.assertIn("five goals", text)
        self.assertIn("after the timeout", text)
        self.assertNotIn("noise", text)

    def test_marketing_and_link_only_navigation_lists(self):
        text = markdown(b"""<article><h1>Movement</h1>
        <p>Turn one block clockwise before choosing a path through the board.</p>
        <ol><li>Move one block.</li><li>Pass the turn.</li></ol>
        <ul><li><a href='/a'>noise</a></li><li><a href='/b'>noise</a></li>
        <li><a href='/c'>noise</a></li></ul>
        <div id="newsletter-subscription"><p>noise</p></div>
        </article>""")
        self.assertIn("Pass the turn.", text)
        self.assertNotIn("noise", text)

    def test_articles_can_contain_legitimate_access_instructions(self):
        text = markdown(b"""<article><h1>Joining a match</h1>
        <p>Players can sign in to track their progress, or play anonymously.</p>
        </article>""")
        self.assertIn("sign in", text)

    def test_rejects_signin_and_challenge_pages(self):
        for title in ("Just a moment...", "403 Forbidden", "Sign in", "Page not found"):
            with self.subTest(title=title), self.assertRaises(ValueError):
                markdown(
                    f"<title>{title}</title><body>{'placeholder ' * 80}</body>".encode()
                )
        for line in (
            "Please sign in to continue",
            "Verify you are human",
            "Access to this page requires authorization.",
            "Enable JavaScript and cookies to continue",
        ):
            with self.subTest(line=line), self.assertRaises(ValueError):
                markdown(f"<main><h1>Documentation</h1><p>{line}</p></main>".encode())

    def test_rejects_non_document_responses(self):
        for body in (
            b"",
            b"\0" * 128,
            b"plain text " * 100,
            b"<html><body><script>challenge()</script></body></html>",
            b"<nav>Menu</nav><footer>Terms</footer>",
        ):
            with self.subTest(body=body[:12]), self.assertRaises(ValueError):
                markdown(body)


if __name__ == "__main__":
    unittest.main()
