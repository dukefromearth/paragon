"""Offline tests for faithful page order, scan recovery and a pinned local OCR model."""

import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import pdf_text


class ModelTests(unittest.TestCase):
    def test_reject_bad_model(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "eng.traineddata"
            path.write_bytes(b"error page")
            with patch.object(pdf_text, "MODEL", path):
                with self.assertRaisesRegex(ValueError, "OCR"):
                    pdf_text.pages(b"bad pdf")


@unittest.skipUnless(
    find_spec("pymupdf4llm") and pdf_text.MODEL.is_file(), "PDF import dependencies"
)
class PDFTests(unittest.TestCase):
    def test_markdown_text_and_scan_keep_original_page_positions(self):
        import pymupdf

        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((60, 140), "Switch feedback and movement", fontsize=24)
            scan = page.get_pixmap(dpi=150).tobytes("png")
            doc.new_page()
            photo = doc.new_page()
            photo.insert_image(photo.rect, stream=scan)
            content = pdf_text.pages(doc.tobytes())
        self.assertEqual(len(content), 3)
        self.assertEqual(content[1], "")
        self.assertIn("Switch feedback", content[0])
        self.assertIn("Switch feedback", content[2])

    def test_bad_data(self):
        with self.assertRaises(ValueError):
            pdf_text.pages(b"<html>no document here</html>")


class PageSelectionTests(unittest.TestCase):
    def test_strip_parser_markers_and_preserve_figure_label(self):
        self.assertEqual(
            pdf_text._clean(
                "<!-- Start of picture text -->\nStanding still\n<!-- End of picture text -->"
            ),
            "Standing still",
        )

    def test_collapsed_ocr_columns_keep_prose_in_reading_order(self):
        words = [
            (x, y, x + 155, y + 9, f"Topic{n} row {y} goes here.")
            for y in range(75)
            for n, x in enumerate([69, 239, 409])
        ]
        merged = pdf_text._columns(words)
        self.assertTrue(merged.index("Topic0 row 74") < merged.index("Topic1 row 0"))
        self.assertTrue(merged.index("Topic1 row 74") < merged.index("Topic2 row 0"))

    def test_unbroken_text_has_no_column_rewrite(self):
        self.assertFalse(
            pdf_text._columns(
                [(80, y, 510, y + 9, "Full width line of text") for y in range(180)]
            )
        )
