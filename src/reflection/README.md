# ACE, GEPA and Reflexion in OpenCode

[![Русский](../../docs/ru.svg)](README.ru.md)

We adapted three upstream implementations to OpenCode to see [which reflection errors recur](../../results/reflection/) when methods use experience in different ways. In both series, Qwen3.7 Plus worked on the tasks and GLM-5.3 reviewed its attempts. The models, environment and task samples differ from those in the original studies.

## Implementations and settings

| Method and revision | First series | Second series |
|---|---|---|
| [ACE, 82709de](https://github.com/ace-agent/ace/blob/82709de050e1db6e6ef2f07bcb0393560b94992a/ace/ace.py) | Called Reflector and Curator. Retried a failed task if the rules changed. | Called `ACE._train_single_sample`. The agent could run up to three rounds after the first attempt. Curator then updated the rules and the agent tried again. Memory started empty on each benchmark. |
| [GEPA, a1c0d03](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/api.py) | Called `gepa.optimize` after a failure. The adapter allowed one new instruction. | Called `optimize` on every task and let GEPA decide when to stop. A second edit was allowed. |
| [Reflexion, 218cf0e](https://github.com/noahshinn/reflexion/blob/218cf0ef1df84b05ce379dd4a8e47f17766733a0/alfworld_runs/main.py) | Called `update_memory` after the first failure. Our code parsed the log and appended a plan of up to 4,096 tokens to the instructions. | Used the ALFWorld loop and memory format with our executor. The agent had up to two attempts. Each failure produced a plan of up to 256 tokens. The final plan did not trigger a third attempt. |

In both series, GEPA received one task at a time with `seed=46` and `max_metric_calls=3`. Repeated evaluations of the same instruction reused its cached score, so three metric calls could mean fewer than three agent runs. Reflexion and GEPA reset history for each task. ACE carries rules across tasks within a benchmark.

In the first series, the ACE Reflector limit ranged from 4,096 to 32,768 tokens. The second series allowed 4,096 tokens per response and up to 80,000 for the rules. Each series started with empty memory.

## Run scripts

[launch](launch/) contains snapshots of scripts from the experiment machine. The [checksums](launch/SHA256SUMS) refer to the final files for each queue. Limits and failure handling changed during the runs.

| Series | Search control | Execution and scoring |
|---|---|---|
| 1 | [queue46.py](launch/queue46.py), [cycles.py](launch/cycles.py) | [trial.py](launch/trial.py) |
| 2 | [ACE](launch/repeat2/ace.py), [GEPA and Reflexion](launch/repeat2/methods.py) | [ACE](launch/repeat2/trial.py), [GEPA and Reflexion](launch/repeat2/solve_trial.py) |

The [task list](launch/tasks.json) contains 24 SWE-bench Pro and 22 Terminal-Bench 2 training tasks. The `order` function sets their sequence. We checked patches on SWE and ran the Terminal verifier through Harbor. Reflection used the agent’s action history and verifier feedback.

We ran these SWE commands from the queue directory on the VM. For Terminal, use `tb` as the argument. These runs incur charges and require the VM environment, local gateway, original H0 build, adapters and benchmark data. The snapshot excludes these dependencies.

```sh
python queue46.py swe
python repeat2/ace.py swe
python repeat2/methods.py swe
```

## Check the code without paid calls

Run these commands from the AOA root on Linux or macOS with Python 3.12.

```sh
python3.12 -m venv .venv-reflection
. .venv-reflection/bin/activate
python -m pip install -r src/reflection/requirements.txt
python src/reflection/smoke.py --install
python src/reflection/smoke.py
```

The `--install` command downloads the [pinned revisions](sources.json) to `third_party/reflection` and caches the ACE tokenizer. The [smoke test](smoke.py) checks file hashes and runs both versions of each method in a temporary directory. It blocks network access and external processes and uses fixed model responses and verification results. To check annotations, run `python3 verify_results.py` from the AOA root.

## Source data

In [cycles.csv](../../results/reflection/cycles.csv), `attempts` lists scores in order, `final` holds the final score and `reflections` counts reflection responses. The export includes only completed cycles with a valid score.

If you have the `runs` and `repeat2/runs` archives, run these commands from the repository root.

```sh
python3 src/reflection/export.py /path/to/reflection-native-46 > cycles.local.csv
diff results/reflection/cycles.csv cycles.local.csv
```
