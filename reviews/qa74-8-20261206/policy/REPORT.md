# QA74-8 · Направление 5 · Исходная политика П59 с нового устройства

**Сверка происхождения и закреплённых квитанций — PASS. Исходная device-policy и её браузерная приёмка — BLOCKED.** В QA74-8 выполнена только документальная проверка; политика, схема, роли, SQL и почтовый приёмник не изменены. Время проверки: **2026-12-06T00:54:39.168339+03:00 МСК**.

## Основа и способ проверки

Основа — [QA74-7@2bf5173aaf7e](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/QA74-7-REPORT.md). Через GitHub повторно прочитаны восемь конкретных опубликованных файлов; SHA-256 и Git blob совпали с локальными. Подтверждённый поиск по 63 SQL-файлам не повторялся. Дополнительно проверены байты трёх native PHP, старого DDL и звеньев цепочки происхождения в существующих архивах. Полная квитанция — [RECEIPT-VERIFICATION.json](RECEIPT-VERIFICATION.json), исходное чтение GitHub — [REMOTE-READBACK.json](REMOTE-READBACK.json).

Цепочка: QA65 outer `41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0` → assembly `a00364426708771ae339fdc7fac535e6327981eaad6ea138ce27e299568dae03` → QA33 ZIP `d50084e1d29b1a1a85c1edb7f58bd418b5ac111801e25f0375470a23fdada221` → contracts `7c9cf3759838409cddace6c2ae2caca3164b3a91e7b684115d58fa73075e05f2` → `Garik1974/COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`. Full136 имеет SHA-256 `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7`. Native auth-файлы совпали с QA74-7 candidate tree `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`. [Все исходные pins](SOURCE-PINS.json).

| Родной файл | SHA-256 |
|---|---|
| `api/v7/admin-login.php` | `95695ef6e8a4d90d06272e0ab812962d65b172a54ec68e398a9c5fb3673abb02` |
| `lib/dash/VsAdminGuard.php` | `117fa19e601dec6baa11cd6b8270ba008217dc2bf25d4d9b3dfa03ec5ad4cf6b` |
| `lib/dash/VsDashAccess.php` | `4ea9e43cf979426e64b31873b3dc0d35a45161e2c84b0982c2335e1543b11b18` |

## Точный native контракт

При `setup_mode=0`, включённом исходном `sec_dev_code=1`, обычной роли сотрудника и новом устройстве `admin-login.php` сначала проверяет пароль, состояние учётки и `vsagLoginChecks` с пропуском. Затем `vsagDeviceCodeNeeded` проверяет cookie и `vs_dash_devices`, создаёт настоящий код и сохраняет его через `vsagCodeStore(id, 'device', code)`. Запись происходит **до отправки**.

Отправка идёт `vsagDeviceCodeNeeded → vsagDeliver('owner') → vsdMailSystem → vsMailSystem`, native kind — `login_code`. Адресат берётся из основной `email_owner`; дежурный адрес не добавляется. Канал задаёт `sec_ch_owner`. Native реализация поддерживает SMS и fallback; для будущего изолированного теста нужны отдельные проверенные закрытые входы. Текущие настройки ради проверки не менялись.

После отправки native pending имеет `dev=1`. `action=code` проверяет `scope=device`, удаляет использованный код и выдаёт штатную сессию. `vsdlFinish` вызывает `vsdDeviceSeen` после успешного входа. **Код Владельца заменяет собственный login OTP сотрудника в этой ветке**; пароль, роль и пропуск сохраняются. Подготовленные сессии, доверенные устройства или коды не допустимы. Источник и границы прежней проверки: [device/REPORT.md](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/device/REPORT.md), [независимая cross-review](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/independent/DEVICE-HOSTING-CROSS-REVIEW.json).

## Что отсутствует

Старый native DDL `vs_dash_login_codes.sql` имеет SHA-256 `14d6c99ccc37062223ac9b9ccb4953cacd379e9984769df87f1590cd102e021c` и `scope` из пяти значений: `admin`, `journal`, `accounting`, `login`, `confirm`. Значение `device` отсутствует. Подтверждённые receipts охватывают пять разрешённых архивов, 63 SQL-файла точного origin в семи названных разделах и два документа П59. В этом покрытии исполняемая исходная migration не найдена. Вывод не распространяется на все исторические репозитории или неизвестные архивы. [Исходная ограниченная опись поиска](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/device/ORIGIN-SEARCH.json).

