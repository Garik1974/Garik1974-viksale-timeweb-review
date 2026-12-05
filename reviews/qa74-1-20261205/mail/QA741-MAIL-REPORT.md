# QA74-1 · Клиентская и служебная почта в закрытой песочнице

## Результат

**PASS — новый test-only callback прошёл фактическую приёмку в одноразовом PHP/runtime.** Клиентское и служебное сообщения отдельно прошли неизменённый native gateway и реальный SMTP в закрытый локальный приёмник. Во всех семи отрицательных случаях транспорт не вызывался. Всего **9/9 PASS**, одна попытка, повторов нет.

Запуск [47545143550](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47545143550) выполнен **5 декабря 2026 года, 19:59:43–20:02:09 МСК**; сама PHP-приёмка началась в **20:01:55 МСК**. Неизменяемый result commit — `3d848433f398672e456263b7a2fdad2eb894d2e1`. [Первичная квитанция приёмки](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/3d848433f398672e456263b7a2fdad2eb894d2e1/persistent-results/47545143550/tasks/qa741-mail-20261205-001/artifacts/QA741-MAIL-RESULT.json), [машинный итог ветки](QA741-MAIL-FINAL.json).

**Timeweb остаётся BLOCKED:** кандидат туда не установлен, выбор нового callback эффективным web-loader и наличие закрытого приёмника на площадке этим тестом не подтверждаются.

База продолжения: `4cb96d75e0dc90d7562f4c029a70a1990abd3584`. Исходный `CustomerLoginMail.php` и native gateway не изменяются. На Timeweb обращений, установок, записи файлов/БД и отправки нет.

## Изменение

Новый opt-in модуль `candidate/private/test-mail/ClosedTestLoginMail.php` возвращает `Closure` с точной сигнатурой штатного шлюза. Он поддерживает отдельно `customer_login` и `staff_login`; для каждого назначения требуется собственный непустой список синтетических получателей. Пересечение списков и неизвестное назначение запрещены.

Для работы необходимы одновременно целевой тестовый `board_origin`, явные `mail.test_only=true`, включённая политика правильной версии, literal host `127.0.0.1`, допустимый локальный порт и одноразовый токен. Все эти условия, адресат и содержимое проверяются до обращения к транспорту. Пример конфигурации выключен и не содержит порта, токена или разрешённых получателей.

Модуль соединяется только с literal IPv4 loopback, а затем передаёт настоящее SMTP-сообщение закрытому приёмнику. В модуле отсутствуют PHP `mail()`, sendmail, выбираемый адрес SMTP-сервера, внешняя пересылка, очередь повтора и fallback. Текст и тема передаются в MIME UTF-8/base64; содержимое OTP не попадает в отчёт.

Патч добавляет отдельные файлы и не устанавливает их: [QA741-TEST-MAIL-CANDIDATE.patch](QA741-TEST-MAIL-CANDIDATE.patch).

## Исполняемый сценарий

Тест загружает весь точный `FullBoardEnvironment.php` вместе с его минимальными неизменными зависимостями. Исходный SHA256 gateway — `d73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6`. Полные login/OTP-generation/DB-сценарии QA73 не повторяются.

### Штатные вызывающие цепочки и граница теста

Статически проверены десять файлов с полным совпадением SHA/размеров APP-MANIFEST. [Карта вызывающих функций и пины](evidence/QA741-NATIVE-CALLER-MAPPING.json).

| Назначение | Штатная цепочка проверенных исходников | Начало QA74-1 runtime теста |
|---|---|---|
| Клиент | `POST /account/api/enter/send` → `customer-dispatch.php` → `client-entry.php` и `customer-bootstrap.php` → `NativeOtp.php: vseMailCodeSend()` → `ClientRuntime.php: vseMailSend()` → `vsFullBoardMail('customer_login', …)` | Последний вызов gateway, с синтетическим адресом и сообщением |
| Сотрудник | `POST /admin2/api/login?action=password` либо `resend` → `staff-dispatch.php` → `api/v7/admin-login.php` → `VsDashAccess.php: vsdCodeSend(..., 'login')` → `vsdMailSystem()` → `vsMailSystem()` → `vsFullBoardMail('staff_login', …)` | Последний вызов gateway, с синтетическим адресом и сообщением |

До gateway клиентская цепочка выполняет согласие, сессию, лимиты и работу с `vs_reg_codes`; служебная — проверку пароля/роли/сессии и работу с `vs_dash_login_codes`. QA74-1 эти действия не вызывает. В служебном source есть условный ранний вызов `vsagCodeSendChief` для owner/accountant, только если такая функция определена; сторонние дополнительные runtime-определения этой картой не охватываются. Штатный staff caller включает код и в тему письма; тест подаёт собственные корректные синтетические тему и тело на вход gateway, не исполняя этот конструктор.

Следовательно, результат проверяет два назначения gateway и реальную SMTP-передачу нового callback. **Полный клиентский или служебный HTTP login этим запуском не подтверждается.** Статическая карта также не заменяет эффективную привязку веб-маршрутов на Timeweb.

Для реального подключения effective test-loader должен явно выбрать новую `Closure` в `mail.send` и задать `mail.test_only` и полную `test_policy`; одного `FullBoardMailReady()` недостаточно для доказательства закрытого транспорта. В harness это делает временная синтетическая `config/full-board.php`. Приватный loader площадки не экспортировался и не патчился; новый deployed source pin и выбор callback на Timeweb остаются неподтверждёнными.

