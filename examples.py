"""Offline experiments keyed by their field guide entries."""

from itertools import permutations


def _number(label, default, low, high):
    return {"label": label, "default": default, "min": low, "max": high}


def _choice(label, default, *choices):
    return {"label": label, "default": default, "choices": list(choices)}


EXAMPLES = {
    "carryover-incentives": {
        "title": "Can one extra goal erase a win?",
        "description": (
            "B beat A 2–1. C beat B 1–0. Vary A’s goals against C. All three teams "
            "finish on three points. The top two advance by goal difference, then goals scored. "
            "A carries only points earned against qualifiers (selective) or half of all points (half)."
        ),
        "parameters": {
            "goals": _number("Goals for A against C", 3, 3, 7),
            "carry": _choice("Carryover", "selective", "selective", "half"),
        },
    },
    "answer-uniqueness": {
        "title": "One answer or one arrangement?",
        "description": (
            "Seat Ada, Bo and Cy in a row. Compare what is forced with what can vary. "
            "Use true to apply a clue or false to omit it. Choose seat 0 for first, 1 for second or 2 for last."
        ),
        "parameters": {
            "ada": _choice("Ada is first", True, True, False),
            "bo": _choice("Bo sits before Cy", False, True, False),
            "seat": _number("Seat", 0, 0, 2),
        },
    },
    "nonogram-overlap": {
        "title": "Which cells must be filled?",
        "description": (
            "Slide a single solid run across an otherwise empty row. "
            "The bottom row shows cells common to every placement. # marks a filled cell."
        ),
        "parameters": {
            "len": _number("Row length", 5, 2, 12),
            "run": _number("Run length (at most len)", 3, 1, 12),
        },
    },
    "dry-spell": {
        "title": "How long is a run of bad luck?",
        "description": (
            "Each attempt has the same drop chance and is independent. "
            "Measure the chance of no drops over the whole window."
        ),
        "parameters": {
            "rate": _number("Drop chance (%)", 10, 0, 100),
            "tries": _number("Attempts", 20, 1, 100),
        },
    },
    "snowball": {
        "title": "How far ahead can a lead grow?",
        "description": (
            "Two towns begin at 10 and 8 units of capacity. Compare reinvesting a fixed "
            "share every round with adding an equal amount to both. Fractional capacity is allowed."
        ),
        "parameters": {
            "share": _number("Reinvest (%)", 50, 0, 100),
            "rounds": _number("Rounds", 2, 1, 10),
        },
    },
}


def _options(spec):
    if "choices" in spec:
        return "|".join(str(v).lower() for v in spec["choices"])
    return f"{spec['min']}–{spec['max']}"


def format_parameters(cid):
    specs = EXAMPLES[cid]["parameters"]
    return "  ".join(
        f"{name}={str(spec['default']).lower()} ({_options(spec)})"
        for name, spec in specs.items()
    ) + ("  run ≤ len" if cid == "nonogram-overlap" else "")


def _parse(name, value, spec):
    if "choices" in spec:
        for option in spec["choices"]:
            if value.lower() == str(option).lower():
                return option
    elif value.isdecimal() and spec["min"] <= int(value) <= spec["max"]:
        return int(value)
    raise ValueError(f"Invalid {name}={value!r}. Choose {_options(spec)}.")


def run(cid, assignments):
    if cid not in EXAMPLES:
        raise ValueError(f"Unknown example {cid!r}. Choose from {', '.join(EXAMPLES)}.")
    specs = EXAMPLES[cid]["parameters"]
    params = {k: v["default"] for k, v in specs.items()}
    seen = set()
    for arg in assignments:
        name, _, value = arg.partition("=")
        if not name or not value:
            raise ValueError(f"Expected NAME=VALUE, got {arg!r}.")
        if name not in specs:
            raise ValueError(
                f"Unknown parameter {name!r}. Choose from {', '.join(specs)}."
            )
        if name in seen:
            raise ValueError(f"Specify {name} only once.")
        seen.add(name)
        params[name] = _parse(name, value, specs[name])
    if cid == "nonogram-overlap" and params["run"] > params["len"]:
        # GOTCHA: The run's maximum follows the row length, including on a two-cell row.
        if "run" in seen:
            raise ValueError("run cannot exceed len.")
        params["run"] = params["len"]
    return {"id": cid, "parameters": params, "results": _calculate(cid, params)}