| Недостающий вход | Статус | Требование |
|---|---|---|
| ND-01_NATIVE_DEVICE_SCOPE_MIGRATION | BLOCKED | Authorized original executable CREATE/ALTER migration for vs_dash_login_codes.scope supporting literal device, compatible with exact native Guard/Access. |
| ND-02_ORIGINAL_POLICY_AND_OWNER_CHANNEL_INPUTS | BLOCKED | Exact source-supported policy/channel fixture inputs for a separate original-device test; secret recipient remains a private synthetic reference. |
| ND-03_NATIVE_OWNER_CODE_LOCAL_BINDING | BLOCKED | Independently reviewed, purpose-specific local owner-code delivery contract and its effective preflight receipt. |
| ND-04_ORIGINAL_DEVICE_BROWSER_RECEIPT | BLOCKED | A separate native browser receipt for the original owner-device branch after source and sender prerequisites are supplied and execution is allowed. |

Русскоязычные критерии в этой записке дополнены точными машинными полями [MISSING-INPUTS.json](MISSING-INPUTS.json). Для migration требуются оригинальные repository/path/commit/SHA и совместимость со старой схемой: прежние scope, ключ `(admin_id,scope)`, поля hash/TTL/tries/block/sent. Новая синтетическая DDL не доказывает исходное происхождение. Исторический проект `device-policy-fixture.sql` из QA74-7 не превращён в вход QA74-8 и не исполнялся.

Текущий test adapter требует `vsdCodeSend` для staff `login_code`. Owner-device вызывает другой native путь, поэтому простое знание адресата не закрывает доставку. Нужна отдельно проверенная purpose/caller binding с точным синтетическим адресатом и отказами до транспорта. `vsagLoginAlert` тоже может использовать kind `login_code`, однако не является OTP: смешивать эти сообщения нельзя. Receiver и adapter в QA74-8 остаются неизменными. [Прежний подготовленный, но не исполненный контракт](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/device/MAIL-PREFLIGHT-CONTRACT.json).

Смежная находка `users.email_verified_at` остаётся условным закомментированным рецептом П47, SHA-256 `c83e1c867de19c355dd5555db083f6227cd63e58ae2a26dc0704dc1e649132ca`. Она поддерживает тип `DATETIME NULL` после проверки наличия поля; исполняемая исходная migration и схема Timeweb этим не подтверждены. Этот рецепт не заменяет migration `scope=device`.

## Сохранение подтверждённого заказа и ограничение среды

[QA747003](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/evidence/003/QA747-EXECUTOR-RESULT.json) остаётся неизменным историческим PASS выбранной цепочки: `VS-261205-19058`, `new`, `on_receipt`; raw SHA-256 `e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9`. Он измерял прежнюю явную staff-policy: пароль и собственный OTP, без owner-device challenge. Его успех не повышает исходную device-policy до PASS.

Первичка подтверждает удаление owned WSL/private tree. Прежняя установка зависимостей QA74-7 не даёт разрешения повторить её: новый запрет **без установок** сохраняется. В этом направлении не выполнялись package managers, импорт или запуск новой среды, приложение, БД, браузер либо Actions. Доступность уже подготовленных инструментов отдельно проверяет координатор чтением capabilities; отсутствие нужного инструмента означает BLOCKED, без автоматической установки.

Изменений на Timeweb, внешних писем, платежей и deployment нет. Реальные контакты, OTP, пароли, cookies, session values и исходные конфигурационные значения в новые документы не перенесены.

## Строка матрицы

| Проверка | Итог |
|---|---|
| Восемь опубликованных baseline-файлов, источник и lineage | PASS |
| Повторное использование подтверждённых receipts без нового полного поиска | PASS |
| Точный список migration/sender/policy/browser входов | PASS — список подготовлен |
| Исходная executable migration и owner-device браузерный сценарий | BLOCKED |
| Применение policy/schema/SQL/receiver изменений | Не выполнялось |
| Установки и выполнение тестовой среды | Не выполнялись |
| QA747003 заказ | Исторический PASS, первичка неизменна |
| Timeweb | HOLD |
