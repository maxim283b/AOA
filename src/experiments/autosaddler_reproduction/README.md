# Адаптер OpenCode

[Методика и запуск тестов](../../README.md)

| Модуль | Назначение |
|---|---|
| [engine.py](engine.py) | Создаёт начальную версию агента, выбирает задачи и подключает оптимизатор. |
| [opencode_prompt_pack.py](opencode_prompt_pack.py) | Формирует инструкции и передаёт записи прошлых попыток. |
| [source_build.py](source_build.py) | Проверяет состав исходников и собирает OpenCode в контейнере. |
| [opencode.py](../../swe_bench/opencode.py) | Запускает агента на задаче и передаёт патч на проверку. |
| [adapter.py](../../swe_bench/adapter.py) | Разбирает результаты тестов SWE-bench Pro. |
| [accounting.py](accounting.py) | Учитывает вызовы моделей и расход токенов. |
