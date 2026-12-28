# Which changes transferred to unseen tasks?

[![Русский](../../../docs/ru.svg)](improvement-audit.ru.md)

This analysis covers the first SWE-bench Pro repeat. See [all three SWE-bench Pro repeats](../).

Both AutoSaddler variants could edit OpenCode. H1 retained written lessons from earlier iterations. H2 also received up to four records with hypotheses, affected files and per-task results. It checked which code ran during a failure and recorded whether the evidence supported a causal explanation.

## Search

Each iteration compared a patch with its parent on the same eight tasks. Only patches that increased the number of solved tasks advanced to validation on 16 tasks. The table shows scores before and after each change. Iterations follow the [H2 journal](H2/improved-journal.json).

| Iteration | H1 | H2 |
|---:|---|---|
| 0 | Test verification instructions, 4 → 3 | Reminder to continue and test edit warning, 5 → 5 |
| 1 | Self-check in the agent loop, 4 → 2 | **Save reminder to the database, 2 → 3** |
| 2 | Search with ripgrep, 6 → 6 | **Block edits to existing tests, 6 → 7** |
| 3 | **Preserve task description during context compaction, 3 → 4** | Include failing test names in the prompt, 3 → 3 |
| 4 | **Edit and verify tests, 2 → 3** | Remind the agent to verify edits, 3 → 2 |
| 5 | **Run shell commands, 5 → 7** | Revise instructions, 6 → 3 |

The best H1 solved 5 of 16 validation tasks. H2 version [fa214efe](H2/candidate-patches/fa214efe0698.patch) and the original OpenCode both solved 4 of 16. Version [746b78ff](H2/candidate-patches/746b78ffd015.patch), which blocked test edits, solved 3 of 16.

The algorithm retained the original version on a tie. Three baseline test results were known when we selected the alternative candidate. The [table](paired-40.csv) includes only the 40 separate H2 runs with patch fa214efe. This patch warns about test edits but allows them.

## Agent behavior

- **Continuing work.** The agent sometimes stopped after reading code without making edits. The first reminder stayed in process memory while OpenCode reloaded history from the database. In the next iteration, GLM-5.3 saved the message to the database. The reminder appeared on two test tasks. H0 and H2 both solved one and both failed the other.
- **Editing tests.** After editing test files, Qwen3.7 Plus received a warning that evaluation uses the original tests. The [logs](counts.csv) show warnings on 27 of 40 tasks and repeated warnings on 17. Repetition alone does not imply an incorrect solution.
- **Assessing causes.** GLM-5.3 marked all six reviews as `uncertain`. Five relied on scores alone. In one, the optimizer also traced the code path.

## Results by project

| Project | Tasks | H0 | H1 | Alternative H2 |
|---|---:|---:|---:|---:|
| Ansible | 17 | 8 | 10 | 10 |
| Element Web | 13 | 5 | 3 | 7 |
| Flipt | 10 | 3 | 2 | 2 |

Compared with H0, the alternative H2 solved two more tasks each on Ansible and Element Web and one fewer on Flipt. All variants failed on 17 tasks.

We ran each search once and changed the journal and tool repair instructions together. The [paired scores](analysis.json) therefore describe these specific agent versions. Isolating the journal’s contribution would require a variant that changes only the journal and independent search repeats.
