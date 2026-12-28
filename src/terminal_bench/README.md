# Terminal-Bench 2

[![Русский](../../docs/ru.svg)](README.ru.md)

The [H1 and H2 settings](protocol.json) come from the two search configurations. Each search used 24 tasks for optimization, 16 for validation and 40 for testing.

The [adapter](adapter.py) connects OpenCode to Harbor. The [preflight check](preflight.py) uses a smaller split of 4, 3 and 5 tasks. The repository excludes the cloud environment used for the main runs.

The [search scores](../../results/terminal_bench/search_scores.csv) use stable task numbers within each split. Step 0 is H0 and steps 1–6 are candidates. Candidates advanced to validation if they solved at least as many tasks as their parent. Validation ties favored the later version.

The [verification script](../evaluation/search.py) checks validation eligibility (`to_val`) and test selection (`tested`) against the [selection table](../../results/terminal_bench/iterations.csv). The search selected step 4 for H1 and step 5 for H2.

Run `python3 verify_results.py` from the repository root to check the [results](../../results/terminal_bench/) against the saved scores.
