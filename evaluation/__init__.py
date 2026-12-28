"""Read the public experiment data without an agent runtime."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SWE_RESULTS = RESULTS / "swe_bench"
SWE_SEARCH = SWE_RESULTS / "search"
TERMINAL_RESULTS = RESULTS / "terminal_bench"
SPEC = ROOT / "swe/improved_v2"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))
