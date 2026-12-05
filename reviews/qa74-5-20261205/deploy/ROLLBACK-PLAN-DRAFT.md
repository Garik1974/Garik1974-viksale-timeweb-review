# QA74-5 · проект применения и отката

**DRAFT_NOT_EXECUTED · BLOCKED · HOLD.** Подготовлен 2026-12-05T22:47:35.524302+03:00. Этот документ не является командой на установку. Все действия ниже — условия будущего отдельного решения; QA74-5 не меняет Timeweb.

## Граница проекта

Доска — существующий тестовый vhost `viksale-review-cc131013.tw1.ru`, alias `BOARD_TEST_ROOT`. Для Магазина предложен цельный P55/P59 на существующем отдельном тестовом vhost `viksale-shop-review-cc131013.tw1.ru`, alias `SEPARATE_NATIVE_SHOP_TEST_ROOT`. Там сейчас другой native Shop. Основной домен, DNS и его привязки в проект не входят. Абсолютные приватные пути и реквизиты не публикуются.

[Манифест](INSTALLATION-MANIFEST-DRAFT.json) содержит каждый известный предлагаемый файл/объект, точный source-after pin либо конкретный незакреплённый вход, неизвестный fresh before, покрытие закрытой копией, обратный шаг и критерии. Значение `null` для before — **не доказательство отсутствия файла**. Хеш исходника — **не хеш фактического состояния Timeweb**.

Вся активируемая файловая зависимость должна оставаться внутри соответствующего site root: код, приватные конфиги, session/cache/temp/media, include и symlink targets. Новая панельная квитанция показывает включённую опцию изоляции на обоих сайтах; описание Timeweb говорит о блокировании обращений к файлам и ссылкам за пределами каталога. Это основание проверить замкнутость путей, а не доказательство фактического worker/DB/mail isolation. Shared-assets вне site root не следует включать в проект без отдельного подтверждения допустимой схемы.

## Что сделать до любого разрешения записи

1. Закрепить выбранный Shop mapping, полный конечный bundle, finite UI routes, landing `/`, safe frontend и отдельный совместимый closed-mail adapter. У Board закрепить loader/policy/роль-объект матрицу. Каждое отличие от принятых байтов имеет свой hash и узкую проверку только изменённого поведения.
2. Получить актуальный before receipt всех изменяемых файлов/объектов и зависимого mutable state. Для секретных carriers — закрытая version/equality-квитанция без публикации содержимого или secret-derived hashes. Состояние `ABSENT` допустимо лишь после точного чтения; неизвестное состояние останавливает план.
3. Прочитать metadata конкретной существующей закрытой копии: consistent timestamp/marker, состав, checksum/version manifest, доступность восстановления, границы сохранения ACL/owner/mode/links, SQL definitions/definers/grants, policy и registry. Копии исходного кода и prepared fixture не заменяют target before backup. Если копии нужного состава нет, отдельно согласовать её создание; сейчас его не выполнять.
4. Закрыть effective PHP/worker, test DB bindings/rights, full consumer registry и closed-delivery gates. Обеспечить, что остановка/возврат одного приложения не запускает неизвестные cron, ручные consumer или очередь на старой схеме/почте. Native Shop source manifest с `cron/bots.php`, `cron/stats_daily.php` и bot-модулями сам по себе не доказывает текущую активность, но их внешние ссылки обязаны попасть в охват.
5. Проверить полный обратный маршрут на согласованной синтетической копии выбранного кандидата и before-модели, если новые изменения требуют такого доказательства. Сохранить результат с actual env и exact hashes. Старые QA7426/6 и QA7438/8 не запускать повторно ради обновления даты.
6. Только после отсутствия обязательных unknown представить владельцу конкретный манифест, порядок и границы применения. Данное ТЗ не разрешает ни этот запуск, ни создание доступов.

## Будущий порядок применения, под отдельным решением

1. Проверить repo/candidate hashes и lease текущего before. Любой неизвестный drift или новый consumer → STOP, без перезаписи.
2. По согласованному provider-supported способу закрыть поступление побочных действий и quiesce перечисленных writers/queues. Утверждённое запрещение внешней почты и реальных платежей остаётся инвариантом. Никаких неизвестных service-команд или queue bootstrap.
3. Убедиться, что проверенная согласованная before-копия доступна; зафиксировать consistency marker DB/media и staged file inventory. Метод staging/activation остаётся незакреплённым до подтверждения возможностей целевого hosting. Если используются release dirs, все они должны быть внутри собственного site root; внешние symlinks исключены.
4. Применять только согласованные file/DB/role/policy изменения по зафиксированному dependency order. Schema-specific SQL, namespaces и definers должны иметь окончательный hash. Не использовать dump рабочих таблиц; не импортировать fixture SQL вслепую в существующую неизвестную схему. DDL и grant changes не считать единой откатываемой транзакцией.
5. Активировать совместимый routing/app/config/policy набор согласованным методом, с отдельным контролем worker/OPcache. Не оставлять окно, где новый route обслуживает старый loader/policy либо наоборот.
6. Выполнить только утверждённые в отдельном решении тестовые проверки: точный source/worker revision, все роли в тестовой границе, карточка/фото одного ID, заказ/позиция/резерв и P55/P59 номер/статус, closed delivery для обеих ролей. Объём новых проверок должен соответствовать изменённым файлам и целевой среде; текущий QA74-5 ничего не исполняет.
7. Resume только consumers из полного подтверждённого реестра с тем же PHP/root/schema/mail version set. Сохранить before/after receipts, результаты и фактическую последовательность.

