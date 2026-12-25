"""Transform locally extracted text into a stand-alone, offline research index."""

import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import ingest
import library
import semantic
from passages import chunks

BUDGET = 384


def project(limit, root=ingest.TEXTS):
    manifest = ingest.manifest()
    mapping = json.loads((library.ROOT / "topics.json").read_text())
    topics = defaultdict(list)
    for topic, row in mapping.items():
        for key in row["documents"]:
            if key not in manifest:
                raise ValueError(f"Unknown document in {topic}")
            topics[key].append(topic)
    documents = {}
    keys = {}
    matches = set()
    rows = []
    for key, url in manifest.items():
        path = ingest.destination(key, root)
        if not path.exists():
            raise ValueError(f"Missing research text for {key}. Run paragon fetch.")
        pages = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(pages, list) or not all(isinstance(s, str) for s in pages):
            raise ValueError(f"Invalid pages in {path.name}")
        identity = tuple(pages)
        if identity not in documents:
            doc = len(documents) + 1
            documents[identity] = doc
            code = Path(urlsplit(url).path).suffix in {".cpp", ".h"}
            parts = list(chunks(pages, semantic.tokens, limit, code=code))
            if not parts:
                raise ValueError(f"Missing text for {key}")
            rows.extend((doc, *p) for p in parts)
        doc = documents[identity]
        keys[key] = doc
        matches.update((key.split("/")[0], topic, doc) for topic in topics[key])
    return rows, sorted(matches), keys
