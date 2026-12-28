"""Evaluate frozen harnesses on the other benchmark, without rerunning H0."""

from itertools import product

from . import ROOT, SWE_RESULTS, SWE_SEARCH, TERMINAL_RESULTS, read_csv, read_json
from .repeats import REPEATS, paired

TRANSFER = ROOT / "results/transfer"


def summarize(rows, key, tasks, arms):
    tasks = list(tasks)
    index = {(r["repeat"], r[key]): r for r in rows}
    if len(index) != len(rows) or set(index) != set(product(REPEATS, tasks)):
        raise ValueError("Expected one pair of scores per task and repeat")
    if any(r.get(arm) not in ("0", "1") for r in rows for arm in arms):
        raise ValueError("Missing or nonbinary transfer score")

    report = {}
    for arm in arms:
        solved = [sum(int(index[r, t][arm]) for t in tasks) for r in REPEATS]
        report[arm] = {"solved": solved, "total_solved": sum(solved)}
    return report


def compare_baseline(folder, tasks, rows, arms):
    report = summarize(rows, "task_id", tasks, arms)
    baseline = {
        (r["repeat"], r["task_id"]): int(r["score"])
        for r in read_csv(folder / "runs.csv")
        if r["variant"] == "H0"
    }
    for arm in arms:
        scores = {(r["repeat"], r["task_id"]): int(r[arm]) for r in rows}
        report[f"{arm}-H0"] = paired(
            [[scores[r, t] - baseline[r, t] for r in REPEATS] for t in tasks]
        )
    return report


def transfer_report():
    swe = read_csv(TRANSFER / "terminal_to_swe.csv")
    tb = read_csv(TRANSFER / "swe_to_terminal.csv")
    numbering = {(r["task_number"], r["task_id"]) for r in tb}
    if len(numbering) != 40 or {n for n, _ in numbering} != set(map(str, range(1, 41))):
        raise ValueError(
            "Terminal task numbers must map to the same IDs in all repeats"
        )
    return {
        "terminal_to_swe": compare_baseline(
            SWE_RESULTS,
            read_json(SWE_SEARCH / "plan.json")["test"],
            swe,
            ("TB_H1", "TB_H2"),
        ),
        "swe_to_terminal": compare_baseline(
            TERMINAL_RESULTS,
            read_json(TERMINAL_RESULTS / "plan.json")["test"],
            tb,
            ("SWE_H1", "SWE_H2"),
        ),
    }
