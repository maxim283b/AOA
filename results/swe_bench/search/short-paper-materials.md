# Paired comparisons on SWE-bench Pro V1

[![Русский](../../../docs/ru.svg)](short-paper-materials.ru.md)

This analysis covers the first SWE-bench Pro repeat. See [all three SWE-bench Pro repeats](../).

The comparison covers 40 tasks. A win means only the first version in the pair solved the task. H2 refers to the [alternative candidate](plan.json) selected after reviewing three baseline results.

| Pair | Wins | Losses | Difference (pp) | 95% CI (pp) | p |
|---|---:|---:|---:|---:|---:|
| H1 vs H0 | 3 | 4 | −2.5 | −15 to +10 | 1.0000 |
| H2 vs H0 | 6 | 3 | +7.5 | −7.5 to +22.5 | 0.5078 |
| H2 vs H1 | 6 | 2 | +10 | −2.5 to +25 | 0.2891 |

We used the exact two-sided McNemar test and calculated confidence intervals by paired bootstrap over tasks (20,000 resamples, seed 20261112). The intervals exclude variation across independent optimizer runs.

[Raw scores](paired-40.csv) · [Calculation](../../../src/swe_bench/paired.py) · [Patch analysis](improvement-audit.md)
