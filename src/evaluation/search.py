"""Reconstruct train gates and validation choices from recorded binary scores."""

from collections import defaultdict
from dataclasses import dataclass

from . import SPEC, SWE_RESULTS, TERMINAL_RESULTS, read_csv, read_json

ARMS = ("H1", "H2")
STEPS = range(1, 7)


@dataclass
class Search:
    validation: dict[int, int]
    selected: int
    tested: int


def replay(rows, train, validation, *, terminal):
    scores = defaultdict(dict)
    for row in rows:
        key = row["arm"], int(row["step"]), row["stage"]
        task = row["task"]
        if task in scores[key] or row["score"] not in ("0", "1"):
            raise ValueError(f"Duplicate or invalid score for {key}, {task}")
        scores[key][task] = int(row["score"])

    def val(arm, step):
        stage = "seed_val" if step == 0 else "candidate_val"
        block = scores.pop((arm, step, stage), {})
        if block.keys() != validation:
            raise ValueError(f"Invalid validation set for {arm}, step {step}")
        return sum(block.values())

    outcomes = {}
    decisions = []
    for arm in ARMS:
        dev = {0: val(arm, 0)}
        seen = set()
        for step in STEPS:
            before = scores.pop((arm, step, "train_before"), {})
            after = scores.pop((arm, step, "train_after"), {})
            if (
                len(before) != 8
                or before.keys() != after.keys()
                or not before.keys() <= train
            ):
                raise ValueError(f"Invalid train pair for {arm}, step {step}")
            seen.update(before)
            parent, child = sum(before.values()), sum(after.values())
            # All 24 recorded attempts changed the harness.
            accepted = child >= parent if terminal else child > parent
            if accepted:
                dev[step] = val(arm, step)
            decisions.append(
                (arm, step, parent, child, int(accepted), dev.get(step, ""))
            )

        if seen != train:
            raise ValueError(f"Incomplete training set for {arm}")
        # Terminal preferred the later candidate on a tie. SWE kept the first.
        selected = max(dev, key=lambda i: (dev[i], i if terminal else -i))
        tested = selected
        if not terminal and arm == "H2":
            if selected != 0 or dev.get(2) != dev[0]:
                raise ValueError("Expected the documented SWE-H2 tie with H0")
            tested = 2
        outcomes[arm] = Search(dev, selected, tested)
    if scores:
        raise ValueError(f"Unexpected evaluation blocks: {list(scores)}")

    return outcomes, decisions


def verify_search(folder):
    terminal = folder == TERMINAL_RESULTS
    if terminal:
        train = {f"train_{i:02}" for i in range(1, 25)}
        validation = {f"val_{i:02}" for i in range(1, 17)}
    else:
        manifest = read_json(SPEC / "manifest.json")
        train, validation = set(manifest["train"]), set(manifest["development"])

    outcomes, decisions = replay(
        read_csv(folder / "search_scores.csv"), train, validation, terminal=terminal
    )
    fields = (
        "arm",
        "step",
        "parent_train",
        "candidate_train",
        "to_val",
        "candidate_val",
        "tested",
    )
    actual = []
    for arm, step, *scores in decisions:
        tested = int(step == outcomes[arm].tested)
        values = (arm, step, *scores, tested)
        actual.append(dict(zip(fields, map(str, values), strict=True)))
    if actual != read_csv(folder / "iterations.csv"):
        raise ValueError(f"Search decisions differ from {folder}/iterations.csv")
    return outcomes


def report_search():
    for folder in (SWE_RESULTS, TERMINAL_RESULTS):
        for arm, search in verify_search(folder).items():
            choice = f"step {search.selected}" if search.selected else "H0"
            dev = search.validation
            print(
                f"{folder.name} {arm}: {len(dev) - 1}/6 advanced, selected {choice}, "
                f"tested step {search.tested} ({dev[search.tested]}/16, H0 {dev[0]}/16)"
            )