## Условия немедленного STOP / отката

Любой незапланированный путь, неизвестный before pin, SQL identity вне утверждённой тестовой границы, неучтённый consumer, внешняя доставка, активный платёжный provider, нарушенный source pin, несовместимый worker/profile, dangling photo reference, дублирующий заказ/резерв или несогласованный P55/P59 статус останавливает применение/открытие.

Откат возможен лишь в подтверждённое состояние с полным покрытием. Если закрытая копия неполна, а после действия изменилось mutable state, нельзя обещать безопасное автоматическое восстановление: оставить target закрытым для побочных действий и передать владельцу точный конфликт/недостающий объект. Нельзя исправлять это удалением неизвестных таблиц, grants или файлов.

## Будущий порядок отката

1. Сохранить безопасный журнал произошедших шагов и закрыть affected writers/queues; не пересылать сообщения и не воспроизводить backlog.
2. Согласованно вернуть app/routing/config/policy из полного закрытого before набора. Для старого QA72 набора известен лишь узкий reverse order: `.htaccess` → `config/source-pins.json` → `client-entry.php` → `lib/ClientPage.php`. Этот порядок не считается достаточным для нового loader/mail/DB/Shop replacement.
3. Вернуть только затронутые test-schema objects/definitions/data и paired media по одному consistency marker. Восстановить approved definer/roles/grants компенсирующими scoped действиями, а не blanket REVOKE/DROP. Не возобновлять заведомо слишком широкий grant без отдельного решения.
4. Восстановить owner/mode/ACL/link metadata изменённых объектов. Файлы, созданные этим применением, удаляются только при документированном before=ABSENT и совпадении созданного hash; неизвестные объекты сохраняются для решения.
5. Вернуть private carrier versions закрытой сверкой; не переносить сессии между несовместимыми auth стеками. Политика audit/session invalidation должна быть согласована заранее.
6. Сохранить closed-mail denial и disabled payments независимо от исторической небезопасной fallback конфигурации. Возвращать PHP `mail()` внешнюю доставку как автоматический rollback нельзя.
7. По поддерживаемой процедуре устранить stale OPcache/mixed workers и подтвердить effective before source revision. Только затем восстановить approved consumer states и доступ к тестовой среде.

## Измеримые критерии завершения отката

| Область | Требуемая сверка |
|---|---|
| Файлы | 100% затронутых nonsecret before paths: SHA-256, длина, тип, mode/owner/ACL/link target совпадают; recorded ABSENT восстановлен; unlisted paths неизменны. |
| Приватная конфигурация | Закрытые version/equality receipts совпадают; значения и их хеши не раскрываются; role/receiver bindings соответствуют выбранному безопасному состоянию. |
| БД | Точная тестовая identity, definitions/definers/default roles/grant scope совпадают с receipt; новых объектов вне перечня нет. Данные сверяются только в подтверждённой синтетической схеме. |
| Фото/карточка | БД и медиа одного consistency marker; требуемые ссылки разрешаются к точным before image hashes, нет orphan/missing в затронутом наборе. |
| Shop | Приложение/route/settings/schema принадлежат одной согласованной реализации; legacy consumers не указывают на заменённый несогласованный root. Функциональный before критерий заранее определён, а не заимствован из другого стека. |
| PHP/cache | Датированное доказательство каждого target worker о правильном before revision/profile; отсутствует смешение версий. |
| Внешние действия | Mail relay/forward/queue/fallback запрещены; real provider не активирован; consumers возобновлены только из полного approved registry. |

Источники: [QA744 exact pins/rollback](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/EXACT-INPUTS-AND-ROLLBACK-SCOPE.json), [QA742 restore6/6](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/evidence/run-47549801147/QA742-RESTORE-RESULT.json), [QA744 backup metadata](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/BACKUP_PANEL-READONLY.json), [Shop design](../shop/IMPLEMENTATION-RECOMMENDATION.json), [Board correction](../board/CORRECTION-PROPOSAL.md), [fresh panel metadata](../live/SITE-PHP-SETTINGS-READONLY.json), [Timeweb isolation documentation](https://timeweb.com/ru/docs/virtualnyj-hosting/rabota-s-sajtom/izolyaciya-sajtov/).
