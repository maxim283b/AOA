# AutoSaddler V2 в AOA

[![English](../../docs/en.svg)](README.md)

H1 и H2 обозначают два режима одного оптимизатора. Оба используют [AutoSaddler V2](https://github.com/microsoft/AutoSaddler/tree/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v2) из ревизии `e841543`. [V1](https://github.com/microsoft/AutoSaddler/tree/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v1) в эксперименте не запускали.

## Исходная реализация

В [цикле поиска Microsoft](https://github.com/microsoft/AutoSaddler/blob/e841543ce6cf6bdf690e65134b12a829ec9f66d1/src/autosaddler/v2/core/engine.py) оптимизатор выбирает родителя, предлагает правку, сравнивает версии и сохраняет выводы. [Адаптер OpenCode](../experiments/autosaddler_reproduction/engine.py) подключает этот цикл к агенту. Для обоих режимов нужен [общий патч](autosaddler-v2.patch). Он позволяет работать с исходниками OpenCode и вызывает журнал только при включённой памяти.

## Изменения в H2

| Этап | H1 | H2 |
|---|---|---|
| Диагностика | Оптимизатор сам выбирает, где искать исправление | Инструкции предлагают сначала изучить код инструмента и цикл агента |
| История | Граф версий и выводы прошлых итераций | Дополнительно до четырёх похожих попыток, в том числе отклонённых |
| Разбор результата | Выводы по итогам сравнения | Дополнительно статус гипотезы, свидетельства и следующий шаг |

[Флаг в конфигурации H1](../swe_bench/H1.yaml) равен `false`, [в H2](../swe_bench/H2.yaml) — `true`. Флаг `improved_autosaddler_v2` включает сразу все три изменения. [prompts.py](prompts.py) формирует запросы, [adaptive_memory.py](adaptive_memory.py) сохраняет и отбирает записи. Пример реальных данных есть в [журнале SWE-H2](../../results/swe_bench/search/H2/improved-journal.json).

## Как проверить различия без вызовов моделей

Установите [зависимости и патч](../README.ru.md#тесты-без-вызовов-моделей). Из каталога `src` запустите оба режима.

```sh
PYTHONPATH="$PWD:$PWD/../third_party/AutoSaddler/src" python -m pytest -v \
  experiments/autosaddler_reproduction/tests/test_complete_protocol.py -k test_optimizer_modes
```

[Тест](../experiments/autosaddler_reproduction/tests/test_complete_protocol.py) берёт настройки промптов из H1.yaml и H2.yaml. В каждом режиме AutoSaddler выполняет две итерации на синтетической задаче с заданными ответами моделей. При второй диагностике H2 получает запись о первой правке. В H1 дополнительного журнала нет.

[Отдельный тест](../experiments/autosaddler_reproduction/tests/test_improved_memory.py) проверяет, попадает ли отклонённая попытка в следующий запрос и какую оценку гипотезы должен вернуть оптимизатор.
