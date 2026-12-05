# Проверка итогового проекта

| Что посмотреть | Где |
| --- | --- |
| Quality CI | [Конфигурация](.github/workflows/quality.yml) · [история запусков](https://github.com/MilkaDVP/evalgate/actions/workflows/quality.yml) |
| Project CI | [Конфигурация](.github/workflows/project.yml) · [история запусков](https://github.com/MilkaDVP/evalgate/actions/workflows/project.yml) |
| Публичный результат | [HTML-отчёт](https://milkadvp.github.io/evalgate/) · [отчёт JSON](https://milkadvp.github.io/evalgate/report.json) · [SHA256SUMS](https://milkadvp.github.io/evalgate/SHA256SUMS) |
| Декларация моделей | [AI_MODELS.md](AI_MODELS.md) |

На странице отчёта есть ссылка на выпустивший его запуск и SHA коммита. На странице этого запуска в разделе **Artifacts** доступен `evalgate-report` с входами и результатом. В журнале **Quality CI** видны команды, модульные тесты и отдельная проверка CLI. Ожидаемые диагностические коды 1 и 2 проверяются внутри теста. Незаявленный код завершения или неверное содержимое артефакта приводят к падению проверки.

При локальном прогоне Python 3.9 отклонил аннотации с объединением типов. Добавлено отложенное вычисление аннотаций. После исправления модульные проверки и сценарий на сохранённых ответах прошли на локальном Python.
