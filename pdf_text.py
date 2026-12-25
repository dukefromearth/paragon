"""Import PDF text with layout-aware Markdown and local OCR for image-only pages."""

import hashlib
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from urllib.request import urlopen

MODEL = Path(__file__).resolve().parent / ".models" / "eng.traineddata"
URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd/eng.traineddata"
SHA256 = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def _valid(data):
    return hashlib.sha256(data).hexdigest() == SHA256


def fetch_model():
    """Explicit import-time setup. Pages never initiate a download."""
    if MODEL.exists() and _valid(MODEL.read_bytes()):
        return
    with urlopen(URL, timeout=45) as response:
        data = response.read(5_000_000)
    if not _valid(data):
        raise ValueError("Bad English OCR data")
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=MODEL.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(MODEL)


def _clean(text):
    return re.sub(r"<!-- (Start|End) of picture text -->", "", text).strip()


def _columns(words):
    """Recover narrow columns when OCR returned one block of interleaved prose."""
    if len(words) < 180:
        return None
    left, right = min(w[0] for w in words), max(w[2] for w in words)
    for count in (3, 2):
        width = (right - left) / count
        gutters = [left + i * width for i in range(1, count)]
        # A genuine column gap rarely cuts through a word. Allow page titles.
        if any(
            sum(w[0] < x < w[2] for w in words) > len(words) * 0.01 for x in gutters
        ):
            continue
        columns = [[] for _ in range(count)]
        for start, _, end, _, word, *_ in words:
            columns[sum((start + end) / 2 > x for x in gutters)].append(word)
        if all(len(col) >= len(words) / (2 * count) for col in columns):
            return "\n\n".join(" ".join(col) for col in columns)
    return None


def _read(body):
    import pymupdf
    import pymupdf4llm

    # GOTCHA: PyMuPDF caches its message stream separately from sys.stdout.
    pymupdf.set_messages(stream=sys.stderr)
    with pymupdf.open(stream=body, filetype="pdf") as doc, redirect_stdout(sys.stderr):
        if doc.needs_pass:
            raise ValueError("Encrypted PDF")
        native = [page.get_text().strip() for page in doc]
        output = native.copy()
        # OCRing every illustration in a searchable paper inserts noise from
        # figures into otherwise clean prose. Only recover missing text layers.
        for ocr in (False, True):
            indices = [i for i, text in enumerate(native) if (not text) == ocr]
            if not indices:
                continue
            chunks = pymupdf4llm.to_markdown(
                doc,
                pages=indices,
                page_chunks=True,
                show_progress=False,
                header=False,
                footer=False,
                use_ocr=ocr,
                ocr_dpi=215,
            )
            for index, row in zip(indices, chunks, strict=True):
                # GOTCHA: tightly packed journal columns can be recognized as a
                # single table and read left-to-right across the entire page.
                if ocr and len(row["page_boxes"]) <= 4:
                    restored = _columns(doc[index].get_text("words"))
                    if restored:
                        output[index] = restored
                        continue
                # A slide's only words may be classified as a running header.
                output[index] = _clean(row["text"]) or doc[index].get_text().strip()
        return output


def pages(body: bytes) -> list[str]:
    """One string per physical page, including blanks. Use separate worker processes."""
    if not MODEL.is_file() or not _valid(MODEL.read_bytes()):
        raise ValueError(
            "Missing or invalid English OCR model. Run pdf_text.fetch_model()."
        )
    if not body.lstrip().startswith(b"%PDF-"):
        raise ValueError("Expected a PDF")
    # GOTCHA: Layout silently returns empty text for scans without tessdata.
    old = os.environ.get("TESSDATA_PREFIX")
    os.environ["TESSDATA_PREFIX"] = str(MODEL.parent)
    try:
        return _read(body)
    finally:
        if old is None:
            os.environ.pop("TESSDATA_PREFIX", None)
        else:
            os.environ["TESSDATA_PREFIX"] = old
