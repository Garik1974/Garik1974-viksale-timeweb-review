# QA74-4 — решение о допуске к тестовой установке ВикСейл

**Решение: HOLD. Допуск к тестовой установке — BLOCKED.** Шесть обязательных групп условий целевой площадки остаются незакрытыми. Подтверждённые песочницы и точные входы зачтены; новых прогонов не было. Это решение по готовности, а не запрос разрешить установку сейчас.

Основания: [QA74-1 b6a0dd6](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/QA74-1-REPORT.md), [QA74-2 93449b4](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/QA74-2-REPORT.md), [QA74-3 e303f6c](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/QA74-3-REPORT.md) и их первичные артефакты. Все даты ниже — **5 декабря 2026 года, МСК (UTC+3)**; точные UTC-метки есть в JSON. Квитанции новых штатных чтений панели имеют метки **22:09:13–22:12:35 МСК**.

Цель — `viksale-review-cc131013.tw1.ru`. Отдельный `viksale-shop-review-cc131013.tw1.ru` проверен как отдельная panel binding. Статическая витрина `/shop/` в корне Доски, этот native Shop и принятый компонент П55/П59 имеют разные подтверждённые контексты; их привязки нельзя переносить друг на друга.

## Матрица условий

PASS принимается только в указанной среде и области. BLOCKED означает, что обязательное утверждение не доказано либо наблюдённая конфигурация не устанавливает нужную границу. N/A не освобождает от условий готовности.

