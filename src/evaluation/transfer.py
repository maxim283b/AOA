"""Evaluate frozen harnesses on the other benchmark, without rerunning H0."""

from itertools import product

from . import ROOT, SWE_RESULTS, SWE_SEARCH, read_csv, read_json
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


def transfer_report():
    tasks = read_json(SWE_SEARCH / "plan.json")["test"]
    swe = read_csv(TRANSFER / "terminal_to_swe.csv")
    tb = read_csv(TRANSFER / "swe_to_terminal.csv")
    on_swe = summarize(swe, "task_id", tasks, ("TB_H1", "TB_H2"))
    on_tb = summarize(tb, "task_number", map(str, range(1, 41)), ("SWE_H1", "SWE_H2"))

    # Only the SWE export has the task IDs needed to join historical controls.
    baseline = {
        (r["repeat"], r["task_id"]): int(r["score"])
        for r in read_csv(SWE_RESULTS / "runs.csv")
        if r["variant"] == "H0"
    }
    for arm in ("TB_H1", "TB_H2"):
        scores = {(r["repeat"], r["task_id"]): int(r[arm]) for r in swe}
        on_swe[f"{arm}-H0"] = paired(
            [[scores[r, t] - baseline[r, t] for r in REPEATS] for t in tasks]
        )
    return {"terminal_to_swe": on_swe, "swe_to_terminal": on_tb}
