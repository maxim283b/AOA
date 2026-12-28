"""Paired sign-flip tests on task totals, with Holm correction within each family."""

from collections import Counter, defaultdict
from itertools import combinations

from . import SWE_RESULTS, TERMINAL_RESULTS, read_csv
from .transfer import TRANSFER


def sign_flip(differences):
    """Count all equally likely signs under the symmetric null. Ties cancel."""
    counts = Counter({0: 1})
    for delta in differences:
        if delta:
            updated = Counter()
            for total, weight in counts.items():
                updated[total + delta] += weight
                updated[total - delta] += weight
            counts = updated
    observed = abs(sum(differences))
    return sum(n for t, n in counts.items() if abs(t) >= observed) / counts.total()


def holm(values):
    adjusted = {}
    running = 0
    for rank, key in enumerate(sorted(values, key=values.get)):
        running = max(running, (len(values) - rank) * values[key])
        adjusted[key] = min(1, running)
    return adjusted


def task_totals(folder, transfer_file, arms):
    totals = defaultdict(Counter)
    for row in read_csv(folder / "runs.csv"):
        totals[row["variant"]][row["task_id"]] += int(row["score"])
    for row in read_csv(TRANSFER / transfer_file):
        for arm in arms:
            totals[arm][row["task_id"]] += int(row[arm])
    if any(scores.keys() != totals["H0"].keys() for scores in totals.values()):
        raise ValueError("Mismatched tasks between harnesses")
    return totals


def comparisons():
    families = {"direct": {}, "transfer": {}}
    for target, folder, filename, incoming in [
        ("SWE", SWE_RESULTS, "terminal_to_swe.csv", ("TB_H1", "TB_H2")),
        ("TB", TERMINAL_RESULTS, "swe_to_terminal.csv", ("SWE_H1", "SWE_H2")),
    ]:
        totals = task_totals(folder, filename, incoming)
        for ref, arm in combinations(("H0", "H1", "H2", *incoming), 2):
            diff = [totals[arm][t] - totals[ref][t] for t in totals["H0"]]
            family = "transfer" if arm in incoming else "direct"
            families[family][f"{target} {arm}-{ref}"] = sign_flip(diff)

    for family, values in families.items():
        for contrast, adjusted in holm(values).items():
            yield {
                "family": family,
                "contrast": contrast,
                "p": values[contrast],
                "holm": adjusted,
            }
