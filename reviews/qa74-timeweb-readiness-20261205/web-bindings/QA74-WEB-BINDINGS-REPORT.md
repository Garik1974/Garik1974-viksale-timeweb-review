# QA74 — web-PHP, привязки и права Доски / магазина

Продолжение QA73 от commit `a75b922eee59a21530283400f70789ef8ea21c92`. Цель — `https://viksale-review-cc131013.tw1.ru/`. Проверки QA73 в изолированном PHP/MySQL зачтены; браузерные, функциональные и нагрузочные сценарии здесь не повторялись.

**Наблюдение статической DB-привязки Доски и прямых прав её SQL principal — PASS. Полная фактическая привязка native web-PHP — BLOCKED.** В правах обнаружена широкая область: `ALL PRIVILEGES` относится к шаблону имени schema с одним неэкранированным `_`, а не к единственному буквальному имени. Наличие другой совпадающей schema и доступ к рабочей БД не проверялись.

## Результаты по критериям

| Критерий | Результат | Среда и точное значение результата | Доказательство | Ближайший шаг |
|---|---|---|---|---|
| Привязка target domain к папке QA72 | PASS | Свежая авторизованная панель Timeweb: target находится в раскрытой строке именно этой папки | [Panel binding](QA74-LIVE-PANEL-BINDING.json) | Использовать эту установленную границу для разрешённых чтений |
| PHP в панели | PASS в области настройки | `8.4` — значение панели; patch и web SAPI не измерены | [Panel PHP](QA74-LIVE-PANEL-PHP.json) | Получить существующее наблюдение фактического web execution без запуска приложения или изменений |
| Фактический web SAPI и версия | BLOCKED | Коллекторы исполнялись в SSH/CLI; свежий `8.4.28`, SAPI `cli`, не является измерением web-PHP | [Config shapes](QA74-LIVE-CONFIG-SHAPES.json), [Board metadata](QA74-LIVE-BOARD-DB-METADATA.json) | Существующая штатная диагностическая точка/телеметрия, чья цепочка выполнения доказанно не вызывает ensure/migrate/GC |
| Статическая Board DB-привязка + одно прямое metadata-соединение | PASS в указанной области | Из неизменного loader и чистого JSON carrier разрешён один client tuple; DATABASE/CURRENT_USER/port/server version совпали с ним | [Board metadata](QA74-LIVE-BOARD-DB-METADATA.json) | Сопоставить с фактическим native web connection; CLI это не доказывает |
| `public`, `client`, `security_writer` | PASS наблюдения | В этом loader все три роли используют один tuple; для metadata создано одно соединение | [Board metadata → static_binding](QA74-LIVE-BOARD-DB-METADATA.json) | При оценке разделения привилегий учитывать установленное равенство |
| `staff`, `placement` | BLOCKED для подключения этих ролей | После замены `database.accounts` на пустой массив этот loader не присваивает им account. Попыток подключения не было | [Board metadata → static_binding.roles](QA74-LIVE-BOARD-DB-METADATA.json) | Подтвердить разрешённый актуальный источник конфигурации именно этих ролей; не выдумывать credentials и не исправлять host |
| Прямые grants и роли SQL principal | PASS наблюдения; строгая область одной буквальной schema не подтверждается | Две строки own SHOW GRANTS полностью разобраны; активных/доступных ролей в metadata нет; `partial_revokes=false` | [Board metadata → grants / roles](QA74-LIVE-BOARD-DB-METADATA.json) | Зафиксировать широкую область как риск; возможное изменение прав требует отдельного действия оператора |
| Полная транзитивная изоляция прав | BLOCKED | Объекты других schema не инвентаризировались; чужие definer privileges не запрашивались; фактическая web identity не измерена | [Board metadata → coverage](QA74-LIVE-BOARD-DB-METADATA.json) | Не повышать частичное metadata-наблюдение до доказательства полной изоляции |
| Source paths в подтверждённом корне Доски | PASS наблюдения | В корне Доски `public_html/shop/index.php` отсутствует; bootstrap совпал с native Board/Admin59 pin; оба candidate `vs.env` paths отсутствуют. Исторический QA72 Shop entry относился к отдельному тестовому корню | [Shop live source/stat](QA74-LIVE-SHOP-SOURCE.json), [уточнение source-карты](QA74-SHOP-ROUTE-SOURCE-MAP.json) | Не смешивать одинаковые относительные пути двух разных корней |
| Source-ветка `/shop/` на target | PASS в области установленного source | Все три source pins и выбранная manifest shape совпали: `.htaccess → __viksale_reference.php → ExactReferenceReader → static HTML`; эта ветка не вызывает DB factory | [Route V2 primary](QA74-LIVE-TARGET-SHOP-ROUTE-V2.json), [source-карта](QA74-SHOP-ROUTE-SOURCE-MAP.json) | Сохранять границу source-конфигурации: actual HTTP/vhost применение и bytes конечного HTML здесь не измерялись |
| Отдельно размещённый native Shop: DB factory / web identity / grants | BLOCKED | QA72 Shop entry относился к отдельному тестовому корню, который текущие Board-root чтения не исследовали. Target `/shop/` source-ветка оказалась статической | [Route V2 primary](QA74-LIVE-TARGET-SHOP-ROUTE-V2.json), [Shop source map](../shop-source/QA74-SHOP-BOOTSTRAP-SOURCE-MAP.json) | Подтвердить актуальную привязку отдельного test Shop root и его штатной фабрики / web context средствами только чтения |

