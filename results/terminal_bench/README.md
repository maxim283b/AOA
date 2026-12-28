# Terminal-Bench 2

[![Русский](../../docs/ru.svg)](README.ru.md)

On Terminal-Bench, we ran one six-iteration search each for H1 and H2. Candidates that tied their parent on training could advance to validation. H1 scored 12/16 and H2 tied H0 at 11/16. The H2 tie-breaking rule favored the modified version.

The [plan](plan.json) records the versions and the 40 tasks actually tested. All three repeats used db-wal-recovery in place of the planned caffe-cifar-10. The [scores](runs.csv) cover 360 runs. Blank counters indicate incomplete data. We compared tokens for the 109 of 120 task and repeat pairs with complete data for all three versions.

| Version | Solved per repeat out of 40 | Total | Difference from H0 (pp) | 95% CI (pp) |
|---|---|---|---|---|
| H0 | 14, 23, 19 | 56/120 | — | — |
| H1 | 19, 20, 18 | 57/120 | +0.83 | −5.83 … +8.33 |
| H2 | 14, 16, 17 | 47/120 | −7.50 | −15.00 … 0.00 |

## What happened after a prompt?

The [event counts](events.csv) show how often the harness sent a prompt in each run. Sending a message does not establish that the agent followed it.

| Prompt | Runs triggered | Solved | Only modified version solved | Only H0 solved |
|---|---:|---:|---:|---:|
| H1, reread the task after compaction | 72/120 | 23/72 | 7 | 3 |
| H2, verify the result before stopping | 86/120 | 47/86 | 6 | 8 |

The last two columns compare runs that triggered a prompt with the corresponding H0 runs. In H2 the agent had to reach the point of stopping to receive the prompt. This excludes many timeouts and limits causal interpretation of the success rate after a prompt.
