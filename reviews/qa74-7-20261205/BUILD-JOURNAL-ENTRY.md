

## QA74-7 · 06.12.2026 00:34:40 МСК · закреплённый Магазин П55/П59

Сквозной заказ **PASS** в одном запуске 003; полный допуск **BLOCKED**, Timeweb **HOLD**. Candidate tree `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`: 140 файлов и отдельная synthetic media fixture. Execution `c60a20099bef46688df190f5f56f2f4d3a3b6f37`, Actions 47571565958. [Отчёт](../qa74-7-20261205/QA74-7-REPORT.md), [матрица всех прогонов](../qa74-7-20261205/STEP-MATRIX.json), [источники](../qa74-7-20261205/SOURCE-AND-INPUT-INDEX.json).

- Подключены родные quote/checkout-info и cart/done в dispatcher; восстановлены два PHP П59 и два логотипа из exact source lineage. Board-вариант не подставлялся; бизнес-правила и auth guards сохранены.
- 001: 12 PASS/5 BLOCKED, quote200, оба входа/витрина/родная сводка; заказ не создан. 002: 11 PASS/1 BLOCKED, измеренный quote1599, точная JS-позиция и CSSOM18/18 П59; checkout вне области диагностики.
- 003 продолжает необходимую цепочку после наблюдаемого native завершения добавления, без повторного Today. Прежние первички сохранены; application candidate не менялся между прогонами.
- Order reference `VS-261205-19058`, safe counts `{'orders': 1, 'items': 1, 'checkouts': 1, 'reserved_units': 1}`. Один номер не собирается из разных БД/прогонов. Фикстура staff policy прежняя явная sec_dev_code=0; default owner-device остаётся BLOCKED.
- Быстрая навигация П55 остаётся открытым native race; ожидание завершения UI не является исправлением JS. Пределы TLS/backlog повторов указаны; причина старых остановок задним числом не заявляется.
- Оформление/зелёная тема, исходная device migration и дополнительный GET /api/v7/shop/summary404 открыты. Mobile П59 показывает частичное перекрытие sidebar; capture/CSS PASS не заменяет визуальную приёмку. Независимая сверка выполнена по первичкам и source pins; 6 hosting условий неизменны, 0 закрыты.
- Production/Timeweb изменений, внешней почты и платежей нет; секреты не экспортированы. [Чек-лист](../qa74-7-20261205/CHECKLIST-QA74-7.json), [следующие входы](../qa74-7-20261205/NEXT-STEPS.json).
