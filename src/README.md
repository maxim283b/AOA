# Experiment code

[![Русский](../docs/ru.svg)](README.ru.md)

- [ACE, GEPA and Reflexion](reflection/) includes scripts for both series and checks for the upstream implementations.
- [AutoSaddler V2](optimizer/) describes the original algorithm and the changes in H2.
- [SWE-bench Pro](swe_bench/) runs the search, launches OpenCode and checks patches.
- [Terminal-Bench 2](terminal_bench/) integrates with Harbor and checks results.
- The [shared adapter](experiments/autosaddler_reproduction/) connects AutoSaddler to OpenCode.
- The [analysis scripts](evaluation/) recompute results for both benchmarks and the transfer tests.

## Verify the three SWE-bench Pro repeats

Run `python3 verify_results.py` from the repository root. [repeats.py](evaluation/repeats.py) processes [360 final runs](../results/swe_bench/runs.csv) and groups repeats by task when calculating intervals. The [summary and selection rules](../results/swe_bench/) cover all three repeats.

To rebuild the table, put `swe-bench-test-1.tar.gz`, `swe-bench-test-2.tar.gz` and `vm-results.tar.gz` in a local directory and run the following commands.

```sh
python3 src/swe_bench/export_repeats.py /path/to/test-archives-20261207 > runs.local.csv
diff results/swe_bench/runs.csv runs.local.csv
```

## SWE-bench Pro search

- [run.py](swe_bench/run.py) controls search and evaluation. [manifest.json](swe_bench/manifest.json) lists the tasks. [H1.yaml](swe_bench/H1.yaml) and [H2.yaml](swe_bench/H2.yaml) differ in the `improved_autosaddler_v2` flag.
- The [AutoSaddler patch](optimizer/autosaddler-v2.patch) connects the [attempt journal](optimizer/adaptive_memory.py). [prompts.py](optimizer/prompts.py) passes entries to the optimizer and specifies the review format.
- [analyze.py](swe_bench/analyze.py) checks the original plan. [final_alternative.py](swe_bench/final_alternative.py) separately evaluates the candidate that tied H0.
- [paired.py](swe_bench/paired.py) compares versions on the same tasks. Both analyses and the [results verifier](../verify_results.py) use this module.

## Offline tests

Run these commands from the repository root on Linux or macOS with Git and Python 3.12. Apply the patch once to the specified AutoSaddler revision.

```sh
git clone --filter=blob:none https://github.com/microsoft/AutoSaddler.git third_party/AutoSaddler
git -C third_party/AutoSaddler checkout --detach e841543ce6cf6bdf690e65134b12a829ec9f66d1
git -C third_party/AutoSaddler apply ../../src/optimizer/autosaddler-v2.patch

python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r src/requirements-test.txt
cd src
PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src" python -m pytest -q experiments/autosaddler_reproduction/tests
```

The tests use small local fixtures and mock external services. They check candidate selection, journal entries in prompts, token counts and score recovery.

## Additional metrics for the first SWE run

[counts.csv](../results/swe_bench/search/counts.csv) lists the score, tokens and model calls for each task and harness. The `test_warnings` and `edit_errors` columns count warnings about editing tests and errors from the edit tool.

[export_counts.py](swe_bench/export_counts.py) rebuilds this table from a local archive. It reads `step_finish` events from final runs only, includes cache reads and writes in input tokens and checks totals against `result.json`.

```sh
python3 src/swe_bench/export_counts.py /path/to/improved_v2_campaign > counts.local.csv
diff results/swe_bench/search/counts.csv counts.local.csv
```

## Rerunning the SWE search

A full run requires access to both models, Docker with Linux AMD64 support, OpenCode 1.19.5 source code, the SDK and images for building and testing. The repository excludes binaries, raw logs and [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) data. [fullsource](fullsource/) contains image IDs and a sample machine configuration.

The original run used fixed [file checksums](swe_bench/freeze.json) and a specific H0 Git revision. [Commit 7c02a38](https://github.com/maxim283b/AOA/tree/7c02a38efecac29246a9c2809868945f4ea1e8f2/swe) contains the adapter used in the experiment. The current version fixes instruction selection in test mode and retains the original checksums.

[requirements.txt](operator_assets/jsonschema-linux-x64-py311/requirements.txt) pins dependencies for the Linux AMD64 optimizer image. The build requires a local `autoharness-pinned-base:20261112` image. Rebuilding changes the image ID. Record the new ID in [optimizer_child_overlay.py](swe_bench/optimizer_child_overlay.py) before creating a new plan.

```sh
docker build --platform linux/amd64 -t nir-optimizer src/operator_assets/jsonschema-linux-x64-py311
docker image inspect --format '{{.Id}}' nir-optimizer
```

Run `python3 src/swe_bench/prepare_plan.py` to reconstruct the split from the published set of 80 tasks and three exclusions. This check leaves files unchanged.

Use a separate checkout for a new search. Put the H0 sources in `tbv7/experiments/autosaddler_reproduction/harness_seed`, the SDK in `src/third_party/opencode-plugin-sdk-1.19.5-linux` and the dataset in `third_party/experiment_data/swe_bench_pro_v1.jsonl`. Fill in the local `src/fullsource/host-lock.json`. Both YAML files use paths relative to `src/swe_bench`. Set `AUTOSADDLER_OPENCODE_ORGS` to select a workspace through the monitor.

Save a copy of the original `freeze.json` before creating your plan. Once the environment is ready, run these commands from `src`. The last command makes paid model calls.

```sh
export PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src"
python -m swe_bench.run freeze
python -m swe_bench.run verify
python -m swe_bench.run run
```

The search uses the original selection rule. Reruns may produce different patches and scores. We evaluated the alternative H2 in the published table separately.
