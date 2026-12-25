import unittest
from unittest.mock import patch

import ingest


class Downloads(unittest.TestCase):
    def test_cited_paper_not_abstract(self):
        self.assertEqual(
            ingest.target("https://arxiv.org/abs/1504.04909"),
            "https://arxiv.org/pdf/1504.04909",
        )

    def test_non_web_redirect_rejected(self):
        with self.assertRaises(ValueError):
            ingest.web_url("file:///etc/hosts")

    def test_bounded_read(self):
        from io import BytesIO

        with patch.object(ingest, "MAX_BYTES", 5):
            with self.assertRaisesRegex(ValueError, "large"):
                ingest.read_body(BytesIO(b"bytes!"))

    def test_inaccessible_pdf_is_not_html(self):
        with self.assertRaisesRegex(ValueError, "Expected PDF"):
            ingest.convert(
                b"<html>Hold on</html>", "text/html", "https://example.org/essay.pdf"
            )

    def test_failed_refresh_leaves_prior_text_intact(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        key = "demo/controls"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ingest.store(key, ["test"], root)
            before = ingest.destination(key, root).read_bytes()
            with self.assertRaises(ValueError):
                ingest.store(key, [""], root)
            self.assertEqual(ingest.destination(key, root).read_bytes(), before)