Для положительных случаев PHP вызывает настоящий socket. Независимый Python-приёмник считает TCP, AUTH, RCPT, DATA и приём сообщения, разбирает MIME и сравнивает назначение, получателя, тему и полное тело с приватным ожиданием в памяти. В отчёт идут boolean и счётчики; raw messages, OTP, токен и хеши коротких OTP не сохраняются.

| Случай | Фактический результат |
|---|---|
| Разрешённый customer recipient | **PASS** — по одному transport call, TCP, AUTH, RCPT, DATA и подтверждённой receipt |
| Разрешённый staff recipient | **PASS** — по одному transport call, TCP, AUTH, RCPT, DATA и подтверждённой receipt |
| Внешний к allowlist customer recipient | **PASS** — отказ; ноль transport calls и изменений счётчиков приёмника |
| Внешний к allowlist staff recipient | **PASS** — тот же отказ, независимо от клиентского назначения |
| Staff recipient в customer purpose | **PASS** — отказ до транспорта |
| CRLF в адресате | **PASS** — отказ до транспорта |
| Неизвестное назначение | **PASS** — отказ до транспорта |
| Выключенный test-only режим | **PASS** — отказ до транспорта |
| Отсутствующая политика | **PASS** — отказ до транспорта |

Счётчик вызова transport — PHP namespace spy, который после инкремента строго делегирует глобальной `stream_socket_client`; он не возвращает поддельный успех. Фактическую передачу независимо подтвердили TCP/SMTP-счётчики и разбор полученного сообщения. Получены ровно две receipt с соответствующими назначениями; все сравнения адресата, отправителя, MIME, UTF-8 темы и полного тела выполнены успешно. Во всех отказах нет новых receipt; все счётчики приёмника остались неизменными. Protocol errors — 0. Очереди доставки и spool у приёмника нет по реализации; системные очереди сторонних MTA не исследовались. [Полная первичка](evidence/run-47545143550/QA741-MAIL-RESULT.json).

## Среда и контракт запуска

Фактическая среда — предоставленная координатором отдельная одноразовая GitHub VM, Windows build **10.0.26100**, свежая WSL1 с проверенным rootfs, **PHP 8.3.6 CLI + mbstring**, Linux Python **3.12.3**, Windows Python **3.12.10**, kernel `4.4.0-26100-Microsoft`. Версия PHP теста не выдаётся за PHP 8.4 веб-площадки. SHA256 rootfs `2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934` проверен исполнителем. [Квитанция исполнителя](evidence/run-47545143550/QA741-EXECUTOR-RESULT.json).

```text
python3 -B /opt/viksale-qa741-mail/harness/run.py \
  --package-root /opt/viksale-qa741-mail \
  --artifact-dir <каталог-вне-input> \
  --isolation-mode DISPOSABLE_VM_LOOPBACK
```

Ключ `-B` сохраняет входной каталог без Python bytecode. Режим `DISPOSABLE_VM_LOOPBACK` явный: закрытый bind `127.0.0.1`, случайные порт и токен, отсутствие relay/forwarding/fallback. PHP `mail`, shell, HTTP URL wrappers и альтернативные сетевые функции выключены. **Kernel-level запрет egress не утверждается.** Основной output — `QA741-MAIL-RESULT.json`; stdout — только короткая сводка. Подтверждены оба уровня очистки: временная политика/входы удалены, listener закрыт; внешний WSL-wrapper завершил уничтожение одноразовой системы, `wsl_cleanup_ok=true`.

## Целостность и выполненные проверки

- [qa741-mail-input.zip](qa741-mail-input.zip): 21 355 байт, 11 файлов; SHA256 `409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81`.
- INPUT-MANIFEST SHA256: `97ef336f95b16c9dd9223bc008c9ec42ef0abb6d225b696a36a2d5c3787c9be2`.
- Кандидат SHA256: `36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4`.
- [Локальная чистая проверка](evidence/QA741-LOCAL-PURE-REVIEW.json): AST Python, MIME/base64/UTF-8 и пины PASS. PHP и сокет не запускались.
- [Независимый source review](evidence/QA741-INDEPENDENT-SOURCE-REVIEW.json): PASS_WITH_LIMITS, must-fix отсутствуют. Это чтение исходников, не runtime PASS.

### Целостность полученной первички

Все четыре полученных Git blobs проверены по байтам. Для трёх JSON публикация преобразовала CRLF в LF; обратное преобразование опубликованных LF в CRLF точно восстановило размер и SHA256 исходного PERSISTENCE_MANIFEST. Это нормализация окончаний строк, а не сравнение только разобранного JSON. [INTEGRITY.json](evidence/run-47545143550/INTEGRITY.json).

| Первичка | SHA256 опубликованных LF bytes | SHA256 исходных CRLF bytes из persistence |
|---|---|---|
| `QA741-MAIL-RESULT.json` | `fdcde1eed03ec44777323d6008ce7e03c1b7ab518c6da984b87e504b1067d575` | `6d1b6da1eddccf3f8d0056e6311a724d6a68a498a972f8527bdb6eeb18d61a9c` |
| `QA741-EXECUTOR-RESULT.json` | `bf9026b8cc5746ca826a653984fb0d18864ed5cd6a9742c1095432e70f7f08da` | `820a93fea34ca113cd738950462d1966c4b4e015a85c4706a6391cad24db2d13` |

## Оставшиеся условия для Timeweb

Успешный тест не подтверждает установку кандидата, его выбор эффективным web-loader, web SAPI, наличие закрытого приёмника на Timeweb, scope фоновых потребителей или реальные права БД. Исходная customer-only почта площадки этим пакетом не меняется. Нужны прежние обезличенные binding/runtime/receiver доказательства и отдельное разрешённое действие после допуска тестовой среды. Проверка не создаёт права на установку или пробное письмо на Timeweb.
