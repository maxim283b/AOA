# Transfer tests

[![Русский](../../docs/ru.svg)](README.ru.md)

We tested each of the four OpenCode versions on the other benchmark without further training or optimization. Each CSV row contains two binary scores for the same task and repeat. We collected 480 new scores and used H0 from the [original tests](../summary.json).

| Transfer | Version | Solved per repeat out of 40 | Total | Difference from archived H0 |
|---|---|---|---|---|
| [Terminal → SWE](terminal_to_swe.csv) | TB-H1 | 23, 20, 21 | 64/120 | +10.00 pp |
| Terminal → SWE | TB-H2 | 19, 17, 22 | 58/120 | +5.00 pp |
| [SWE → Terminal](swe_to_terminal.csv) | SWE-H1 | 15, 14, 18 | 47/120 | −7.50 pp |
| SWE → Terminal | SWE-H2 | 17, 22, 14 | 53/120 | −2.50 pp |

## How we checked the data

- For Terminal → SWE, we checked the [Terminal version IDs](../terminal_bench/plan.json) and all 240 scores against the plan. We matched results to H0 by task ID and repeat number. TB-H1 won 15 pairs and lost 3. The 95% interval for the difference in success rates was +4.17 to +16.67 percentage points.
- For SWE → Terminal, we checked all 240 scores against VM records. We recovered the original ID of each of the 40 tasks using completion time, harness and repeat number. We also checked the version, attempt and score. Against H0, SWE-H1 had eight wins and 17 losses, and SWE-H2 had ten wins and 13 losses.
- The H0 runs took place earlier. During transfer to Terminal, the run conditions changed after 34 tasks. Matching repeat numbers do not imply a shared seed. The intervals describe variation across tasks for fixed versions.

## Statistical analysis

For each task we sum the three outcomes per harness. The [exact paired test](../../src/evaluation/comparisons.py) enumerates the possible signs of the differences between these sums. We apply the Holm correction separately to the six comparisons on the original benchmarks and the 14 comparisons involving transferred versions.

In the [test results](comparisons.json), the first word identifies the test benchmark. Unprefixed H1 and H2 were optimized on that benchmark. On Terminal, H2 − H1 was −8.33 percentage points. The pointwise bootstrap interval excludes zero, but the paired test gave p = 0.063 and adjusted p = 0.379. None of the 20 comparisons reached the 0.05 threshold after correction.

Run `python3 verify_results.py` from the repository root. The published CSV files are sufficient to recompute the results. If you have both original exports, you can also check task ID recovery.

```sh
python3 -m src.evaluation.map_terminal swe-to-terminal40-scores.csv vm_metadata.json > joined.csv
diff results/transfer/swe_to_terminal.csv joined.csv
```
