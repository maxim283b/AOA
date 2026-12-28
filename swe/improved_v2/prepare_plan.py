"""Reconstruct the SWE split from the published task pool and exclusion list."""

import hashlib
import json
from pathlib import Path

SPEC = Path(__file__).resolve().parent
POOL = SPEC.parent / "fullsource/selected-manifest.json"
SEED = 20261112


def ordered(tasks, label):
    def key(task):
        return hashlib.sha256(f"{SEED}:{label}:{task}".encode()).digest()

    return sorted(tasks, key=key)


def reconstruct(pool, excluded):
    original_test = set(pool["test"])
    if len(set(excluded)) != 3 or not set(excluded) <= original_test:
        raise ValueError("Expected three previously exposed SWE test tasks")
    test = ordered(original_test.difference(excluded), "test")[:40]
    remaining = set(pool["train"] + pool["development"] + pool["test"]).difference(test)
    train = ordered(remaining, "train")[:24]
    dev = ordered(remaining.difference(train), "development")
    if (len(train), len(dev), len(test)) != (24, 16, 40):
        raise ValueError("Invalid SWE split sizes")
    return {
        "train": train,
        "development": dev,
        "test": test,
        "test_fallback_first_16": ordered(test, "swe_bench_pro:test")[:16],
    }


def verify_plan(manifest):
    data = POOL.read_bytes()
    pool = json.loads(data)
    if hashlib.sha256(data).hexdigest() != manifest["source_manifest_sha256"]:
        raise ValueError("SWE task pool changed")
    if manifest["selection_seed"] != SEED or manifest["source_jsonl_sha256"] != pool["raw_sha256"]:
        raise ValueError("SWE seed or corpus changed")
    for name, ids in reconstruct(pool, manifest["previously_exposed_test_ids"]).items():
        if ids != manifest[name]:
            raise ValueError(f"SWE split differs at {name}")


if __name__ == "__main__":
    verify_plan(json.loads((SPEC / "manifest.json").read_bytes()))
    print("SWE split verified (24 train, 16 validation, 40 test)")
