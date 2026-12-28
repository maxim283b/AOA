# Адаптер OpenCode

[![English](../../../docs/en.svg)](README.md)

[Методика и запуск тестов](../../README.ru.md)

| Модуль | Назначение |
|---|---|
| [engine.py](engine.py) | Создаёт начальную версию агента, выбирает задачи и подключает оптимизатор. |
| [prompts.py](../../optimizer/prompts.py) | Формирует инструкции и передаёт записи прошлых попыток. |
| [source_build.py](source_build.py) | Проверяет состав исходников и собирает OpenCode в контейнере. |
| [opencode.py](../../swe_bench/opencode.py) | Запускает агента на задаче и передаёт патч на проверку. |
| [adapter.py](../../swe_bench/adapter.py) | Разбирает результаты тестов SWE-bench Pro. |
| [accounting.py](accounting.py) | Учитывает вызовы моделей и расход токенов. |
