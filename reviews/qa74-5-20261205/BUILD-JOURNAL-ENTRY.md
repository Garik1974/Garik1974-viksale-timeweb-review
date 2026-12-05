

## QA74-5 — шесть направлений, новые факты и проект действий (05.12.2026 22:48:59 МСК)

База: QA74-4 @ 6605b71b1f503947cce58b74ce118f7e4495f1ab. Решение **HOLD / допуск BLOCKED**, обязательных открытых условий **6**, снятых в QA74-5 **0**. Шесть профильных субагентов отработали двумя волнами по три; отдельная независимая сверка — в материалах этапа.

Новое read-only Timeweb evidence 05.12.2026 22:37:38–22:38:14 МСК: на обоих точных test vhost выбран PHP8.4(+ionCube), isolation=true. Это panel configuration, не full version/SAPI/modules/pool. Новая source сверка: wildcard Board и loader-reset scope; 136/136 source /46/46 accepted webroot P55 pins; отдельные P55 auth_code/login_code mail paths с PHP-mail fallback; реестр известных background consumers. Новый GitHub metadata snapshot:12active workflow definitions, scoped transient run counts0 — не proof отсутствия Timeweb schedulers. Подготовлены draft install/rollback/backup-coverage и точные read-only запросы, не отправленные.

Зачтены прежние mail9/9, restore6/6, BoardHTTP8/8, ShopHTTP8/8 и legacy4file rollback6/6 строго в своих средах. Новых sandbox/application runs0. Timeweb writes/DB connections/app handlers/mail/payment/domain/new access0. COPY-VikSale writes0. Публикация только в согласованном Private репозитории.

Отчёт: [QA74-5](../qa74-5-20261205/QA74-5-READINESS-REPORT.md). [Матрица](../qa74-5-20261205/READINESS-MATRIX.json). [Чек-лист](../qa74-5-20261205/CHECKLIST-QA74-5.json). [Недостающие доказательства](../qa74-5-20261205/HOLD-REQUIRED-EVIDENCE.json). [Проект применения](../qa74-5-20261205/deploy/INSTALLATION-MANIFEST-DRAFT.json). [Независимая сверка](../qa74-5-20261205/independent/FINAL-INDEPENDENT-REVIEW.json).
