# SWE-bench Pro

[![Русский](../../docs/ru.svg)](README.ru.md)

[Terminal-Bench 2](../terminal_bench/) · [Transfer tests](../transfer/)

We ran one six-iteration search each for H1 and H2 on SWE-bench Pro. Each iteration compared the candidate and its parent on the same eight tasks. A candidate had to solve more tasks to advance to validation on 16 other tasks.

| Search | Accepted | Better than parent on validation | Tied | Worse |
|---|---:|---:|---:|---:|
| SWE-bench Pro, H1 | 3 | 2 | 0 | 1 |
| SWE-bench Pro, H2 | 2 | 0 | 1 | 1 |
| Total | 5 | 2 | 1 | 2 |

## How the patches worked

**H1 restored the original task description after context compaction.** The qutebrowser log contains two diagnostic responses. [Candidate 3](search/H1/candidate-patches/0e3d5ac260d0.patch) changed only how the text was restored. Its score rose from 20/21 to 21/21. GLM-5.3 received a description of test protection during reflection and credited it for the improvement. Only candidate 4 introduced that protection. The verifier recorded the correct validation scores, 5/16 for candidate 3 and 3/16 for candidate 4.

H1 restored the description in 101 of 120 test runs. On an Ansible task involving a collection build, H1 passed 61/61 checks three times, while H0 scored 56/61 twice. We did not isolate the contribution of restoring the description.

**H2 revisited a rejected idea.** On Vuls, the agent made 45 tool calls, stopped without editing any files and scored 0/7. Candidate 0 kept a reminder in process memory, so it disappeared when OpenCode reloaded history from the database. The score stayed at 5/8 and the [journal](search/H2/improved-journal.json) retained the attempt.

[Candidate 1](search/H2/candidate-patches/fa214efe0698.patch) saved the reminder to the database. On a different batch of eight tasks, the score rose from 2/8 to 3/8. Candidate 1 tied H0 on validation (4/16). Automatic selection kept H0. We selected candidate 1 for separate evaluation after seeing three baseline results. The final table excludes those three scores.

- On Flipt, the agent started editing code after the reminder and passed 2/2 checks. H0 also passed 2/2. Across three repeats the reminder appeared in 11 runs. It preceded the first edit in three of them. Of those three, only Flipt was solved. In the other eight runs, the agent had already made edits.
- Element Web accounted for the training gain (18/26 → 26/26). GLM initially marked the cause as uncertain and later credited the reminder. The task log shows no extra turn. In five of six H2 reviews on SWE, the model relied solely on scores.
- [Candidate 2](search/H2/candidate-patches/746b78ffd015.patch) blocked writes to existing tests. In eight paired runs, it prevented an edit that its parent made. Seven scores stayed the same. On Vuls, the score rose from 1/2 to 2/2. Candidate 2 scored 3/16 on validation and did not advance to testing.

## Successful runs after a mechanism triggered

The [event table](events.csv) counts events for each of the 40 tasks in each repeat. H1 restored the task description. H2 issued warnings and reminders. We used traces and OpenCode logs from final runs. For the third H2 repeat, we checked all 40 logs for the `zero-progress steer` event.

| Mechanism | Runs triggered | Solved when triggered | Solved when H0 failed | Failed when H0 solved |
|---|---:|---:|---:|---:|
| H1 restored task description | 101/120 | 42/101 (41.6%) | 11 | 7 |
| Either H2 mechanism | 70/120 | 29/70 (41.4%) | 8 | 5 |
| H2 test edit warning | 65/120 | 27/65 (41.5%) | 8 | 3 |
| H2 reminder to continue | 11/120 | 4/11 (36.4%) | 0 | 2 |

Each comparison uses H0 on the same task and repeat. Six H2 runs contained both events and count once in the combined row. A trigger and a successful outcome in the same run do not establish causation.

- **H1.** H0 also succeeded in 31 of the 42 successful runs. H1 alone succeeded in 11 runs across nine tasks. In eight of those 11 runs, the agent edited files outside the tests after restoring the description. In the third repeat of Ansible `d2f8099`, it made eight such edits and ran tests six times after restoration. H1 scored 61/61 and H0 scored 56/61.
- **H2.** In the first repeat of Element Web `9bf7796`, the agent passed 88/88 checks, compared with 85/88 for H0. The warning appeared after the last production code edits. On Flipt `e42da21`, the agent made its first edit 24.7 seconds after the reminder and passed 2/2 checks. The baseline also passed both checks.

## Recurring Qwen3.7 Plus errors in H2

| Observation | Evidence |
|---|---|
| Editing tests after a warning | Warnings appeared in 65 of 120 SWE sessions. In 27 of those, the agent edited the same file again. |
| Missing interface requirements | Two Element Web tasks lacked a named export for a component or hook. Task `923ad43` passed 42/44 checks and `72a8f8f` passed 215/217. |
| Empty values | On Ansible `d2f8099`, the same five empty manifest checks failed twice. On `ea04e00`, the check for two empty strings failed twice. |

## Robustness

We paired versions by task and repeat. For the paired bootstrap, we sampled 40 tasks with replacement 25,000 times, keeping all three repeats of each task together. The random seed was 20261207.

| Benchmark | Pair | Wins | Losses | Difference (pp) | 95% CI (pp) |
|---|---|---:|---:|---:|---:|
| SWE-bench Pro | H1 − H0 | 12 | 7 | +4.17 | −1.67 … +10.00 |
| SWE-bench Pro | H2 − H0 | 13 | 10 | +2.50 | −4.17 … +9.17 |
| SWE-bench Pro | H2 − H1 | 10 | 12 | −1.67 | −8.33 … +5.00 |

The difference in successful runs between H2 and H1 was +3 on Element Web, −4 on Ansible and −1 on Flipt.

The intervals describe the selected versions without adjustment for multiple comparisons. We repeated only the tests. The patches differed, so we did not isolate the effect of the journal.

## Data

- [Final runs](runs.csv) and [summary](../summary.json). The official verifier assigns scores. Blank counters indicate missing data. Token comparisons use only task and repeat pairs with complete data for all three versions.
- [SWE plan](search/plan.json) and [search configurations](../../src/swe_bench/). The full table includes the first repeat once.
- The [verification script](../../verify_results.py) recomputes scores, paired comparisons and token totals. Behavioral observations come from search and test logs. Full traces and account details are private.