## Что установлено свежими чтениями

В 18:55:51 МСК (15:55:51 UTC) авторизованная панель показала target domain в строке папки QA72. В этой же строке виден ещё один `tw1` hostname. Это не основание объявлять его production. Панельная настройка PHP `8.4` снята в 18:54:31 МСК и затем связана с этой строкой. Панель БД отдельно показывала `MySQL 8.4`; это UI metadata, не измерение версии конкретного native соединения. [Panel binding](QA74-LIVE-PANEL-BINDING.json), [Panel PHP](QA74-LIVE-PANEL-PHP.json), [Database panel](QA74-LIVE-DB-PANEL.json).

В 19:04:32 МСК проведено чтение только пяти разрешённых config paths. Полный loader совпал с известным QA72 AFTER pin; runtime и travel — чистые JSON/base64 carriers; example — literal return array; точный `config/shop.php` отсутствует. Значения конфигурации, runtime hashes и имена переменных окружения не экспортировались. PHP использовался только как tokenizer, SAPI `cli`, версия `8.4.28`. Loader/config PHP не исполнялся. [Первичка](QA74-LIVE-CONFIG-SHAPES.json).

В 19:16:25 МСК (16:16:25.892500 UTC) проведено отдельное чтение трёх файлов: known loader, runtime carrier и pinned `FullBoardEnvironment.php`. Оба source pins совпали. Pure-data parser извлёк значения в памяти хоста; корневой literal совпал с подтверждённым корнем, `board_origin` — с target. Loader полностью заменяет `database`, поэтому example/travel для этого DB-section не требовались. JSON с повторяющимися ключами отвергается. Конфигурация PHP, `require`, native factory и application bootstrap не исполнялись. [Первичка](QA74-LIVE-BOARD-DB-METADATA.json).

Один прямой PDO из SSH/CLI дал пять положительных сравнений: выбранная schema, аутентифицированный principal, port, server version соответствуют статически разрешённым значениям; сервер удовлетворяет условию MySQL 8 или новее. Наружу выведены только сравнения. Полные реквизиты, имена схем и пользователей не сохранены. Версия `8.4.28` здесь измерена свежим CLI-процессом; фактический web SAPI и web patch по-прежнему неизвестны.

## Реальная ширина grants

Own SHOW GRANTS вернул две полностью разобранные строки:

1. `USAGE` в глобальной области, без grant option. Эта строка сама по себе не предоставляет глобальных прав на данные.
2. `ALL PRIVILEGES` на всех объектах schema, заданной шаблоном, без grant option. Редактированная форма имени: `LITERAL → ONE_CHAR → LITERAL`. `partial_revokes=false`; шаблон совпадает с текущей schema и семантически способен охватить другие имена.

