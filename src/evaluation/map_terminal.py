"""Join the numbered export to the original VM records, without using scores as keys."""

import csv
import sys
from collections import defaultdict
from pathlib import Path

from . import SWE_SEARCH, read_csv, read_json


def attach_ids(export, records, candidates):
    index = {(str(r["repeat"]), r["arm"], r["completed_at_utc"]): r for r in records}
    if len(index) != len(records):
        raise ValueError("Duplicate VM event")

    tasks, scores = {}, defaultdict(dict)
    for row in export:
        repeat, arm = row["repeat"], row["harness"]
        event = index.pop((repeat, arm, row["completed_at_utc"]), None)
        if not event or event["candidate_id"] != candidates[arm]:
            raise ValueError("Missing event or wrong candidate")
        if (
            int(row["attempt"]) != event["attempt"]
            or float(row["score"]) != event["score"]
        ):
            raise ValueError("Attempt or score differs from the VM record")
        number, task = row["task_number"], event["task_id"]
        if tasks.setdefault(number, task) != task or arm in scores[repeat, number]:
            raise ValueError("Inconsistent task ID or duplicate score")
        scores[repeat, number][arm] = row["score"]

    if index or len(set(tasks.values())) != len(tasks):
        raise ValueError("Unused VM event or ambiguous task numbering")
    for (repeat, number), pair in scores.items():
        if pair.keys() != candidates.keys():
            raise ValueError("Incomplete pair")
        yield repeat, number, tasks[number], pair["SWE_H1"], pair["SWE_H2"]


if __name__ == "__main__":
    export_path, vm_path = map(Path, sys.argv[1:])
    ids = read_json(SWE_SEARCH / "plan.json")["candidate_ids"]
    rows = attach_ids(
        read_csv(export_path),
        read_json(vm_path)["scores"],
        {"SWE_H1": ids["H1"], "SWE_H2": ids["H2_alternative"]},
    )
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["repeat", "task_number", "task_id", "SWE_H1", "SWE_H2"])
    writer.writerows(rows)
