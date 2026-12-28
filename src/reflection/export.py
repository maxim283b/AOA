"""Read finished cycles from the two primary queues, excluding follow-up studies."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = (
    "series",
    "benchmark",
    "task",
    "method",
    "attempts",
    "final",
    "reflections",
    "done_sha256",
)


def read(path):
    return json.loads(path.read_bytes())


def score(folder, task):
    result = read(folder / "result.json")
    if not (
        result["valid_evaluation"]
        and result["agent_cleanup_verified"]
        and result["task_id"] == task
        and result["score"] in (0, 1)
    ):
        raise ValueError(f"Invalid execution in {folder}")
    return int(result["score"])


def cycle(folder, task, series):
    method = folder.name
    done = read(folder / "done.json")
    if series == 1:
        phases = ["first"]
        recorded = [done["score"]]
        if "revised" in done:
            phases.append("revised")
            recorded.append(done["revised"])
        reflections = int(done["reflection"])
        selection = folder / "selection.json"
        final = read(selection)["score"] if selection.exists() else recorded[-1]
    elif method == "ace":
        phases = [e["stage"] for e in done["events"] if e["role"] == "generator"]
        recorded = done["scores"]
        reflections = sum(e["role"] == "reflector" for e in done["events"])
        final = recorded[-1]
    elif method == "reflexion":
        recorded = done["scores"]
        phases = ["first", "revised"][: len(recorded)]
        reflections = done["plans"]
        final = recorded[-1]
    else:
        phases = ["first"] + sorted(
            p.parent.name for p in folder.glob("candidate*/result.json")
        )
        recorded = [done["first"]]
        reflections = done["proposals"]
        final = done["score"]

    scores = [score(folder / name, task) for name in phases]
    if scores[: len(recorded)] != recorded or final not in scores:
        raise ValueError(f"Scores disagree with {folder}/done.json")
    digest = hashlib.sha256((folder / "done.json").read_bytes()).hexdigest()
    return " ".join(map(str, scores)), int(final), reflections, digest


def export(root, stream):
    tasks = read(HERE / "launch/tasks.json")
    if tasks != read(root / "tasks.json"):
        raise ValueError("Archive uses a different task order")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    for series, base in enumerate((root, root / "repeat2"), 1):
        for bench, ids in tasks.items():
            for method in ("ace", "gepa", "reflexion"):
                for index, task in enumerate(ids):
                    folder = base / "runs" / bench / str(index) / method
                    if (folder / "done.json").exists():
                        writer.writerow(
                            (
                                series,
                                bench,
                                f"{bench}{index}",
                                method,
                                *cycle(folder, task, series),
                            )
                        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    export(parser.parse_args().archive, sys.stdout)
