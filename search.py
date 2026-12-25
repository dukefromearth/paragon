"""Ranking by evidence passage and keyword. No network calls."""

import re
import math
from collections import defaultdict
import vectors

STOP = set(
    "a an and are as at be by can could did do does for from game games has have how i in is it me my of on or our should that the their them these they this to was we what when where which who why will with would you your".split()
)


def find(d, conn, query, semantic=None, domain=None, kind=None, facet=None):
    words = re.findall(r"\w+", query.lower())
    tokens = sorted(set(words) - STOP) or words
    if not tokens:
        return []
    expr = " OR ".join('"' + w + '"' for w in tokens)
    rows = conn.execute(
        "SELECT id, -bm25(terms,0,6,5,4,1,1.5,0.7) AS weight FROM terms WHERE terms MATCH ?",
        (expr,),
    )
    lexical = dict(rows)
    top = max(lexical.values(), default=0) or 1
    dense, best, lift = defaultdict(float), {}, defaultdict(float)
    domains = {}
    if semantic:
        paths = {p["id"]: p for p in d["paths"]}
        for k, f, s in semantic.search(query):
            if f == "domain" and not facet:
                domains[k] = s
            if f == "guide" and not facet:
                for i, (cid, _) in enumerate(paths[k]["steps"]):
                    lift[cid] = max(lift[cid], max(0, s - 0.35) * 0.32 / (i + 1))
            if f == "source" and not facet:
                for cid in d["sources"][k]["cards"]:
                    if s * 0.85 > dense[cid]:
                        dense[cid], best[cid] = s * 0.85, f
            if f in vectors.FACETS and (not facet or f == facet):
                w = s * (1.04 if f == "topic" else 1)
                if w > dense[k]:
                    dense[k], best[k] = w, f

    def phrase(text):
        return " ".join(re.findall(r"\w+", text.casefold()))

    def guides(cid):
        return [p["id"] for p in d["paths"] if any(k == cid for k, _ in p["steps"])]

    normalized = phrase(query)
    hits = []
    for cid, c in d["cards"].items():
        if (domain and domain != c["domain"]) or (kind and kind != c["kind"]):
            continue
        score = lexical.get(cid, 0) / top
        if semantic:
            if dense[cid] or score:
                score = (
                    0.23 * score
                    + dense[cid]
                    + lift[cid]
                    + 0.07 * domains.get(c["domain"], 0)
                )
        if query.casefold() == cid or normalized == phrase(c["title"]):
            score += 2
        elif normalized and normalized in {phrase(tag) for tag in c["tags"]}:
            score += 1
        elif score and any(
            " " in t and " " + t + " " in " " + normalized + " "
            for t in map(phrase, c["tags"])
        ):
            score += 0.18
        if score > 0:
            hits.append(
                dict(
                    id=cid,
                    domain=c["domain"],
                    group=c["group"],
                    title=c["title"],
                    question=c["question"],
                    kind=c["kind"],
                    match=best.get(cid, "words"),
                    keyword_overlap=cid in lexical,
                    score=round(score, 5),
                    guides=guides(cid),
                    refs=c["refs"],
                )
            )
    ranked = sorted(hits, key=lambda r: (-r["score"], r["id"]))
    if semantic and not any(r["keyword_overlap"] for r in ranked):
        for row in ranked:
            row["warning"] = (
                "No matching terms. These are vector neighbors only. Try a game mechanic or a concrete symptom."
            )
    return ranked


def related(d, conn, cid):
    from struct import unpack

    matrix = defaultdict(list)
    for k, f, v in conn.execute("SELECT owner,facet,embedding FROM vectors"):
        if f in vectors.FACETS:
            matrix[k].append(unpack("<384f", v))

    def unit(rows):
        v = list(map(sum, zip(*rows)))
        norm = math.sqrt(sum(x * x for x in v))
        return [x / norm for x in v]

    a = unit(matrix.pop(cid))
    return sorted(
        [
            dict(
                id=k,
                title=d["cards"][k]["title"],
                domain=d["cards"][k]["domain"],
                similarity=round(sum(x * y for x, y in zip(a, unit(rows))), 4),
            )
            for k, rows in matrix.items()
        ],
        key=lambda r: -r["similarity"],
    )
