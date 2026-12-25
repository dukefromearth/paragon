"""The authored data is the source of truth. Every derivative is disposable."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from examples import EXAMPLES

ROOT = Path(__file__).resolve().parent
DB = ROOT / "paragon.db"
ORDER = (
    "systems experience strategy logic worlds engineering social competition".split()
)
KINDS = {
    "theory": "A model, analysis or formal result under assumptions.",
    "study": "Observations in a particular sample or benchmark.",
    "spec": "Specification. A stated rule or documented behavior.",
    "implementation": "A concrete algorithm or shipped decision.",
    "practice": "A practitioner’s recommendation or interpretation.",
}
FIELDS = "id group title question claim kind move example check judge limit".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strings(row, names, context):
    for key in names:
        val = row.get(key)
        require(isinstance(val, str) and val.strip(), f"{context}: missing {key}")


def load(root=ROOT):
    tree, cards, sources, excluded = {}, {}, {}, []
    files = {p.stem: p for p in (root / "data").glob("*.json")}
    for slug in sorted(
        files, key=lambda s: (ORDER.index(s) if s in ORDER else len(ORDER), s)
    ):
        d = json.loads(
            files[slug].read_text(encoding="utf-8"), object_pairs_hook=unique
        )
        require(re.fullmatch("[a-z][a-z0-9-]*", slug), f"Invalid domain {slug}")
        strings(d, ("title", "intro"), slug)
        require(d["cards"] and d["sources"], f"Empty domain {slug}")
        tree[slug] = dict(title=d["title"], intro=d["intro"], groups={})
        for key, ref in d["sources"].items():
            sid = slug + "/" + key
            strings(ref, ("title", "by", "year", "url", "where"), sid)
            url = urlparse(ref["url"])
            require(
                url.scheme in ("https", "http") and url.hostname, f"{sid}: invalid URL"
            )
            sources[sid] = dict(ref, cards=[])
        for item in d.get("excluded", []):
            strings(item, ("url", "reason"), slug)
            excluded.append(dict(item, domain=slug))
        for c in d["cards"]:
            strings(c, FIELDS, slug)
            cid = c["id"]
            require(
                cid not in cards and re.fullmatch("[a-z][a-z0-9-]*", cid),
                f"Duplicate or bad ID {cid}",
            )
            require(c["kind"] in KINDS, f"{cid}: bad evidence type")
            for key in ("refs", "see", "tags"):
                a = c.get(key)
                require(
                    isinstance(a, list)
                    and a
                    and all(isinstance(x, str) and x.strip() for x in a)
                    and len(set(a)) == len(a),
                    f"{cid}: bad {key}",
                )
            c["refs"] = [slug + "/" + r for r in c["refs"]]
            for sid in c["refs"]:
                require(sid in sources, f"{cid}: missing {sid}")
                sources[sid]["cards"].append(cid)
            tree[slug]["groups"].setdefault(c["group"], []).append(cid)
            cards[cid] = dict(c, domain=slug)
    for sid, ref in sources.items():
        require(ref["cards"], f"{sid}: uncited source")
    for cid, c in cards.items():
        for other in c["see"]:
            require(other in cards and cid != other, f"{cid}: bad link {other}")
    paths = json.loads(
        (root / "paths.json").read_text(encoding="utf-8"), object_pairs_hook=unique
    )
    require(len({p["id"] for p in paths}) == len(paths), "Duplicate guide")
    for p in paths:
        strings(p, ("title", "id"), "guide")
        require(
            p["steps"] and re.fullmatch("[a-z][a-z0-9-]*", p["id"]), "Invalid guide"
        )
        for cid, step in p["steps"]:
            require(
                cid in cards and isinstance(step, str) and step.strip(),
                f"Bad step {cid}",
            )
    require(EXAMPLES.keys() <= cards.keys(), "Example without a linked entry")
    research = (root / "RESEARCH.md").read_text(encoding="utf-8")
    return dict(
        tree=tree,
        cards=cards,
        sources=sources,
        paths=paths,
        excluded=excluded,
        examples=EXAMPLES,
        evidence=KINDS,
        research=research,
    )


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"Duplicate JSON key {k}")
        result[k] = v
    return result


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def passages(data):
    """One evidence passage per finding. The origin stays attached through citations."""
    for cid, c in data["cards"].items():
        prefix = c["title"] + ". "
        yield (
            cid,
            "topic",
            " ".join((c["group"], prefix, c["question"], ", ".join(c["tags"]))),
        )
        yield cid, "evidence", prefix + c["claim"]
        yield cid, "design", prefix + c["move"] + " " + c["example"]
        yield (
            cid,
            "review",
            prefix + " ".join(c[k] for k in ("check", "judge", "limit")),
        )
    for sid, ref in data["sources"].items():
        yield (
            sid,
            "source",
            " · ".join(ref[k] for k in ("title", "by", "year", "where")),
        )
    for slug, branch in data["tree"].items():
        yield (
            slug,
            "domain",
            " ".join((branch["title"], branch["intro"], ", ".join(branch["groups"]))),
        )
    for p in data["paths"]:
        yield p["id"], "guide", " ".join([p["title"]] + [s for _, s in p["steps"]])

    for cid, lab in data["examples"].items():
        yield cid, "example", lab["title"] + " " + lab["description"]


def summary(d):
    return dict(
        domains=len(d["tree"]),
        groups=sum(len(v["groups"]) for v in d["tree"].values()),
        entries=len(d["cards"]),
        citations=len(d["sources"]),
        citation_links=sum(len(c["refs"]) for c in d["cards"].values()),
        urls=len({r["url"] for r in d["sources"].values()}),
        guides=len(d["paths"]),
        examples=len(d["examples"]),
        vectors=sum(1 for _ in passages(d)),
        exclusions=len(d["excluded"]),
        evidence=dict(Counter(c["kind"] for c in d["cards"].values())),
    )
