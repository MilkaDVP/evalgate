# Проверка итогового проекта

| Что посмотреть | Где |
| --- | --- |
| Quality CI | [Конфигурация](.github/workflows/quality.yml) · [последние запуски](https://github.com/MilkaDVP/evalgate/actions/workflows/quality.yml?query=branch%3Amain) · [успешный запуск первого полного прогона](https://github.com/MilkaDVP/evalgate/actions/runs/47495631420) |
| Project CI | [Конфигурация](.github/workflows/project.yml) · [последние запуски](https://github.com/MilkaDVP/evalgate/actions/workflows/project.yml?query=branch%3Amain) · [успешный запуск первого полного прогона](https://github.com/MilkaDVP/evalgate/actions/runs/47495631407) |
| Публичный результат | [HTML-отчёт](https://milkadvp.github.io/evalgate/) · [отчёт JSON](https://milkadvp.github.io/evalgate/report.json) · [SHA256SUMS](https://milkadvp.github.io/evalgate/SHA256SUMS) |
| Декларация моделей | [AI_MODELS.md](AI_MODELS.md) |

На странице отчёта есть ссылка на выпустивший его запуск и SHA коммита. На странице этого запуска в разделе **Artifacts** доступен `evalgate-report` с входами и результатом. В журнале **Quality CI** видны команды, модульные тесты и отдельная проверка CLI. Ожидаемые диагностические коды 1 и 2 проверяются внутри теста. Незаявленный код завершения или неверное содержимое артефакта приводят к падению проверки.

При локальном прогоне Python 3.9 отклонил аннотации с объединением типов. Добавлено отложенное вычисление аннотаций. После исправления модульные проверки и сценарий на сохранённых ответах прошли на локальном Python.

Первый облачный Project CI завершился успешно и сообщил об устаревшем Node.js 20 в шагах загрузки артефактов и публикации. Обновлены `upload-artifact`, `upload-pages-artifact` и `deploy-pages`. Описание и предупреждения доступны в журнале первого облачного запуска.