def _calculate(cid, p):
    if cid == "carryover-incentives":
        goals = p["goals"]
        standings = [
            {"team": "A", "difference": goals - 3, "scored": 1 + goals},
            {"team": "B", "difference": 0, "scored": 2},
            {"team": "C", "difference": 3 - goals, "scored": 3},
        ]
        standings.sort(key=lambda row: (row["difference"], row["scored"]), reverse=True)
        qualifiers = [row["team"] for row in standings[:2]]
        points = 1.5 if p["carry"] == "half" else (3 if "C" in qualifiers else 0)
        return {"standings": standings, "qualifiers": qualifiers, "points": points}
    if cid == "answer-uniqueness":
        names = {"A": "Ada", "B": "Bo", "C": "Cy"}
        seats = [
            "".join(order)
            for order in permutations(names)
            if (not p["ada"] or order[0] == "A")
            and (not p["bo"] or order.index("B") < order.index("C"))
        ]
        answers = dict.fromkeys(names[order[p["seat"]]] for order in seats)
        return {"arrangements": seats, "answers": list(answers)}
    if cid == "nonogram-overlap":
        length, size = p["len"], p["run"]
        rows = [
            "." * i + "#" * size + "." * (length - size - i)
            for i in range(length - size + 1)
        ]
        overlap = "".join("#" if "." not in col else "." for col in zip(*rows))
        forced = [i for i, cell in enumerate(overlap, 1) if cell == "#"]
        return {"placements": rows, "overlap": overlap, "forced_positions": forced}
    if cid == "dry-spell":
        return {"no_drop_percent": 100 * (1 - p["rate"] / 100) ** p["tries"]}
    if cid == "snowball":
        gaps = [2 * (1 + p["share"] / 100) ** i for i in range(p["rounds"] + 1)]
        return {"reinvested_gaps": gaps, "equal_grants_gap": 2}


def format_result(cid, result):
    example = EXAMPLES[cid]
    params, r = result["parameters"], result["results"]
    lines = [example["title"], example["description"], ""]
    for name, value in params.items():
        label = example["parameters"][name]["label"]
        lines.append(f"{name}={str(value).lower()}  {label}")
    lines.append("")
    if cid == "carryover-incentives":
        rival = r["qualifiers"][1]
        outcome = "lost to B" if rival == "B" else "beat C"
        lines += [
            f"A carries {r['points']} points after winning {params['goals']}–2.",
            f"A and {rival} advance. A {outcome}.",
            "Team  Goal difference  Goals scored",
        ]
        for row in r["standings"]:
            difference = f"{row['difference']:+}" if row["difference"] else "0"
            lines.append(f"{row['team']:4} {difference:>16} {row['scored']:13}")
    elif cid == "answer-uniqueness":
        seats = r["arrangements"]
        position = ("first", "second", "last")[params["seat"]]
        lines += [
            f"Who sits {position}? " + " or ".join(r["answers"]),
            f"{len(seats)} possible arrangement{'s' if len(seats) != 1 else ''}  "
            + "  ".join(seats),
        ]
    elif cid == "nonogram-overlap":
        forced, rows = r["forced_positions"], r["placements"]
        lines += [
            f"Forced cells  {len(forced)}    Placements  {len(rows)}",
            *rows,
            "",
            r["overlap"],
            "Forced positions from the left  " + ", ".join(map(str, forced))
            if forced
            else "No position is shared by every placement.",
        ]
    elif cid == "dry-spell":
        percent = r["no_drop_percent"]
        chance = f"{percent:.2f}" if percent else "0"
        if 0 < percent < 0.01:
            chance = "<0.01"
        lines.append(f"{chance}% chance of zero drops")
    elif cid == "snowball":
        lines.append("Round  Reinvested gap  Equal grants gap")
        for i, gap in enumerate(r["reinvested_gaps"]):
            lines.append(f"{i:5} {gap:15.2f} {r['equal_grants_gap']:17.2f}")
    return "\n".join(lines)
