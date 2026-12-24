"""Bounded passages, pinned encoder, exact cosine search over normalized vectors."""

import json
import os
from pathlib import Path
import sqlite3
import tempfile

from catalog import DB, ROOT, fingerprint, passages, require

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9"
DIM = 384
SCHEMA = """
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE cards(id TEXT PRIMARY KEY, domain TEXT, entry TEXT);
CREATE TABLE sources(id TEXT PRIMARY KEY, url TEXT, record TEXT);
CREATE TABLE citations(card TEXT REFERENCES cards, source TEXT REFERENCES sources, PRIMARY KEY(card,source));
CREATE TABLE vectors(owner TEXT, facet TEXT, passage TEXT, embedding BLOB NOT NULL, PRIMARY KEY(owner,facet));
CREATE VIRTUAL TABLE terms USING fts5(id UNINDEXED,title,tags,question,body,refs,tokenize='porter unicode61');
"""
FACETS = ("topic", "evidence", "design", "review")


def encoder(download=False):
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    os.environ["TRANSFORMERS_VERBOSITY"] = "error"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    if not download:
        os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    return SentenceTransformer(
        MODEL,
        device="cpu",
        revision=REVISION,
        local_files_only=not download,
        trust_remote_code=False,
    )


def encode(model, texts):
    # GOTCHA: MiniLM truncates long inputs by default. Refuse before indexing a partial claim.
    tokens = model.tokenizer(texts, truncation=False)["input_ids"]
    for i, ids in enumerate(tokens):
        require(
            len(ids) <= model.max_seq_length,
            f"Shorten passage ({len(ids)} tokens): {texts[i][:80]}",
        )
    return model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    ).astype("<f4")


def build(data, download=False, path=DB):
    model = encoder(download)
    rows = list(passages(data))
    matrix = encode(model, [r[2] for r in rows])
    require(matrix.shape == (len(rows), DIM), "Unexpected encoder output")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        conn = sqlite3.connect(name)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.executescript(SCHEMA)
            meta = dict(
                model=MODEL,
                revision=REVISION,
                dimensions=str(DIM),
                format="little-endian float32",
                digest=fingerprint(data),
                tree=json.dumps(data["tree"]),
                guides=json.dumps(data["paths"]),
                excluded=json.dumps(data["excluded"]),
            )
            conn.executemany("INSERT INTO metadata VALUES(?,?)", meta.items())
            conn.executemany(
                "INSERT INTO sources VALUES(?,?,?)",
                (
                    (sid, ref["url"], json.dumps(ref, ensure_ascii=False))
                    for sid, ref in data["sources"].items()
                ),
            )
            for cid, c in data["cards"].items():
                conn.execute(
                    "INSERT INTO cards VALUES(?,?,?)",
                    (cid, c["domain"], json.dumps(c, ensure_ascii=False)),
                )
                conn.executemany(
                    "INSERT INTO citations VALUES(?,?)", ((cid, s) for s in c["refs"])
                )
                body = " ".join(
                    c[k]
                    for k in ("claim", "move", "example", "check", "judge", "limit")
                )
                refs = " ".join(
                    data["sources"][s][k]
                    for s in c["refs"]
                    for k in ("by", "title", "where", "year")
                )
                conn.execute(
                    "INSERT INTO terms VALUES(?,?,?,?,?,?)",
                    (
                        cid,
                        c["title"],
                        " ".join([cid, c["group"], *c["tags"]]),
                        c["question"],
                        body,
                        refs,
                    ),
                )
            conn.executemany(
                "INSERT INTO vectors VALUES(?,?,?,?)",
                ((*row, v.tobytes()) for row, v in zip(rows, matrix)),
            )
            conn.commit()
        finally:
            conn.close()
        verify(data, name)
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def connect(data, path=DB):
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    meta = dict(conn.execute("SELECT key,value FROM metadata"))
    if (meta["digest"], meta["revision"], meta["model"]) != (
        fingerprint(data),
        REVISION,
        MODEL,
    ):
        conn.close()
        raise ValueError(
            "Data or model changed. Rebuild the index with the build command."
        )
    return conn


def verify(data, path=DB):
    from struct import unpack

    conn = connect(data, path)
    try:
        require(
            conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "Database integrity failure",
        )
        require(
            not conn.execute("PRAGMA foreign_key_check").fetchall(), "Orphaned citation"
        )
        expected = set(passages(data))
        for owner, facet, passage, blob in conn.execute("SELECT * FROM vectors"):
            expected.remove((owner, facet, passage))
            v = unpack("<384f", blob)
            require(abs(sum(x * x for x in v) - 1) < 0.0001, f"Vector norm {owner}")
        require(not expected, "Unindexed passage")
        require(
            set(conn.execute("SELECT * FROM citations"))
            == {(k, r) for k, c in data["cards"].items() for r in c["refs"]},
            "Missing citation",
        )
        require(
            set(r[0] for r in conn.execute("SELECT id FROM terms"))
            == set(data["cards"]),
            "Search index incomplete",
        )
    finally:
        conn.close()


class Semantic:
    def __init__(self, conn):
        import numpy as np

        self.labels, vectors = zip(
            *[
                ((k, f), np.frombuffer(b, dtype="<f4"))
                for k, f, b in conn.execute("SELECT owner,facet,embedding FROM vectors")
            ]
        )
        self.matrix = np.stack(vectors)
        self.model = None

    def search(self, query):
        if self.model is None:
            self.model = encoder()
        query_vector = encode(self.model, [query])[0]
        return [
            (k, f, float(s))
            for (k, f), s in zip(self.labels, self.matrix @ query_vector)
        ]


def browser_vectors(conn):
    """Quantized composite vectors for in-browser similarity, no model or network needed."""
    import numpy as np

    by_id = {}
    for k, f, v in conn.execute("SELECT owner,facet,embedding FROM vectors"):
        if f in FACETS:
            by_id[k] = by_id.get(k, 0) + np.frombuffer(v, dtype="<f4")
    return {
        k: np.rint(127 * v / np.linalg.norm(v)).astype(int).tolist()
        for k, v in by_id.items()
    }


def render(data):
    conn = connect(data)
    try:
        payload = json.dumps(
            dict(data, vectors=browser_vectors(conn)),
            ensure_ascii=False,
            separators=(",", ":"),
        ).replace("<", r"\u003c")
    finally:
        conn.close()

    def read(name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    return (
        read("page.html")
        .replace("/*CSS*/", read("style.css"))
        .replace("/*JS*/", read("app.js"))
        .replace("/*DATA*/", payload)
    )
