"""Recompute published results without model or network access."""

from src.evaluation import (
    RESULTS,
    SWE_RESULTS,
    SWE_SEARCH,
    TERMINAL_RESULTS,
    read_csv,
    read_json,
)
from src.evaluation.comparisons import comparisons
from src.evaluation.costs import verify_costs
from src.evaluation.first_run import verify_first_run
from src.evaluation.provenance import verify_provenance
from src.evaluation.reflection import verify_reflection
from src.evaluation.repeats import (
    SWE_EVENTS,
    TERMINAL_EVENTS,
    analyze,
    summarize_events,
)
from src.evaluation.review import verify_review
from src.evaluation.search import report_search
from src.evaluation.transfer import TRANSFER, transfer_report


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
    swe = read_json(SWE_SEARCH / "plan.json")
    ids = swe["candidate_ids"]
    ids["H2"] = ids["H2_alternative"]
    tb = read_json(TERMINAL_RESULTS / "plan.json")
    if tb["candidate_ids"]["H0"] != ids["H0"]:
        raise ValueError("Benchmarks must share the same baseline")
    return {
        "swe_bench_pro": benchmark_report(
            "swe_bench_pro", SWE_RESULTS, swe, SWE_EVENTS
        ),
        "terminal_bench_2": benchmark_report(
            "terminal_bench_2", TERMINAL_RESULTS, tb, TERMINAL_EVENTS
        ),
    }


def verify():
    verify_first_run()
    report_search()
    verify_costs()
    report = full_report()
    if report != read_json(RESULTS / "summary.json"):
        raise ValueError("Published three-repeat results differ")
    transfer = transfer_report()
    if transfer != read_json(TRANSFER / "summary.json"):
        raise ValueError("Published transfer results differ")
    tests = list(comparisons())
    if tests != read_json(TRANSFER / "comparisons.json"):
        raise ValueError("Paired tests differ from the published results")
    print(
        f"{len(tests)} paired comparisons, minimum Holm p = {min(t['holm'] for t in tests):.4f}"
    )
    for name, stats in {**report, **transfer}.items():
        print(name)
        for label, values in stats.items():
            if "solved" in values:
                print(f"  {label}: {values['solved']} = {values['total_solved']}/120")

    verify_reflection()
    verify_provenance()
    verify_review()


if __name__ == "__main__":
    verify()
