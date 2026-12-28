"""Recompute published results without model or network access."""

from evaluation import FULL, RESULTS, read_csv, read_json
from evaluation.first_run import verify_first_run
from evaluation.repeats import VARIANTS, analyze, summarize_events


def full_report():
    swe = read_json(RESULTS / "plan.json")
    ids = swe["candidate_ids"]
    rows = read_csv(FULL / "runs.csv")
    if any(r["benchmark"] != "swe_bench_pro" for r in rows):
        raise ValueError("Unexpected benchmark")
    scores = analyze(rows, swe["test"], {**ids, "H2": ids["H2_alternative"]})
    scores["events"] = summarize_events(rows, read_csv(FULL / "events.csv"))
    return {"swe_bench_pro": scores}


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
