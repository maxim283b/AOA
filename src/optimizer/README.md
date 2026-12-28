# AutoSaddler V2 in AOA

[![Русский](../../docs/ru.svg)](README.ru.md)

H1 and H2 are two configurations of the same optimizer. Both use [AutoSaddler V2](https://github.com/microsoft/AutoSaddler/tree/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v2) at revision `e841543`. We did not run [V1](https://github.com/microsoft/AutoSaddler/tree/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v1).

## Original implementation

In [Microsoft’s search loop](https://github.com/microsoft/AutoSaddler/blob/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v2/core/engine.py), the optimizer selects a parent, proposes a change, compares versions and records what it learned. The [OpenCode adapter](../experiments/autosaddler_reproduction/engine.py) connects this loop to the agent. Both configurations require a [shared patch](autosaddler-v2.patch) that lets the optimizer work with OpenCode source files and access the journal when memory is enabled.

## Changes in H2

| Stage | H1 | H2 |
|---|---|---|
| Diagnosis | The optimizer decides where to look for a fix | Instructions suggest inspecting the tool code and agent loop first |
| History | Version graph and lessons from earlier iterations | Also includes up to four similar attempts, including rejected ones |
| Review | Lessons from the comparison | Also records hypothesis status, evidence and the next step |

The `improved_autosaddler_v2` flag controls all three changes. It is `false` in [H1](../swe_bench/H1.yaml) and `true` in [H2](../swe_bench/H2.yaml). [prompts.py](prompts.py) builds requests. [adaptive_memory.py](adaptive_memory.py) stores and selects entries. See the [SWE-H2 journal](../../results/swe_bench/search/H2/improved-journal.json) for an example from the experiment.

## Check the differences offline

Install the [dependencies and patch](../README.md#offline-tests). Run both configurations from `src`.

```sh
PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src" python -m pytest -v \
  experiments/autosaddler_reproduction/tests/test_complete_protocol.py -k test_optimizer_modes
```

The [protocol test](../experiments/autosaddler_reproduction/tests/test_complete_protocol.py) loads prompt settings from H1.yaml and H2.yaml. Each configuration runs two AutoSaddler iterations on a synthetic task with fixed model responses. At the second diagnosis, H2 receives a record of the first change. H1 has no additional journal.

A [separate test](../experiments/autosaddler_reproduction/tests/test_improved_memory.py) checks whether the next prompt includes a rejected attempt and how the optimizer should assess the hypothesis.
