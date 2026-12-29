# AOA — Agents Optimizing Agents

[![Русский](docs/ru.svg)](README.ru.md)

What mistakes recur when a low-cost model explains a coding agent’s actions? We compared ACE, GEPA, Reflexion and AutoSaddler, then tested whether extending reflection in AutoSaddler helped the agent solve unseen tasks.

Qwen3.7 Plus worked on the tasks through [OpenCode](https://github.com/anomalyco/opencode). GLM-5.3 reviewed the attempts and proposed changes.

Defense slides (in Russian) · [PDF](docs/presentation/AOA-NIR.pdf) · [PPTX](docs/presentation/AOA-NIR.pptx)

## Common reflection errors

We found two types of errors across all four methods. In 12 responses, the model contradicted the evidence. In 16, it made a causal claim without enough support. One response had both errors, bringing the total to **27 of 107 responses**.

Each AutoSaddler response covered eight tasks. The other methods reviewed one task at a time. This difference and the shared reflection model limit comparisons across methods.

[Annotations and examples](results/reflection/) · [ACE, GEPA and Reflexion scripts](src/reflection/)

## What we changed in AutoSaddler

We started with OpenCode 1.19.5 (**H0**). We optimized its harness (instructions, tools and agent control logic) in two ways.

- **H1** used the standard AutoSaddler V2 search with an OpenCode adapter.
- **H2** used [our version of AutoSaddler](src/optimizer/). We added a journal of accepted and rejected changes and asked the model to justify its conclusions and inspect tool code first.

During the H2 search on SWE, the optimizer [revisited a rejected idea](results/swe_bench/). The revised reminder to keep working survived a reload of the conversation history. In [4 of 12 iterations](results/reflection/autosaddler/), the description sent for reflection referred to a different version of the code than the one tested. Once in H1 and once in H2, the model attributed the outcome to a change missing from the tested code.

## Results on unseen tasks

The prefix identifies the benchmark used for optimization. Each column shows successful runs across 40 tasks with three runs per task.

| Harness | SWE-bench Pro | Terminal-Bench 2 |
|---|---:|---:|
| H0 | 52/120 (43.3%) | 56/120 (46.7%) |
| SWE-H1 | 57/120 (47.5%) | 47/120 (39.2%) |
| SWE-H2 | 55/120 (45.8%) | 53/120 (44.2%) |
| TB-H1 | 64/120 (53.3%) | 57/120 (47.5%) |
| TB-H2 | 58/120 (48.3%) | 47/120 (39.2%) |

**H2 showed no consistent advantage.** H1 beat H2 on both benchmarks when tested where it was optimized. H2 did better when transferring from SWE to Terminal, and H1 did better in the reverse direction.

We ran one H1 search and one H2 search on each benchmark, then tested each fixed harness three times. On SWE, automatic selection kept H0 after a validation tie. We evaluated SWE-H2 separately after reviewing all three H0 test results.

[SWE analysis](results/swe_bench/) · [Terminal analysis](results/terminal_bench/) · [Transfer tests](results/transfer/)

## Verify the results

You only need Git and Python 3.12 to check the saved data. No API keys are required. The script verifies scores, [paired comparisons](results/transfer/), [annotations and H2 decisions](results/reflection/autosaddler/) and [search costs](results/costs/).

```sh
git clone https://github.com/maxim283b/AOA.git
cd AOA
python3 verify_results.py
python3 -m unittest discover -s tests
```

[Code and setup](src/) · [Metrics](src/evaluation/) · [Experiment data](results/)
