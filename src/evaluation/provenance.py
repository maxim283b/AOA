"""Link each SWE patch and its reflection input to the generating events."""

import re
from collections import defaultdict
from hashlib import sha256

from . import RESULTS, SWE_SEARCH, read_csv

DATA = RESULTS / "reflection/autosaddler"


def match_patch(patch, generations):
    files = {}
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            path = line.split(" b/", 1)[1]
        elif line.startswith("index "):
            files[path] = line.split()[1].split("..")[1]
    matches = [
        event
        for event, blobs in generations.items()
        if files
        and files.keys() == blobs.keys()
        and all(blobs[path].startswith(prefix) for path, prefix in files.items())
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one generation matching the patch, found {matches}")
    return matches[0]


def bindings():
    versions = defaultdict(lambda: defaultdict(dict))
    for row in read_csv(DATA / "postimages.csv"):
        files = versions[row["id"]][row["event"]]
        if row["path"] in files or not re.fullmatch("[0-9a-f]{40}", row["blob"]):
            raise ValueError("Invalid or duplicate file in generation")
        files[row["path"]] = row["blob"]
    diagnoses = defaultdict(list)
    for row in read_csv(DATA / "diagnoses.csv"):
        diagnoses[row["id"], row["digest"]].append(row["event"])

    links = {}
    for row in read_csv(DATA / "requests.csv"):
        key, candidate = row["id"], row["candidate"]
        if (
            key in links
            or candidate != row["evaluated"]
            or candidate != row["requested"]
        ):
            raise ValueError(f"Inconsistent candidate ID at {key}")
        arm = "H" + key[1]
        patch = (
            SWE_SEARCH / arm / "candidate-patches" / f"{candidate[:12]}.patch"
        ).read_bytes()
        if sha256(patch).hexdigest() != row["patch_sha"]:
            raise ValueError(f"Patch digest mismatch at {key}")
        code = match_patch(patch.decode(), versions[key])
        origins = diagnoses[key, row["input_digest"]]
        if len(origins) != 1:
            raise ValueError(f"Missing or ambiguous diagnosis for {key}")
        links[key] = (code, origins[0])
    if links.keys() != {f"S{arm}{i}" for arm in (1, 2) for i in range(6)}:
        raise ValueError("Expected all twelve SWE iterations")
    return links


def verify_provenance():
    links = bindings()
    conflicts = [key for key, (code, diagnosis) in links.items() if code != diagnosis]
    if set(conflicts) != {"S10", "S13", "S14", "S23"}:
        raise ValueError("SWE generation mismatches differ from the audit")
    print(
        f"SWE patch and diagnosis from different generations: {len(conflicts)}/{len(links)} ({', '.join(conflicts)})"
    )
