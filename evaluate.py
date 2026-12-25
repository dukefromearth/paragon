"""Small retrieval smoke test over the installed index. No generative judge."""

import json
import re
from contextlib import closing

import corpus
import library
import semantic


def evaluate(db, probes, keys):
    rank = semantic.Ranking(db)
    vectors = semantic.encode([q for q, _, _ in probes], query=True)
    results = {key: [] for key in ("bm25", "dense", "hybrid")}
    for v, (query, expected, pattern) in zip(vectors, probes, strict=True):
        words = library.lexical(db, query)
        dense = rank.closest(v)
        wanted = {keys[item] for item in expected.split("|")}
        for name, ids in zip(
            results, [words, dense, library.fuse(words, dense)], strict=True
        ):
            top = [
                db.execute("SELECT doc,text FROM passages WHERE id=?", (i,)).fetchone()
                for i in ids[:5]
            ]
            hits = [text for doc, text in top if doc in wanted]
            found = any(re.search(pattern, text, re.I) for text in hits)
            if not found:
                print(f"miss  {name}  {query}")
            results[name].append((bool(hits), found))
    for name, cases in results.items():
        docs, passages = map(sum, zip(*cases))
        print(
            f"{name}  documents@5 {docs}/{len(cases)}  passages@5 {passages}/{len(cases)}"
        )


if __name__ == "__main__":
    probes = json.loads((library.ROOT / "probes.json").read_text())
    with closing(library.connect()) as db:
        rows, topics, keys = corpus.project(corpus.BUDGET)
        if (
            rows
            != db.execute(
                "SELECT doc,page,heading,text FROM passages ORDER BY id"
            ).fetchall()
            or topics
            != db.execute("SELECT * FROM topics ORDER BY domain,topic,doc").fetchall()
        ):
            raise SystemExit(
                "Index differs from current inputs. Rebuild before evaluating."
            )
        evaluate(db, probes, keys)