| Условие | Статус | Среда и время | Фактическое наблюдение и источник |
|---|---|---|---|
| Точные опубликованные входы | **PASS** | Private Git + независимая сверка; **22:07 МСК** | 413/413 файлов совпали с immutable Git blobs и размерами; SHA-256 пересчитаны. Это фиксация входов, не готовый target-install ZIP. [источник 1](independent/PUBLISHED-BYTE-VERIFICATION.json) · [источник 2](EXACT-INPUTS-AND-ROLLBACK-SCOPE.json) |
| Привязка тестового домена | **PASS** | Панель Sites; **22:12:35 МСК** | Доска и отдельный native Shop найдены в своих строках; фактический href Магазина сверён. В обоих строках настройка PHP 8.4. [источник 1](live/SITES-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-PANEL-BINDING.json) |
| Веб-PHP сервера провайдера | **PASS** | WEB_PROVIDER, QA74-1; **19:49:39 МСК** | PHP 8.4.28; Server API выбранной проекцией не найден. Это отдельный серверный контекст, не измерение целевого vhost. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-PROVIDER-WEB-PHP.json) |
| Фактический web-PHP цели | **BLOCKED** | WEB_TARGET; **22:12:35; прежняя первичка 19:49 МСК** | Версия/SAPI/modules/worker identity цели не установлены. Настройка 8.4, provider/CLI 8.4.28 и sandbox 8.3.6 остаются разными фактами. [источник 1](live/SITES-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-PROVIDER-WEB-PHP.json) |
| Статические роли и CLI-права Доски | **PASS** | STATIC_CONFIG + CLI_METADATA; **19:16:25; 20:01:27 МСК** | public/client/security_writer используют один tuple; staff/placement не назначены после reset. Прямые grants включают ALL PRIVILEGES по шаблону схемы с wildcard; partial_revokes=false. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-LIVE-BOARD-OPTIONAL-BINDING.json) |
| Привязки и границы прав web-Доски | **BLOCKED** | WEB_TARGET_BOARD_DB; **22:09:13 + первичка 19:16 МСК** | Effective web-role→SQL identity и полная граница прав не доказаны. Панель показывает список БД без нужного web mapping; к рабочим БД не подключались. [источник 1](live/DATABASE_PANEL-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json) |
| Отдельный native Shop: source/input | **PASS** | PANEL + SOURCE + STATIC_CONFIG; **20:01–20:16; панель 22:12 МСК** | У отдельного Магазина свой корень/код; host/port статического input совпадают с Доской, schema/principal отличаются. Текущий href привязки подтверждён. [источник 1](live/SITES-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-NATIVE-SHOP-PANEL-BINDING.json) |
| Привязки и права выбранного Магазина | **BLOCKED** | SELECTED_TARGET_SHOP_DB; **22:09–22:12 + QA74-1 МСК** | Не определены полный selected-target mapping, effective factory и собственные grants. П55/П59 песочницы и отдельный native Shop не отождествляются. [источник 1](live/SITES-READONLY.json) · [источник 2](live/DATABASE_PANEL-READONLY.json) |
| Наблюдаемые фоновые метаданные | **PASS** | Cron UI + прежние STATIC/PROCESS; **22:09:40; прежние 20:03/20:08 МСК** | В видимой Cron-таблице 0 строк. Ранее — один shell в снимке и три maintenance gates=false. Это ограниченные наблюдения. [источник 1](live/CRON_PANEL-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/background/QA74-BACKGROUND-FINAL.json) |
| Полный реестр фоновых consumers | **BLOCKED** | ACCOUNT / SERVICE / EXTERNAL; **22:09:40 МСК** | Нет полного реестра с явным охватом и PHP/root/DB/mail привязками. Ноль видимых задач полноты не доказывает. [источник 1](live/CRON_PANEL-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/background/QA741-BACKGROUND-EVIDENCE.json) |
| Почтовый кандидат: 9/9 | **PASS** | Одноразовая WSL, PHP8.3.6 CLI; **20:01:55 МСК** | Две доставки, семь отказов до транспорта, cleanup PASS; неизменный callback подтверждён. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/mail/evidence/run-47545143550/QA741-MAIL-RESULT.json) |
| Штатные HTTP-входы клиента и сотрудника | **PASS** | QA74-3 Board sandbox, PHP8.3.6 CGI; **21:49:00–21:49:31 МСК** | Реальные send/check и password/code; две SMTP-доставки в закрытый RAM-only sink, без внедрения авторизованных сессий. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/board/001/QA743-BOARD-RESULT.json) |
| Почта клиента и сотрудника на цели | **BLOCKED** | TARGET_WEB → MTA/RECEIVER; **22:11:25 + QA74 source МСК** | Для обеих ролей effective callback/allowlist/receiver и запрет внешних ветвей не установлены. Прежний source callback вызывает mail() и не поддерживает staff_login; выбор нового кандидата на цели не доказан. [источник 1](live/MAIL_PANEL-READONLY.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/mail/QA74-LIVE-MAIL-CAPTURE.json) |
| Восстановление 6/6 | **PASS** | QA74-2 WSL, PHP8.3.6/MySQL8.0.46; **20:49:26–20:50:11 МСК** | Четыре точных входа, Board15DDL + синтетический SQL/media snapshot, Shop27DDL; восстановленные карточка и фото одного ID вернули 200 и точный хеш. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/evidence/run-47549801147/QA742-RESTORE-RESULT.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/evidence/run-47549801147/QA742-EXECUTOR-RESULT.json) |
| Доска: сквозная HTTP-цепочка 8/8 | **PASS** | Отдельная QA74-3 VM/WSL; **21:49:00–21:49:31 МСК** | 20 HTTP: автор→черновик→фото→pending→staff→approve→active. ID1; 404/404→200/200; связанные counts1/1/1/1/1. Публичный WebP сверён. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/board/001/QA743-BOARD-RESULT.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/board/001/QA743-BOARD-EXECUTOR.json) |
| Магазин П55/П59: HTTP-цепочка 8/8 | **PASS** | Другая QA74-3 VM/WSL; **21:51:21–21:51:52 МСК** | 8 HTTP; два CGI пересеклись на120.2105мс, ответы200/409. Один заказ/позиция/reserve-row на2ед.; номер и new совпали. Сессии синтетические, on_receipt без провайдера. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/shop/002/QA743-SHOP-RESULT.json) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/shop/002/QA743-SHOP-EXECUTOR.json) |
| Откат четырёх файлов QA72 | **PASS** | Локальная Linux-фикстура; **05.12; per-case время не записано МСК** | 6/6 file-transaction cases, включая прерывания1/2/3 и отказы по pins/order. Before/after байты восьми членов заново сверены; исполнитель на Timeweb не проверялся. [источник 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/VikSale-QA72-Native-Route-UI-Test-Candidate.zip) · [источник 2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/QA742-CANDIDATE-PINS.json) |
| Полный комплект применения и отката цели | **BLOCKED** | TARGET_RELEASE / BEFORE_STATE; **22:10:30 + опубликованные входы МСК** | Нет единого target-path allowlist, fresh before-state и обратных шагов для всех новых mail/HTTP/DB изменений. Restore6/6 и четырёхфайловый rollback этот объём не покрывают. [источник 1](live/BACKUP_PANEL-READONLY.json) · [источник 2](live/BACKUP_VISIBLE_DATES-READONLY.json) |
| Исполнение установки/почты/отката сейчас | **N/A** | Текущий read-only этап; **05.12, QA74-4 МСК** | Эти действия исключены заданием и не выполнялись. N/A относится только к исполнению сейчас, а не к готовности или отмене BLOCKED. [источник 1](READ-ONLY-ACTIONS.json) |
| Доступный реестр резервных копий | **PASS** | Панель backup аккаунта; **22:10:30–22:10:54 МСК** | Надпись «26 копий» наблюдалась. Целевая before-state копия/состав/хеш не подтверждены; даты не распознаны проекцией, их отсутствие не утверждается. [источник 1](live/BACKUP_PANEL-READONLY.json) · [источник 2](live/BACKUP_VISIBLE_DATES-READONLY.json) |

