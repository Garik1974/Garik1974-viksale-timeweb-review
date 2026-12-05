# QA74-5 · независимое заключение перед публикацией

**Сверка отчёта: PASS. Решение о допуске к тестовой установке: HOLD.** Время: 2026-12-05T19:50:29.923544+00:00. Проверяющий `/root/qa745_independent`.

Выполнена отдельная проверка первичных источников и точных финальных байтов: **253/253** source/hash/scope проверки на первом этапе и **85/85** заключительных условий. Закреплён **51 файл** core-сборки, включая журнал для канонического append. Подробные SHA-256, проверки и пределы — [FINAL-INDEPENDENT-REVIEW.json](FINAL-INDEPENDENT-REVIEW.json). Обязательных исправлений: **0**.

## Существенные выводы

- Два новых Timeweb receipts подтверждают PHP8.4(+ionCube) и включённую site-isolation только как параметры конкретных сайтов. Они не выданы за effective PHP/SAPI/modules/worker, права БД или закрытую доставку.
- Board wildcard при сохранённом partial_revokes=false трактуется как один произвольный символ. Доступ к иной БД не заявлен и не проверялся. Source loader-reset и scope проекта исправления сохранены.
- Рекомендованный П55/П59 отделён от статического Board `/shop/` и нынешнего separate native Shop. Сверка136/136 source и46/46 overlap не стала full UI/login приёмкой. Рекомендация target mapping остаётся проектом.
- Customer/staff Board и P55 имеют разные auth/mail paths; принятый9/9 callback и BoardHTTP8/8 не перенесены автоматически на Shop. P55 SMTP→PHP-mail fallback и отдельный adapter gap отражены.
- 12activeworkflow definitions, transient нули run filters, source cron/bot candidates и пустой прежний видимый Crontab не объявлены полным реестром Timeweb.
- Draft25changegroups содержит target paths/objects, known source pins и явные неизвестные before/final-after. Перепроверены136P55,17Boardnative и15+27SQL sourcepins. Исторический4file rollback и synthetic restore не выданы за полный target backup. Внешняя доставка не включается автоматически при rollback.

Все **шесть обязательных target-условий остаются BLOCKED**. Это соответствует первичным доказательствам. Прежние9/9,6/6 и две8/8 цепочки сохранены в прежних средах без повторного запуска.

Приложения, SQL, Timeweb, браузер, SMTP и Actions не исполнялись. Сделаны только локальные чтения/хеширование документов и сверка общедоступной первичной документации MySQL. Публикацию, private visibility, lease и readback проверяет координатор отдельно. Полный журнал предназначен только для существующего канонического пути; в stage входят запись и prefix receipt.
