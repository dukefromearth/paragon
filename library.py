"""Read-only passage retrieval and atomic SQLite publication."""

import re
import sqlite3
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORE = ROOT / ".research"
DB = STORE / "paragon.db"
SCHEMA = """
CREATE TABLE topics(domain TEXT, topic TEXT, doc INTEGER, PRIMARY KEY(domain,topic,doc));
CREATE TABLE passages(id INTEGER PRIMARY KEY, doc INTEGER, page INTEGER, heading TEXT,
    text TEXT NOT NULL CHECK(length(trim(text))>0));
CREATE INDEX by_document ON passages(doc,id);
CREATE VIRTUAL TABLE terms USING fts5(heading,text,content=passages,content_rowid=id,
    tokenize='porter unicode61');
CREATE TABLE vectors(id INTEGER PRIMARY KEY REFERENCES passages(id), embedding BLOB NOT NULL);
CREATE TABLE encoder(revision TEXT PRIMARY KEY, dimensions INTEGER NOT NULL);
"""

STOP = set(
    "a an and are as at be by can could did do does for from game games has have how i in is it me my of on or our should that the their them these they this to was we what when where which who why will with would you your".split()
)


def connect(path=DB):
    if not path.is_file():
        raise ValueError("No local index. Run paragon build after importing documents.")
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def build(items, topics, path=DB, encoder=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        out = Path(temp.name)
    try:
        with closing(sqlite3.connect(out)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO topics VALUES(?,?,?)", topics)
            db.executemany(
                "INSERT INTO passages(doc,page,heading,text) VALUES (?,?,?,?)", items
            )
            db.execute("INSERT INTO terms(terms) VALUES('rebuild')")
            if encoder:
                encoder.index(db)
            verify(db)
        out.replace(path)
    except sqlite3.IntegrityError as e:
        raise ValueError(f"Invalid index: {e}") from e
    finally:
        out.unlink(missing_ok=True)


def check_terms(db):
    try:
        db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
    except sqlite3.DatabaseError as exc:
        raise ValueError("Full-text index disagrees with article text") from exc


def verify(db):
    # GOTCHA: FTS5 external content can be stale while PRAGMA integrity_check passes.
    # Its consistency check uses a write command. Check read-only installs on a copy.
    if db.in_transaction:
        check_terms(db)
    else:
        with closing(sqlite3.connect(":memory:")) as scratch:
            db.backup(scratch)
            check_terms(scratch)
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite integrity check failed")
    docs, count = db.execute(
        "SELECT count(DISTINCT doc), count(*) FROM passages"
    ).fetchone()
    ids = {i for (i,) in db.execute("SELECT DISTINCT doc FROM passages")}
    if not count or ids != {
        i for (i,) in db.execute("SELECT DISTINCT doc FROM topics")
    }:
        raise ValueError("Missing document or topic")
    vectors = db.execute("SELECT count(*) FROM vectors").fetchone()[0]
    config = db.execute("SELECT revision, dimensions FROM encoder").fetchall()
    if config or vectors:
        if (
            len(config) != 1
            or count != vectors
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("Incomplete semantic index")
        from struct import iter_unpack

        width = config[0][1]
        for i, v in db.execute("SELECT id,embedding FROM vectors"):
            if (
                len(v) != width * 4
                or not abs(sum(x * x for (x,) in iter_unpack("<f", v)) - 1) < 0.001
            ):
                raise ValueError(f"Invalid vector p{i}")
    return dict(documents=docs, passages=count, vectors=vectors)


def read(db, i):
    row = db.execute("SELECT heading,text FROM passages WHERE id=?", (i,)).fetchone()
    if not row:
        raise ValueError(f"Unknown passage p{i}")
    return dict(id=f"p{i}", heading=row[0], text=row[1])


def context(db, i, radius):
    doc = db.execute("SELECT doc FROM passages WHERE id=?", (i,)).fetchone()
    if not doc:
        raise ValueError(f"Unknown passage p{i}")
    return [
        read(db, k)
        for (k,) in db.execute(
            "SELECT id FROM passages WHERE doc=? AND id BETWEEN ? AND ? ORDER BY id",
            (doc[0], i - radius, i + radius),
        )
    ]


def scope(domain=None, topic=None):
    if domain:
        return " WHERE doc IN (SELECT doc FROM topics WHERE domain=?)", [domain]
    if topic:
        return " WHERE doc IN (SELECT doc FROM topics WHERE topic=?)", [topic]
    return "", []


def lexical(db, query, domain=None, topic=None, limit=80):
    words = re.findall(r"\w+", query.casefold())
    terms = list(dict.fromkeys(w for w in words if w not in STOP)) or words
    if not terms:
        return []
    expr = " OR ".join('"' + w + '"' for w in terms[:128])
    where, args = scope(domain, topic)
    if where:
        where = " AND rowid IN (SELECT id FROM passages" + where + ")"
    return [
        i
        for (i,) in db.execute(
            "SELECT rowid FROM terms WHERE terms MATCH ?"
            + where
            + " ORDER BY bm25(terms,2,1),rowid LIMIT ?",
            [expr, *args, limit],
        )
    ]


def fuse(*rankings):
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, k in enumerate(ranking, 1):
            scores[k] += 1 / (60 + rank)
    return sorted(scores, key=scores.get, reverse=True)
