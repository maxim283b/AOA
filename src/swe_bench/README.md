# SWE-bench Pro

[![Русский](../../docs/ru.svg)](README.ru.md)

[run.py](run.py) starts a search with the [H1](H1.yaml) or [H2](H2.yaml) configuration. [opencode.py](opencode.py) runs the agent and [adapter.py](adapter.py) checks its solution. See the [setup instructions](../README.md#rerunning-the-swe-search) for a new run.

The [split](manifest.json) contains 24 search tasks, 16 validation tasks and 40 test tasks. Only candidates that solved more tasks than their parent advanced to validation. Validation ties favored the earlier version.

In the [score table](../../results/swe_bench/search_scores.csv), step 0 is H0 and steps 1–6 correspond to iterations 0–5 in the original logs. Each step compares the parent (`train_before`) with the candidate (`train_after`). Validation covers H0 (`seed_val`) and eligible candidates (`candidate_val`).

In the [selection table](../../results/swe_bench/iterations.csv), `to_val` marks eligibility for validation and `tested` identifies the harness actually tested. H1 came from step 4. For H2 the algorithm retained H0. We evaluated the step 2 candidate [separately](final_alternative.py).

Run `python3 verify_results.py` from the repository root to check the [results](../../results/swe_bench/) against the saved scores.
