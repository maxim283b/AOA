"""Rebuild task outcomes and the retrospective response audit separately."""

from collections import Counter, defaultdict
from hashlib import sha256

from . import RESULTS, ROOT, read_csv, read_json

DATA = RESULTS / "reflection"
LAUNCH = ROOT / "src/reflection/launch"
METHODS = {"ace": "ACE", "gepa": "GEPA", "reflexion": "Reflexion"}
LABELS = {"R_FACT", "C_GROUNDING", "L_AMBIGUOUS"}


def task_summary(rows):
    tasks = read_json(LAUNCH / "tasks.json")
    expected = {
        (series, bench, method, f"{bench}{index}")
        for series in ("1", "2")
        for bench, ids in tasks.items()
        for method in METHODS
        for index in range(len(ids))
    }
    # The first ACE queue stopped on SWE 12 and did not finish TB 16–21.
    expected.remove(("1", "swe", "ace", "swe12"))
    expected.difference_update(("1", "tb", "ace", f"tb{i}") for i in range(16, 22))
    totals = defaultdict(Counter)
    answers = {}
    for row in rows:
        series, bench, method, task = (
            row[k] for k in ("series", "benchmark", "method", "task")
        )
        key = series, bench, method, task
        if key not in expected:
            raise ValueError(f"Duplicate or unexpected cycle: {key}")
        expected.remove(key)
        scores = row["attempts"].split()
        final = row["final"]
        if not scores or set(scores) - {"0", "1"} or final not in scores:
            raise ValueError(f"Invalid score: {key}")
        if final != (max(scores) if method == "gepa" else scores[-1]):
            raise ValueError(f"Invalid selected score: {key}")
        count = int(row["reflections"])
        if series == "1" and count:
            answers[task + method[0]] = METHODS[method]
        stats = totals[f"{series}/{bench}/{method}"]
        first = int(scores[0])
        stats.update(
            tasks=1,
            executions=len(scores),
            reflections=count,
            first=first,
            final=int(final),
            gained=int(first == 0 and final == "1"),
            lost=int(first == 1 and final == "0"),
        )
        if method == "ace" and series == "2" and not first and final == "1":
            stats["solved_before_curator"] += int("1" in scores[1:-1])
    if expected:
        raise ValueError(f"Missing cycles: {sorted(expected)}")
    return dict(totals), answers


def audit(answers, inventory, labels):
    expected = dict(answers)
    for bench in "ST":
        for arm in ("1", "2"):
            for iteration in range(6):
                expected[bench + arm + str(iteration)] = f"AutoSaddler_H{arm}"
    hashes = {r["key"]: r["answer_sha256"] for r in inventory}
    if (
        len(hashes) != len(inventory)
        or {r["key"]: r["system"] for r in inventory} != expected
    ):
        raise ValueError(
            "Response inventory differs from completed cycles and searches"
        )
    flags = defaultdict(set)
    for row in labels:
        key, label = row["key"], row["group"]
        if label not in LABELS or hashes.get(key) != row["answer_sha256"]:
            raise ValueError(f"Invalid flag or response digest: {key}")
        flags[key].add(label)
    groups = defaultdict(Counter)
    for key, system in expected.items():
        tags = flags[key]
        groups[system].update(
            answers=1,
            direct=int("R_FACT" in tags),
            grounding=int("C_GROUNDING" in tags),
            either=int(bool(tags & {"R_FACT", "C_GROUNDING"})),
            ambiguous=int("L_AMBIGUOUS" in tags),
        )
    return dict(groups)


def matched_failures(rows, labels):
    """Compare first-series replies on tasks all three methods initially failed."""
    failures = defaultdict(dict)
    for row in rows:
        if (
            row["series"] == "1"
            and row["attempts"].split()[0] == "0"
            and int(row["reflections"])
        ):
            task, method = row["task"], row["method"]
            failures[task][method] = task + method[0]

    flags = defaultdict(set)
    for row in labels:
        if row["group"] in {"R_FACT", "C_GROUNDING"}:
            flags[row["key"]].add(row["group"])
    return {
        task: {method: sorted(flags[key]) for method, key in replies.items()}
        for task, replies in failures.items()
        if replies.keys() == METHODS.keys()
    }


def report():
    for line in (LAUNCH / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        if sha256((LAUNCH / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Archived launch file changed: {name}")
    rows = read_csv(DATA / "cycles.csv")
    labels = read_csv(DATA / "screen_labels.csv")
    tasks, answers = task_summary(rows)
    groups = audit(answers, read_csv(DATA / "screen_inventory.csv"), labels)
    return {
        "cycles": tasks,
        "first_series_audit": groups,
        "matched_failures": matched_failures(rows, labels),
    }


def verify_reflection():
    result = report()
    if result != read_json(DATA / "summary.json"):
        raise ValueError("Reflection totals differ from the published summary")
    print("Reflection cycles on train (first -> final)")
    for key, row in sorted(result["cycles"].items()):
        print(f"  {key}: {row['first']} -> {row['final']} / {row['tasks']}")
    print("Retrospective audit (direct contradictions, grounding concerns / replies)")
    for key, row in sorted(result["first_series_audit"].items()):
        print(f"  {key}: {row['direct']}, {row['grounding']} / {row['answers']}")
    matched = result["matched_failures"]
    shared = [task for task, replies in matched.items() if all(replies.values())]
    print(
        f"Flags in all three replies after initial failure: {len(shared)}/{len(matched)} tasks ({', '.join(shared)})"
    )