Полная машинная матрица с обоснованиями, всеми ссылками и разделением клиентской/служебной почты: [READINESS-MATRIX.json](READINESS-MATRIX.json). Первые остановки Shop001, парсеров и захвата QA74-1 остаются в прежних неизменных пакетах; успешные позднейшие наблюдения не переименовывают эти остановки в PASS.

## Шесть обязательных условий для снятия HOLD

### Фактический web-PHP цели — BLOCKED

**Точка остановки:** Перед запросом site-specific runtime metadata: в Sites получена лишь выбранная версия 8.4. Изученный handler capabilities имеет ensure/migrate/chmod/GC до полезного чтения; такой вызов не выполнен.

**Недостающий факт:** PHP_VERSION, PHP_SAPI, нужные модули и связь vhost→pool/worker identity именно тестовой Доски и выбранного Магазина.

**Точная проверка и минимальный безопасный шаг:** В существующем штатном site-specific источнике сверить target host с реально исполняемым PHP и worker/pool; сохранить только версии, модули и обезличенные equality/scope labels. Открыть доступный read-only источник этих site-specific метаданных или его уже существующую квитанцию. В просмотренных страницах такой источник не установлен; если его нет в доступном наборе прав, зафиксировать требуемый read-only доступ. Новый PHP-файл/endpoint сейчас не создавать.

**Измеримый критерий закрытия:** Для каждого выбранного web entrypoint есть датированная связь с PHP_VERSION/SAPI/modules/identity; профиль сопоставлен с принятым PHP8.3.6 без подмены CLI/provider сведениями.

### Привязки и границы прав web-Доски — BLOCKED

**Точка остановки:** После прежней static/CLI metadata-проверки. Текущий список БД не связывает web-роли с SQL identity и полной областью прав.

**Недостающий факт:** Effective bindings public/client/security_writer/staff/placement и полная прямая/ролевая/definer область именно тестовых учёток.

**Точная проверка и минимальный безопасный шаг:** Сверить web-role→SQL identity/schema equality, own grants, active/applicable roles, grant option, partial_revokes и callable definer scope из подтверждённого test context. Получить scoped metadata подтверждённых тестовых учёток через уже разрешённое чтение. Отдельно разобрать имеющуюся wildcard-маску против разрешённой тестовой границы; не проверять доступ к рабочим схемам. Исправление grants, если оно потребуется, вынести в отдельное решение.

**Измеримый критерий закрытия:** Известна identity каждой нужной роли и явно доказан допустимый тестовый scope, включая шаблоны и транзитивные права; ни одна рабочая БД не использовалась для проверки.

### Привязки и права выбранного Магазина — BLOCKED

**Точка остановки:** После panel/source/static input. Native Shop имеет отдельный корень/код и отличающиеся schema+principal; P55/P59 песочницы не устанавливают эту привязку.

**Недостающий факт:** Выбранная реализация магазина, её target/document-root mapping, актуальная цепочка settings/factory и собственные test SQL identity/grants.

