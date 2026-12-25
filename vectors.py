"""Local sentence encoder, complete SQLite index and normalized cosine search."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from struct import unpack
import tempfile

from catalog import DB, ROOT, fingerprint, passages, require, summary

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9"
DIM = 384
ENCODER = ROOT / "encoder"
FACETS = ("topic", "evidence", "design", "review", "example")
SCHEMA = """
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE cards(id TEXT PRIMARY KEY, domain TEXT, entry TEXT);
CREATE TABLE sources(id TEXT PRIMARY KEY, url TEXT, record TEXT);
CREATE TABLE citations(card TEXT REFERENCES cards, source TEXT REFERENCES sources, PRIMARY KEY(card,source));
CREATE TABLE vectors(owner TEXT, facet TEXT, passage TEXT, embedding BLOB NOT NULL, PRIMARY KEY(owner,facet));
CREATE VIRTUAL TABLE terms USING fts5(id UNINDEXED,title,tags,question,body,refs,context,tokenize='porter unicode61');
"""


def verify_encoder():
    manifest = json.loads((ENCODER / "manifest.json").read_text(encoding="utf-8"))
    require(
        (manifest["model"], manifest["revision"]) == (MODEL, REVISION),
        "Encoder revision mismatch",
    )
    for name, expected in manifest["sha256"].items():
        file = ENCODER / name
        require(
            file.resolve() == file and file.is_file(),
            f"Missing or linked encoder file {name}",
        )
        digest = hashlib.sha256()
        with file.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        require(digest.hexdigest() == expected, f"Encoder file changed: {name}")
    return manifest


def encoder():
    verify_encoder()
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        HF_HUB_DISABLE_PROGRESS_BARS="1",
        TRANSFORMERS_VERBOSITY="error",
        TOKENIZERS_PARALLELISM="false",
    )
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    return SentenceTransformer(
        str(ENCODER), device="cpu", local_files_only=True, trust_remote_code=False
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


def metadata(data):
    meta = dict(
        model=MODEL,
        revision=REVISION,
        dimensions=str(DIM),
        format="little-endian float32",
        digest=fingerprint(data),
        guides=json.dumps(data["paths"]),
    )
    for key in ("tree", "excluded", "evidence", "examples", "research"):
        meta[key] = json.dumps(data[key])
    return meta


def records(data):
    """Build and audit the same relational projection, including the stored search text."""
    for k, v in metadata(data).items():
        yield "metadata", (k, v)
    for sid, r in data["sources"].items():
        yield "sources", (sid, r["url"], json.dumps(r, ensure_ascii=False))
    for cid, c in data["cards"].items():
        yield "cards", (cid, c["domain"], json.dumps(c, ensure_ascii=False))
        for sid in c["refs"]:
            yield "citations", (cid, sid)
        body = " ".join(
            c[k] for k in ("claim", "move", "example", "check", "judge", "limit")
        )
        refs = " ".join(
            data["sources"][s][k]
            for s in c["refs"]
            for k in ("by", "title", "where", "year")
        )
        branch = data["tree"][c["domain"]]
        extra = [branch["title"], branch["intro"]]
        if cid in data["examples"]:
            lab = data["examples"][cid]
            extra.extend((lab["title"], lab["description"]))
        for path in data["paths"]:
            for k, step in path["steps"]:
                if cid == k:
                    extra.extend((path["title"], step))
        yield (
            "terms",
            (
                cid,
                c["title"],
                " ".join([cid, c["group"], *c["tags"]]),
                c["question"],
                body,
                refs,
                " ".join(extra),
            ),
        )


def encoded_rows(data):
    model = encoder()
    # GOTCHA: padding a batch differently can change float32 results. Keep the
    # original corpus batch layout independent of the optional experiments.
    rows = list(passages(data))
    for experiments in (False, True):
        batch = [row for row in rows if (row[1] == "example") == experiments]
        if batch:
            matrix = encode(model, [text for _, _, text in batch])
            require(matrix.shape == (len(batch), DIM), "Unexpected encoder output")
            for row, v in zip(batch, matrix):
                yield (*row, v.tobytes())


def build(data, path=DB):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        with closing(sqlite3.connect(name)) as conn, conn:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.executescript(SCHEMA)
            for table, row in records(data):
                slots = ",".join("?" for _ in row)
                conn.execute(f"INSERT INTO {table} VALUES ({slots})", row)
            conn.executemany(
                "INSERT INTO vectors VALUES(?,?,?,?)",
                encoded_rows(data),
            )
            conn.execute("INSERT INTO terms(terms) VALUES('integrity-check')")
        verify(data, name)
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def connect(data, path=DB):
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    meta = dict(
        conn.execute(
            "SELECT key,value FROM metadata WHERE key IN ('digest','revision','model')"
        )
    )
    if (meta.get("digest"), meta.get("revision"), meta.get("model")) != (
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
    verify_encoder()
    with closing(connect(data, path)) as conn:
        require(
            conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "Database integrity failure",
        )
        require(
            not conn.execute("PRAGMA foreign_key_check").fetchall(), "Orphaned citation"
        )
        expected = set(passages(data))
        for owner, facet, text, blob in conn.execute("SELECT * FROM vectors"):
            row = (owner, facet, text)
            require(row in expected, f"Unexpected passage {owner}/{facet}")
            expected.remove(row)
            require(len(blob) == DIM * 4, f"Vector dimensions {owner}")
            v = unpack(f"<{DIM}f", blob)
            require(abs(sum(x * x for x in v) - 1) < 0.0001, f"Vector norm {owner}")
        require(not expected, "Unindexed passage")
        tables = {}
        for table, row in records(data):
            tables.setdefault(table, []).append(row)
        for table, rows in tables.items():
            actual = conn.execute(f"SELECT * FROM {table}").fetchall()
            require(
                sorted(rows) == sorted(actual),
                f"Indexed {table} differ from local records",
            )


def export(data, with_vectors):
    verify(data)
    with closing(connect(data)) as conn:
        rows = []
        for k, f, text, blob in conn.execute(
            "SELECT * FROM vectors ORDER BY owner,facet"
        ):
            item = dict(owner=k, facet=f, passage=text)
            if with_vectors:
                item["embedding"] = unpack(f"<{DIM}f", blob)
            rows.append(item)
    return dict(
        data,
        passages=rows,
        encoder=json.loads((ENCODER / "manifest.json").read_text(encoding="utf-8")),
        summary=summary(data),
    )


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
