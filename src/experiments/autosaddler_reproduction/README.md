# OpenCode adapter

[![Русский](../../../docs/ru.svg)](README.ru.md)

[Protocol and test instructions](../../README.md)

| Module | Purpose |
|---|---|
| [engine.py](engine.py) | Creates the initial agent, selects tasks and connects the optimizer. |
| [prompts.py](../../optimizer/prompts.py) | Builds instructions and includes records of earlier attempts. |
| [source_build.py](source_build.py) | Checks the source files and builds OpenCode in a container. |
| [opencode.py](../../swe_bench/opencode.py) | Runs the agent on a task and submits the patch for evaluation. |
| [adapter.py](../../swe_bench/adapter.py) | Parses SWE-bench Pro test results. |
| [accounting.py](accounting.py) | Tracks model calls and token usage. |