**Точная проверка и минимальный безопасный шаг:** Сопоставить закреплённый P55/P59-компонент либо отдельный native Shop с однозначным target manifest; затем проверить только metadata его подтверждённой тестовой учётки. Зафиксировать выбор реализации и разрешённые source pins в target deployment manifest; получить независимое подтверждение тестового назначения schema/principal из существующих метаданных. До этого неизвестный settings loader не исполнять и PDO не открывать.

**Измеримый критерий закрытия:** Нет смешения трёх контекстов — статического /shop/ Доски, отдельного native Shop и P55/P59-компонента; права выбранного test account подтверждены отдельно от Доски.

### Полный реестр фоновых consumers — BLOCKED

**Точка остановки:** После видимого Cron0, прежнего current-EUID snapshot и трёх выключенных maintenance gates.

**Недостающий факт:** Полный реестр scheduled/service/queue/manual/push consumers с явными границами полноты и их PHP/root/DB/mail environment bindings.

**Точная проверка и минимальный безопасный шаг:** Прочитать существующий реестр по каждому классу; enabled/active, trigger, target root, runtime profile, test DB role и mail route — без args/env/секретов. Предоставить уже существующую read-only registry view или сохранённый реестр с указанным охватом. GET /tasks допустим лишь у заранее идентифицированного работающего экземпляра; запускать queue bootstrap для осмотра нельзя.

**Измеримый критерий закрытия:** Каждый класс охвачен авторитетным источником либо доказанно неприменим; для каждого включённого consumer задан изолированный тестовый контекст.

### Почта клиента и сотрудника на цели — BLOCKED

**Точка остановки:** До любого отправления и до выбора нового callback. UI Почта не установил связь native web→MTA/receiver.

**Недостающий факт:** Для customer_login и staff_login отдельно: effective callback, непересекающиеся test allowlists, закрытый receiver и ограничения всех внешних fallback/relay/queue ветвей.

**Точная проверка и минимальный безопасный шаг:** Сверить текущий web callback/policy selector и downstream route с существующей конфигурационной метаинформацией, выводя только назначение, equality, enabled/deny и scope labels. Получить read-only metadata текущей политики и приёмника; не отправлять проверочные коды. Если нужен выбор кандидата QA741 или изменение доставки, это отдельное последующее решение владельца, а не действие QA744.

**Измеримый критерий закрытия:** Для обеих ролей подтверждена безопасная тестовая маршрутизация и запрет внешней доставки; callback/policy привязаны к выбранному кандидату и целевому vhost.

### Полный комплект применения и отката цели — BLOCKED

**Точка остановки:** После сверки точных архивов и старого четырёхфайлового rollback. Единого выбранного target deployment manifest и покрытия откатом всех новых изменений нет.

**Недостающий факт:** Target-specific allowlist изменений, fresh before hashes/metadata, закрытая согласованная копия затрагиваемых объектов, обратные действия для каждого файла/DDL/media/policy и критерии контроля OPcache/mixed-version окна.

**Точная проверка и минимальный безопасный шаг:** Сопоставить каждый accepted source SHA с целевым путём/действием и paired before/after pin; прочитать metadata уже существующей target backup-квитанции и доказать component coverage без выгрузки рабочих таблиц. Подготовить TARGET-DEPLOYMENT-MANIFEST с выбором Shop/маршрутов и перечнем изменений, затем выполнить разрешённое чтение before-state/существующих backup metadata. Создание новой копии, пробная замена, DDL и rehearsal на Timeweb требуют отдельного решения и сейчас не выполняются.

**Измеримый критерий закрытия:** 100% планируемых изменений имеют точный вход, before/after state и обратный шаг; backup scope/hash/доступность подтверждены; расписаны проверки неизменности незатронутых объектов и согласованного восстановления.

## Точные входы и предел отката

Независимо проверены **413/413 опубликованных файлов**: QA74-1 —80, QA74-2 —237, QA74-3 —96; расхождений0. Восемь ключевых архивов и callback закреплены ниже. Полный состав по файлам, before/after pins и источникам находится в [реестре входов и отката](EXACT-INPUTS-AND-ROLLBACK-SCOPE.json) и [независимой проверке опубликованных байтов](independent/PUBLISHED-BYTE-VERIFICATION.json).

