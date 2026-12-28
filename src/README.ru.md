# Код экспериментов

[![English](../docs/en.svg)](README.md)

- [ACE, GEPA и Reflexion](reflection/README.ru.md) — скрипты двух серий и проверка авторских реализаций.
- [AutoSaddler V2](optimizer/README.ru.md) — исходный алгоритм и отличия H2.
- [SWE-bench Pro](swe_bench/README.ru.md) — поиск, запуск OpenCode и проверка патчей.
- [Terminal-Bench 2](terminal_bench/README.ru.md) — интеграция с Harbor и проверка результатов.
- [Общий адаптер](experiments/autosaddler_reproduction/README.ru.md) связывает AutoSaddler с OpenCode.
- [Анализ](evaluation/) пересчитывает результаты двух бенчмарков и переноса.

## Проверка трёх прогонов SWE-bench Pro

Из корня репозитория запустите `python3 verify_results.py`. Модуль [repeats.py](evaluation/repeats.py) обрабатывает [360 итоговых запусков](../results/swe_bench/runs.csv) и сохраняет группировку повторов по задачам при расчёте интервалов. [Сводка и условия отбора](../results/swe_bench/README.ru.md) содержат результаты трёх прогонов.

При наличии локальных архивов `swe-bench-test-1.tar.gz`, `swe-bench-test-2.tar.gz` и `vm-results.tar.gz` таблицу можно собрать заново.

```sh
python3 src/swe_bench/export_repeats.py /path/to/test-archives-20261207 > runs.local.csv
diff results/swe_bench/runs.csv runs.local.csv
```

## Поиск на SWE-bench Pro

- [run.py](swe_bench/run.py) задаёт порядок поиска и проверки. [manifest.json](swe_bench/manifest.json) фиксирует задачи. [H1.yaml](swe_bench/H1.yaml) и [H2.yaml](swe_bench/H2.yaml) различаются флагом `improved_autosaddler_v2`.
- [Патч AutoSaddler](optimizer/autosaddler-v2.patch) подключает [журнал попыток](optimizer/adaptive_memory.py). [prompts.py](optimizer/prompts.py) передаёт записи оптимизатору и задаёт формат разбора.
- [analyze.py](swe_bench/analyze.py) проверяет исходный план. [final_alternative.py](swe_bench/final_alternative.py) отдельно оценивает кандидата, набравшего столько же баллов, сколько H0.
- [paired.py](swe_bench/paired.py) сравнивает версии на одних и тех же задачах. Модуль используют оба анализа и [проверка опубликованных результатов](../verify_results.py).

## Тесты без вызовов моделей

Из корня репозитория в Linux или macOS с Git и Python 3.12 выполните команды ниже. Патч применяется один раз к указанной версии AutoSaddler.

```sh
git clone --filter=blob:none https://github.com/microsoft/AutoSaddler.git third_party/AutoSaddler
git -C third_party/AutoSaddler checkout --detach e841543ce6cf6bdf690e65134b12a829ec9f66d1
git -C third_party/AutoSaddler apply ../../src/optimizer/autosaddler-v2.patch

python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r src/requirements-test.txt
cd src
PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src" python -m pytest -q experiments/autosaddler_reproduction/tests
```

Тесты используют небольшие локальные примеры и подменяют внешние службы. Они проверяют отбор кандидатов, передачу журнала, подсчёт токенов и восстановление оценки.

## Дополнительные счётчики первого прогона SWE

В [counts.csv](../results/swe_bench/search/counts.csv) для каждой задачи и версии есть балл, расход токенов и число вызовов модели. Столбцы `test_warnings` и `edit_errors` содержат число предупреждений о правке тестов и ошибок инструмента редактирования.

[export_counts.py](swe_bench/export_counts.py) заново строит таблицу при наличии локального архива. Он читает `step_finish` только в итоговых запусках, включает чтение и запись кэша во входные токены и сверяет суммы с `result.json`.

```sh
python3 src/swe_bench/export_counts.py /path/to/improved_v2_campaign > counts.local.csv
diff results/swe_bench/search/counts.csv counts.local.csv
```

## Что требуется для повторного поиска на SWE

Полный запуск требует доступа к обеим моделям, Docker с поддержкой Linux AMD64, исходного OpenCode 1.19.5, SDK и образов для сборки и проверки. В Git нет бинарных файлов, сырых журналов и данных [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro). В [fullsource](fullsource/) хранятся идентификаторы образов и образец параметров машины.

Исходный запуск привязан к [контрольным суммам файлов](swe_bench/freeze.json) и Git-ревизии H0. Состояние адаптера на момент эксперимента доступно в [коммите 7c02a38](https://github.com/maxim283b/AOA/tree/7c02a38efecac29246a9c2809868945f4ea1e8f2/swe). В текущей версии исправлен выбор инструкций для тестового режима. Контрольные суммы исходного опыта сохранены.

Зависимости образа оптимизатора для Linux AMD64 закреплены в [requirements.txt](operator_assets/jsonschema-linux-x64-py311/requirements.txt). Для сборки нужен локальный базовый образ `autoharness-pinned-base:20261112`. Пересборка меняет ID образа. Для новой серии зафиксируйте его в [optimizer_child_overlay.py](swe_bench/optimizer_child_overlay.py) до создания плана.

```sh
docker build --platform linux/amd64 -t nir-optimizer src/operator_assets/jsonschema-linux-x64-py311
docker image inspect --format '{{.Id}}' nir-optimizer
```

Проверка `python3 src/swe_bench/prepare_plan.py` восстанавливает разбиение из опубликованного набора 80 задач и списка трёх исключений. Она не меняет файлы.

Для нового поиска используйте отдельную копию проекта. Подготовьте исходники H0 в `tbv7/experiments/autosaddler_reproduction/harness_seed`, SDK в `src/third_party/opencode-plugin-sdk-1.19.5-linux` и корпус в `third_party/experiment_data/swe_bench_pro_v1.jsonl`. Заполните локальный `src/fullsource/host-lock.json`. Пути в обоих YAML заданы относительно каталога `src/swe_bench`. Для выбора рабочего пространства через монитор служит переменная `AUTOSADDLER_OPENCODE_ORGS`.

В новой копии сохраните исходный `freeze.json` отдельно перед созданием собственного плана. После подготовки окружения из каталога `src` выполните команды ниже. Последняя запускает платные обращения к моделям.

```sh
export PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src"
python -m swe_bench.run freeze
python -m swe_bench.run verify
python -m swe_bench.run run
```

Поиск следует исходному правилу выбора. Повторный запуск может дать другие патчи и оценки. Альтернативный H2 из опубликованной таблицы оценивали отдельно.
