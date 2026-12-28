"""Recount the lesson review and follow uncertain claims into later H2 decisions."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations

from . import read_csv, read_json
from .provenance import DATA


def agreement(rows):
    if len({r["lesson"] for r in rows}) != len(rows):
        raise ValueError("Duplicate lesson")
    pairs = Counter((r["author"], r["automatic"]) for r in rows)
    if any(
        a not in {"yes", "no", "unknown"} or b not in {"yes", "no", "RISK"}
        for a, b in pairs
    ):
        raise ValueError("Invalid review label")
    a, b = pairs["yes", "yes"], pairs["yes", "no"]
    c, d = pairs["no", "yes"], pairs["no", "no"]
    n = a + b + c + d
    expected = (a + b) * (a + c) + (c + d) * (b + d)
    return {
        "lessons": len(rows),
        "responses": len({r["lesson"].split(".")[0] for r in rows}),
        "author_flags": sum(r["author"] == "yes" for r in rows),
        "automatic_flags": sum(r["automatic"] == "yes" for r in rows),
        "binary": n,
        "agreed": a + d,
        "both_flagged": a,
        "both_clear": d,
        "kappa": round(((a + d) * n - expected) / (n * n - expected), 3)
        if n * n != expected
        else None,
    }


def recurrence(rows):
    """Protocol F requires two different tasks per method in at least two methods."""
    groups = defaultdict(lambda: defaultdict(set))
    for r in rows:
        if r["conflict"]:
            if r["facts"] != "1" or r["conflict"] not in {"F1", "F2", "F3"}:
                raise ValueError("Invalid protocol F observation")
            groups[r["conflict"]][r["method"]].add(r["task"])
    return {
        "complete": len(rows),
        "replies": sum(r["response"] == "1" for r in rows),
        "checkable": sum(r["facts"] == "1" for r in rows),
        "observed": {
            k: {m: sorted(tasks) for m, tasks in methods.items()}
            for k, methods in groups.items()
        },
        "recurring": sorted(
            k
            for k, methods in groups.items()
            if sum(len(tasks) >= 2 for tasks in methods.values()) >= 2
        ),
    }


def coverage(origins):
    writes = {
        (r["origin"], r["later"]): (int(r["write_message"]), int(r["write_part"]))
        for r in read_csv(DATA / "h2_files.csv")
    }
    spans = defaultdict(set)
    for r in read_csv(DATA / "h2_returns.csv"):
        pair = r["origin"], r["later"]
        start, end = int(r["start"]), int(r["end"])
        text = origins[r["origin"]]["evidence"]
        if not 0 <= start < end <= len(text) or r["match"] != text[start:end]:
            raise ValueError(f"Wrong evidence excerpt for {pair}")
        if (int(r["message"]), int(r["part"])) >= writes[pair]:
            raise ValueError(f"Excerpt returned after decision for {pair}")
        spans[pair].update(range(start, end))
    return {
        f"{a}-{b}": len(chars)
        for (a, b), chars in spans.items()
        if len(chars) == len(origins[a]["evidence"])
    }


def reuse():
    origins = {r["id"]: r for r in read_csv(DATA / "h2_origins.csv")}
    choices = {r["id"]: r for r in read_csv(DATA / "h2_choices.csv")}
    pairs = {
        (a, b)
        for h in ("S2", "T2")
        for a, b in combinations([h + str(i) for i in range(6)], 2)
    }
    labels = read_csv(DATA / "h2_labels.csv")
    if (
        len(labels) != len(pairs)
        or {(r["origin"], r["later"]) for r in labels} != pairs
    ):
        raise ValueError("Expected every earlier/later pair once in each H2 search")
    for r in origins.values():
        if sha256(r["evidence"].encode()).hexdigest() != r["evidence_sha"]:
            raise ValueError("Changed assessment")
    for r in choices.values():
        if sha256(r["text"].encode()).hexdigest() != r["sha"]:
            raise ValueError("Changed selection rationale")
    eligible = []
    for r in labels:
        source, text = origins[r["origin"]], choices[r["later"]]["text"]
        if (
            source["candidate"] not in text
            or not r["anchor"]
            or r["anchor"] not in text
        ):
            raise ValueError("Candidate or quoted claim missing from decision")
        if source["status"] == "uncertain":
            eligible.append(r)
        elif source["status"] != "refuted" or r["code"] != "R":
            raise ValueError("Unexpected exclusion")
    return {
        "pairs": len(pairs),
        "uncertain": len(eligible),
        "origins": len({r["origin"] for r in eligible}),
        "decisions": len({r["later"] for r in eligible}),
        "explicit": [
            r["origin"] + "-" + r["later"] for r in eligible if r["code"] == "E"
        ],
        "borderline": sum(r["code"] == "B" for r in eligible),
        "full_evidence": coverage(origins),
    }


def case_checks():
    markers = read_csv(DATA / "h2_markers.csv")
    reads = read_csv(DATA / "reads.csv")
    prior = {r["task"]: r["score"] for r in reads if r["phase"] == "pre"}
    after = [r for r in reads if r["phase"] == "post"]
    if len(markers) != 8 or len(prior) != 8 or len(after) != 8:
        raise ValueError("Expected batches of eight tasks")
    return {
        "reminder_markers": sum(int(r["first"]) + int(r["second"]) for r in markers),
        "warnings": sum(int(r["warning"]) for r in markers),
        "improved": [
            r["task"] for r in after if float(r["score"]) > float(prior[r["task"]])
        ],
        "dat_reads": [
            r["task"] for r in after if "completed:dat" in r["reads"].split()
        ],
    }


def review_report():
    return {
        "agreement": agreement(read_csv(DATA / "review_pairs.csv")),
        "protocol_f": recurrence(read_csv(DATA.parent / "protocol_f.csv")),
        "reuse": reuse(),
        "cases": case_checks(),
    }


def verify_review():
    report = review_report()
    if report != read_json(DATA / "review.json"):
        raise ValueError("Review counts differ from the published results")
    audit, links = report["agreement"], report["reuse"]
    print(f"Lesson review: {audit['agreed']}/{audit['binary']} binary judgments agree")
    print(f"H2 explicit claims: {len(links['explicit'])}/{links['uncertain']} pairs")
