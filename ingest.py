"""Explicit import of the configured research documents. Never used during lookup."""

import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from library import ROOT, STORE

MAX_BYTES = 48 * 1024 * 1024


def target(url):
    # GOTCHA: these landing pages describe the work, but don't contain the work.
    if url.startswith("https://arxiv.org/abs/"):
        return url.replace("/abs/", "/pdf/")
    if url.startswith("https://github.com/") and "/blob/" in url:
        return url.replace("github.com/", "raw.githubusercontent.com/").replace(
            "/blob/", "/"
        )
    if url == "https://github.com/mxgmn/WaveFunctionCollapse":
        return "https://raw.githubusercontent.com/mxgmn/WaveFunctionCollapse/master/README.md"
    return url


def web_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise ValueError("Expected a public HTTPS document")
    return url


def read_body(response):
    body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("document too large")
    if not body:
        raise ValueError("empty response")
    return body


def fetch(url):
    import requests

    # Check every redirect before opening it. A publisher can change its destination.
    url = target(url)
    for _ in range(6):
        with requests.get(
            web_url(url), timeout=(10, 30), stream=True, allow_redirects=False
        ) as res:
            if res.is_redirect:
                url = urljoin(res.url, res.headers["Location"])
                continue
            if res.status_code != 200:
                raise ValueError(f"Unexpected HTTP {res.status_code}")
            res.raw.decode_content = True
            return read_body(res.raw), res.headers.get("Content-Type", ""), res.url
    raise ValueError("Too many redirects")


TEXTS = STORE / "texts"


def manifest():
    data = json.loads((ROOT / "imports.json").read_text())
    for key, url in data.items():
        if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", key):
            raise ValueError(f"Invalid document key {key}")
        web_url(url)
    return data


def destination(key, root=TEXTS):
    return root / (key.replace("/", "_") + ".json")


def convert(body, kind, endpoint):
    from passages import clean

    if body.lstrip().startswith(b"%PDF-"):
        import pdf_text

        pages = pdf_text.pages(body)
    elif urlsplit(endpoint).path.lower().endswith(".pdf"):
        raise ValueError("Expected PDF, received a different payload")
    elif "html" in kind.lower():
        import web_text

        pages = [web_text.markdown(body)]
    elif kind.startswith("text/") and b"\0" not in body:
        pages = [body.decode("utf-8-sig")]
    else:
        raise ValueError(f"Unsupported document: {kind[:80]}")
    return [clean(text) for text in pages]


def store(key, pages, root=TEXTS):
    path = destination(key, root)
    if not any(page.strip() for page in pages):
        raise ValueError(f"Empty document {key}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as f:
        json.dump(pages, f, ensure_ascii=False)
    Path(f.name).replace(path)


def sync(refresh):
    from collections import defaultdict
    from concurrent.futures import ProcessPoolExecutor

    import pdf_text
    import semantic

    semantic.fetch_model()
    pdf_text.fetch_model()
    groups = defaultdict(list)
    for key, url in manifest().items():
        if refresh or not destination(key).exists():
            groups[url].append(key)
    with ProcessPoolExecutor(max_workers=3) as pool:
        return [err for err in pool.map(_download, groups.items()) if err]


def _download(pair):
    url, keys = pair
    try:
        pages = convert(*fetch(url))
        for key in keys:
            store(key, pages)
    except Exception as e:
        return f"{', '.join(keys)}: {e}"