| Архив | Байты | SHA-256 |
|---|---:|---|
| [VikSale-QA72-Native-Route-UI-Test-Candidate.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/VikSale-QA72-Native-Route-UI-Test-Candidate.zip) | 99336 | `27102a8ae34f455a88ec4ff579dc2998d6b6492ec3be46c7440775e5c5b7b7fb` |
| [qa73-native-account-input.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-native-account-input.zip) | 1384375 | `b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1` |
| [qa73-board-input-003.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-board-input-003.zip) | 1325553 | `164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48` |
| [qa73-commerce-concurrency-input-002.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-commerce-concurrency-input-002.zip) | 1362514 | `7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6` |
| [qa741-mail-input.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa741-mail-input.zip) | 21355 | `409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81` |
| [qa742-restore-harness-input.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/restore/qa742-restore-harness-input.zip) | 22896 | `b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4` |
| [qa743-board-input.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/board/qa743-board-input.zip) | 37143 | `248f43c9ecaa240aca0308927924f329b4cfdce320824f1667b2f5db517e2abc` |
| [qa743-shop-input-002.zip](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/shop/qa743-shop-input-002.zip) | 26131 | `2bfd9108b1f56b49b5257bf784ec88c7bb2bb831a40b85184a186a5475399f68` |

Неизменный `ClosedTestLoginMail.php`: `36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4`. Новые HTTP attachments — отдельные тестовые входы, не утверждённые target-конфиги. Контактный `js/vs-suggest.min.js` доступен по [точному разрешённому указателю](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/shop/AUTHORIZED-FRONTEND-SOURCE.json); файл и встроенные контакты не перепубликовывались. ZIP с11 frontend-файлами не считается полным12-файловым комплектом.

Старый QA72 откат охватывает `public_html/lib/ClientPage.php`, `public_html/client-entry.php`, `config/source-pins.json`, `public_html/.htaccess`. В фикстуре применение идёт в этом порядке, откат — в обратном. Новые mail policy/receiver bindings, подключения HTTP и возможные DB изменения в этот четырёхфайловый механизм не входят. Восстановление6/6 подтверждает импорт подготовленного синтетического состояния и связь фото/карточки; оно не является откатом выполненной установки.

Поэтому сейчас не выпускается исполняемый порядок применения на Timeweb. Для отдельного решения владельца сначала нужен единый `TARGET-DEPLOYMENT-MANIFEST`: выбранный Shop, target/source mapping, полный allowlist, точные before/after pins, зависимости, scope существующей закрытой копии и обратный шаг для каждого изменения. [HOLD-REQUIRED-EVIDENCE.json](HOLD-REQUIRED-EVIDENCE.json) задаёт измеримые условия. После их закрытия можно подготовить порядок применения/отката и контрольные проверки именно выбранного комплекта; настоящая запись и проверка целевых сценариев остаются предметом отдельного решения.

## Независимая сверка и безопасность

Субагент `qa744_independent` отдельно проверил опубликованные источники и свежие UI-квитанции: [baseline review](independent/BASELINE-INDEPENDENT-REVIEW.json), [live review](independent/LIVE-READONLY-INDEPENDENT-REVIEW.json), [финальная сверка](independent/FINAL-INDEPENDENT-REVIEW.json). Совпадение хешей и существующие PASS не расширены до Timeweb. Даты backup, не распознанные проекцией, и отсутствующие в DOM надписи не интерпретируются как отсутствие самих копий или механизмов доставки.

На Timeweb выполнено только штатное чтение страниц Sites/MySQL/Crontab/backup/mailman через существующий подключённый браузер. Не выполнялись обращения к прикладным handler-ам, SSH-команды, новые SQL-соединения, установки, file/DB/settings writes, чтение рабочих строк, отправка писем, создание/скачивание/восстановление backup, реальные оплаты или переключение доменов. Ни один старый прогон не запущен повторно. [Журнал действий чтения](READ-ONLY-ACTIONS.json).

**Итог для владельца: HOLD; установка не допускается этим отчётом.** Ближайшая работа — получить шесть конкретных недостающих доказательств и зафиксировать полный target-specific комплект с покрытием откатом. Запросить ключи в чат или отправлять обращения третьим лицам для этого этапа не требуется.