Это фактический риск области прав: в определении GRANT нет ограничения одним буквальным именем schema. Проверка не перечисляла другие БД, не проверяла существование других совпадающих имён и не читала рабочие строки. Поэтому она не доказывает доступ к production. Семантика `USAGE`, role expansion и partial revokes сверена с [официальной документацией MySQL SHOW GRANTS](https://dev.mysql.com/doc/refman/8.0/en/show-grants.html), [partial revokes](https://dev.mysql.com/doc/refman/8.0/en/partial-revokes.html) и [MySQL 8.4 GRANT](https://dev.mysql.com/doc/refman/8.4/en/grant.html).

`APPLICABLE_ROLES` и `ENABLED_ROLES` успешно прочитаны и пусты; `activate_all_roles_on_login=false`. Два дополнительных `SHOW GRANTS ... USING` поэтому не выполнялись. Это наблюдение текущего principal/соединения, а не утверждение о любых других учётках сервера. [Первичка → roles / query_trace](QA74-LIVE-BOARD-DB-METADATA.json).

В выбранной schema metadata показала пять видимых views, все с `SQL SECURITY DEFINER`, definer равен текущему account. Видимых routines, triggers и events в этих запросах не возвращено. Это ограничено видимостью metadata под данным account; отсутствие строк не повышается до доказательства отсутствия скрытых объектов. Определения views/routines, trigger bodies и event bodies не читались и не выполнялись. [Первичка → selected_schema_definers](QA74-LIVE-BOARD-DB-METADATA.json).

Все девять фактически запрошенных операций metadata завершились `OBSERVED`: identity, own grants, role settings, applicable roles, enabled roles, views, routines, triggers, events. Код не посылал `SET SESSION`, DDL/DML, `GRANT`/`REVOKE`, `SET ROLE`, `CALL`, SQL чтения/записи файлов или почтовые действия. Результаты SHOW GRANTS — прочитанные строки, они не исполнялись.

## Текущие источники Shop: точный BLOCKED

В 19:19:48 МСК (16:19:48.402742 UTC) выполнена последняя ограниченная source/stat проверка. Она не исполняла PHP и не подключалась к БД. [Первичка](QA74-LIVE-SHOP-SOURCE.json).

- В подтверждённом корне Доски точный `public_html/shop/index.php` отсутствует. QA72 TIMEWEB-METADATA прямо относил своё чтение Shop entry к **отдельному тестовому корню**. Поэтому свежий результат не доказывает исчезновения ранее наблюдавшегося QA72 Shop файла: отдельный Shop root этой проверкой не читался.
- В том же корне Доски `public_html/bootstrap.php` совпал с native Board/Admin59 source pin и не совпал с P55 bootstrap pin. В нём подтверждены фиксированные признаки `db()` и `vsdLocalConnect`.
- В корне Доски source-derived `public_html/private/vs.env` и `private/vs.env` отсутствуют. Это только `O_PATH`/stat; содержимое env не читалось.
- Ранее Stage A независимо установил отсутствие точного `config/shop.php` также в корне Доски.

Само отсутствие перечисленных файлов не устанавливает HTTP результат `/shop/`. Поэтому нет основания сообщать, что URL отсутствует, приложение не работает либо отдельно размещённый Shop не имеет подключения к БД. Дополнительный локальный анализ уже имеющихся QA72/QA73 исходников нашёл конкретную цепочку; затем она проверена новым ограниченным чтением source pins.

**19:30:25 МСК (16:30:25.384927 UTC): все три source pins совпали.** Текущий `.htaccess` совпал с точным installation BEFORE из `CANDIDATE-PINS.json` — 5 293 B / `7905f296dfb067b2444611ea02acf1836b83fd51dc3710ac58776ecd83181dab`; candidate AFTER не совпал. Entry `__viksale_reference.php` и `ExactReferenceReader.php` совпали с закреплёнными исходниками. Manifest успешно разобран как JSON: выбранный `entrypoints.shop` имеет корректную относительную HTML-ссылку на запись files, HTML MIME, неотрицательный целый размер и SHA256 допустимой формы; значения/пути/хеши наружу не выведены. [Route V2 primary](QA74-LIVE-TARGET-SHOP-ROUTE-V2.json).

В этих совпавших исходниках `/shop/` попадает в final `.htaccess` catch-all, далее entry подключает `ExactReferenceReader`. Reader выбирает `entrypoints.shop` и направляет на статический HTML в каноническом reference prefix; DB factory эта ветка не вызывает. Это подтверждает **установленную source-конфигурацию**, но не фактическое исполнение HTTP/vhost, итоговый статус ответа или соответствие bytes конечного HTML. Последний HTML не читался. [Точная source-карта](QA74-SHOP-ROUTE-SOURCE-MAP.json).

Первый [route readback](QA74-LIVE-TARGET-SHOP-ROUTE.json) сохранён как история исправления ссылки на источник: reference entry/reader и manifest shape уже совпали, но для `.htaccess` ошибочно использовался 6 512-байтовый intermediate sandbox baseline вместо installation BEFORE. Это не было доказательством host drift. V2 изменил только known BEFORE pin на подтверждённые bytes из candidate manifest. Локальный QA72 reference manifest также обрезан для fixture; его hash не использовался как expected host pin.

Точный недостающий факт для native Shop — актуальная привязка отдельно размещённого test Shop root к его entrypoint/DB factory, затем фактически выбранный web context/конфигурационный источник. В текущем target source-карта `/shop/` ведёт к static reference, поэтому её нельзя использовать как доказательство native Shop DB identity. Credentials другого приложения или изолированной QA73 fixture не подставлялись. QA73 P55/P59 functional/concurrency PASS сохраняется в его прежней среде и области; он не подменяет native Timeweb связь.

После финального source readback в 19:30:25 МСК новые удалённые чтения в этой ветке не выполнялись. Ближайшее дальнейшее действие — получить указанную привязку отдельного native test Shop из уже существующих штатных метаданных или авторизованных актуальных исходников, без установки, запуска приложения и изменения конфигурации.

## Почему HTTP handler не использован как read-only обход

В закреплённом исходнике handler до dispatch вызываются загрузка/миграция ключа и подготовка закрытых файлов/deny-rules; многие операции `files_v2` дополнительно проходят GC. `handler_capabilities_v2` минует dispatcher GC, но не общую bootstrap-подготовку. Его PHP SAPI/version относятся к handler, а не автоматически к native Board/Shop. Внутренние `db_ping`/`db_query` разрешают соединение из `config/db.php`, без выбора native роли/конфига приложения. Этот protected config не читался. [Source audit](QA74-WEB-BINDINGS-ROUTE-AUDIT.json), [Plan](READ-ONLY-OBSERVATION-PLAN.md).

Это вывод по проверенным исходникам, не заявление об отсутствии любой другой diagnostic-точки на сервере. Точный недостающий факт для web-PHP — существующий наблюдаемый маршрут/системная телеметрия, которые связывают target HTTP execution с SAPI/version и native connection context без запуска приложения и побочных ensure/migrate/GC.

## Воспроизводимость и контроль вывода

- [Stage A observer — пин и review](../OBSERVER-SOURCE-PINS.json): 16 952 B, SHA256 `62e14445aa7cba9b99b9bce86e4a782282de57d04548d6e7c483b8dee6dbe4ab`; [independent review](QA74-CONFIG-SHAPES-INDEPENDENT-REVIEW.json) — PASS_WITH_LIMITS.
- [Board metadata observer — пин и review](../OBSERVER-SOURCE-PINS.json): 45 445 B, SHA256 `5e519755d9b35094c5856a7abad3320efdda211ae05bc44cbd057029e4970738`; [independent review](QA74-BOARD-DB-OBSERVER-INDEPENDENT-REVIEW.json) — PASS_WITH_LIMITS, must-fix 0; [local review](BOARD-DB-METADATA-LOCAL-REVIEW.json) — AST и синтетические guard/privacy/grant cases PASS. Локально PHP/MySQL не запускались.
- [Live Board primary](QA74-LIVE-BOARD-DB-METADATA.json): 8 080 B, SHA256 `3c3cbdcc2292e20343871839ec29bca3322074b9cacb501de7efde594923a138`.
- [Shop source/stat observer — пин и review](../OBSERVER-SOURCE-PINS.json): 11 612 B, SHA256 `d64cee90c73de9717765e4666929cb85f0332effe0c608cc84b5d506e53272aa`; [independent review](QA74-SHOP-SOURCE-OBSERVER-INDEPENDENT-REVIEW.json) — PASS_WITH_LIMITS, must-fix 0; [live primary](QA74-LIVE-SHOP-SOURCE.json).
- [Route source observer V2 — пин и review](../OBSERVER-SOURCE-PINS.json): 13 527 B, SHA256 `45876a0e36574ee77170017fb3d32fb7116e2e20a7b47e7c55999510c4c3881c`; [исходный narrow observer review](QA74-TARGET-SHOP-ROUTE-OBSERVER-INDEPENDENT-REVIEW.json), [V2 live primary](QA74-LIVE-TARGET-SHOP-ROUTE-V2.json). Между V1/V2 изменился только known BEFORE size/SHA `.htaccess`.

Чтения применяли directory/file anchors, `O_NOFOLLOW`, `O_NOATIME`, owner/nlink/permissions guards и проверку стабильности файлов. Live primary подтверждает неизменность прочитанных anchors/files. Код исполнялся из памяти процесса без установки файлов наблюдателя; реквизиты для отдельного PDO-коллектора передавались через stdin. Секреты и raw SQL metadata находились только в RAM/локальном pipe хоста; наружу прошла фиксированная редактированная проекция. Main domain, конфигурация, grants и рабочие строки не изменялись.

## Актуальный маршрут и итог готовности

Разрешённый маршрут `static config в RAM → direct PDO metadata` фактически выполнен. Требования иметь только `mysql login-path` нет; оно не является действующим ограничением. Обновлённый [план](READ-ONLY-OBSERVATION-PLAN.md) отделяет выполненный SSH/CLI этап от оставшегося web-наблюдения.

**Target-ready: BLOCKED.** Доказаны panel binding, настройка PHP, статический Board tuple, прямые CLI grants с указанной широкой областью и установленная source-ветка `/shop/` к статическому reference. Не доказаны фактический web SAPI/version/identity, полная транзитивная изоляция и DB binding отдельно размещённого native Shop. Для этой ветки подготовлена машинная [итоговая квитанция](QA74-WEB-BINDINGS-CONCLUSION.json). Проверка закрытого тестового почтового приёмника рассматривается отдельной mail-веткой; этот отчёт не повышает её статус.

Публикационная копия: ссылки на исполняемые наблюдатели ведут в реестр проверенных исходных пинов. Первичные JSON сохранены без изменений; команды и конкретные локаторы хоста не включены.
