"""Reconcile search and validation usage against the recorded selection gates."""

from collections import Counter
from decimal import Decimal

from . import RESULTS, SWE_RESULTS, TERMINAL_RESULTS, read_csv, read_json

DATA = RESULTS / "costs"
OPTIMIZER = {"selection", "patch", "reflection"}


def cost_report(rows):
    expected = set()
    for bench, folder in (("SWE", SWE_RESULTS), ("TB", TERMINAL_RESULTS)):
        for step in read_csv(folder / "iterations.csv"):
            key = (bench, step["arm"], step["step"])
            expected.add((bench, step["arm"], "0", "seed_val"))
            for stage in OPTIMIZER | {"train_before", "train_after"}:
                expected.add((*key, stage))
            if step["to_val"] == "1":
                expected.add((*key, "candidate_val"))

    totals = {}
    for row in rows:
        key = tuple(row[k] for k in ("benchmark", "arm", "step", "stage"))
        if key not in expected:
            raise ValueError(f"Duplicate or unexpected stage: {key}")
        expected.remove(key)
        model = "glm-5.3" if row["stage"] in OPTIMIZER else "qwen3.7-plus"
        usage = [
            int(row[k]) for k in ("uncached", "cache_write", "cache_read", "output")
        ]
        if model != row["model"] or min(usage) < 0 or sum(usage) != int(row["tokens"]):
            raise ValueError(f"Model or token mismatch: {key}")
        cost = Decimal(row["usd"])
        if not cost.is_finite() or cost < 0 or int(row["requests"]) <= 0:
            raise ValueError(f"Invalid receipt: {key}")
        entry = totals.setdefault("-".join(key[:2]), Counter())
        entry["tokens"] += sum(usage)
        entry["requests"] += int(row["requests"])
        entry[model] += cost
        entry["usd"] += cost
    if expected:
        raise ValueError(f"Missing search stages: {sorted(expected)}")
    return {
        arm: {k: str(v) if isinstance(v, Decimal) else v for k, v in row.items()}
        for arm, row in totals.items()
    }


def verify_costs():
    totals = cost_report(read_csv(DATA / "stages.csv"))
    if totals != read_json(DATA / "summary.json"):
        raise ValueError("Published costs differ from the receipt totals")
    usd = sum(Decimal(r["usd"]) for r in totals.values())
    tokens = sum(r["tokens"] for r in totals.values())
    print(f"Search and validation: {tokens:,} tokens, USD {usd:.2f}")
