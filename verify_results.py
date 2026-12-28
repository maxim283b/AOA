"""Recompute published results without model or network access."""

from evaluation import FULL, RESULTS, read_csv, read_json
from evaluation.first_run import verify_first_run
from evaluation.repeats import (
    SWE_EVENTS,
    TERMINAL_EVENTS,
    VARIANTS,
    analyze,
    summarize_events,
)


def benchmark_report(name, folder, plan, mechanisms):
    tasks = plan["test"]
    if len(tasks) != 40 or len(set(tasks)) != 40:
        raise ValueError(f"Expected 40 different tasks for {name}")
    rows = read_csv(folder / "runs.csv")
    if any(r["benchmark"] != name for r in rows):
        raise ValueError(f"Unexpected benchmark in {folder}")
    report = analyze(rows, tasks, plan["candidate_ids"])
    report["events"] = summarize_events(
        rows, read_csv(folder / "events.csv"), mechanisms
    )
    return report


def full_report():
    swe = read_json(RESULTS / "plan.json")
    ids = swe["candidate_ids"]
    ids["H2"] = ids["H2_alternative"]
    terminal = FULL / "terminal"
    tb = read_json(terminal / "plan.json")
    if tb["candidate_ids"]["H0"] != ids["H0"]:
        raise ValueError("Benchmarks must share the same baseline")
    return {
        "swe_bench_pro": benchmark_report("swe_bench_pro", FULL, swe, SWE_EVENTS),
        "terminal_bench_2": benchmark_report(
            "terminal_bench_2", terminal, tb, TERMINAL_EVENTS
        ),
    }


def verify():
    verify_first_run()
    report = full_report()
    if report != read_json(FULL / "summary.json"):
        raise ValueError("Published three-repeat results differ")
    for name, stats in report.items():
        print(name)
        for h in VARIANTS:
            result = stats[h]
            usage = result["usage"]
            print(
                f"{h}: {result['solved']} = {result['total_solved']}/120, "
                f"{usage['total_tokens']} tokens in {usage['runs']} matched runs"
            )
        for event, counts in stats["events"].items():
            print(f"{event}: {counts}")
        for pair in ("H1-H0", "H2-H0", "H2-H1"):
            print(f"{pair}: {stats[pair]}")


if __name__ == "__main__":
    verify()
