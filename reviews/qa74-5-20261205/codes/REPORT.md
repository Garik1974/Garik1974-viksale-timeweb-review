# QA74-5 · Коды входа клиента и сотрудника

**BLOCKED; HOLD сохраняется.** Проверка исходников завершена 2026-12-05T19:44:17.504942+00:00. Новых запусков приложения, отправлений, подключений к БД и обращений к Timeweb в этой ветке нет. Root отдельно прочитал настройки двух vhost; это учтено только как метаданные панели.

## Что зачтено

| Условие | Среда и время UTC 05.12.2026 | Результат и доказательство |
|---|---|---|
| Разрешённый клиент, разрешённый сотрудник, семь отказов до транспорта | QA741, PHP8.3.6 CLI, 17:01:55.120122 | **PASS 9/9**; два принятых сообщения, ноль ошибок протокола. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/mail/evidence/run-47545143550/QA741-MAIL-RESULT.json) |
| Штатный вход клиента по коду | QA743 Board, PHP8.3.6 CGI / MySQL8.0.46, 18:49:00.613522–18:49:31.898849 | **PASS** в общей Board-цепочке8/8: send/check/account, код из реального локального SMTP, без injection сеанса. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/board/001/QA743-BOARD-RESULT.json) |
| Штатный вход сотрудника | Та же отдельная Board-песочница | **PASS**: moderator, пароль затем OTP, далее модерация. Иные роли и P59 этим не подтверждены. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/board/001/QA743-BOARD-RESULT.json) |
| Заказ/админка П55/П59 | QA743 Shop, отдельная песочница, 18:51:21.005193–18:51:52.518580 | **PASS 8/8** остаётся в прежнем объёме. Использованы seeded sessions; SMTP listener не запускался. Это не приёмка OTP. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/shop/002/QA743-SHOP-RESULT.json) |

Суммарные результаты не повторялись. Полная матрица с отдельными условиями, датами, ссылками и ближайшим шагом — [MAIL-ROUTE-MATRIX.json](MAIL-ROUTE-MATRIX.json).

## Доска: две отдельные цепочки

Клиент: `POST /account/api/enter/send` → `customer-dispatch.php` → `client-entry.php` / `customer-bootstrap.php` → `NativeOtp::vseMailCodeSend` → `ClientRuntime::vseMailSend` → `vsFullBoardMail(customer_login)` → выбранная `mail.send Closure`.

Сотрудник: `POST /admin2/api/login?action=password|resend` → `staff-dispatch.php` → `api/v7/admin-login.php` → `VsDashAccess::vsdCodeSend(login)` → `vsdMailSystem` / `vsMailSystem` → `vsFullBoardMail(staff_login)` → выбранная Closure. У source есть условный chief branch; принятый HTTP сценарий — moderator. [Карта точных callers](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/mail/evidence/QA741-NATIVE-CALLER-MAPPING.json).

В принятой песочнице test-loader SHA-256 `529ac33a43193c801e8a34aa8ce42f041d6a425e24c5ec85470de5fd808a3404` выбирал QA741 callback SHA-256 `36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4`. Он требует точный Board-origin, явный test-only режим, корректную включённую политику, две непересекающиеся синтетические allowlist, локальный приёмник и аутентификацию. Проверки выполняются до открытия socket. Транспорт привязан к literal IPv4 loopback; PHP mail/sendmail, очередь и fallback отсутствуют. Само наличие callable Closure или `FullBoardMailReady()` этого набора условий не доказывает. [Кандидат](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/mail/input/candidate/private/test-mail/ClosedTestLoginMail.php); [HTTP attachment](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/board/input/attachment/full-board.php).

**На Timeweb этот выбор не доказан.** Прежнее чтение 15:59:39.939097 UTC установило лишь исходный customer-only callback: PHP `mail()`, без собственного test allowlist, `staff_login` не поддерживается. Effective customer/staff callback, MTA и receiver неизвестны. Текущий статус не следует усиливать до утверждения, что открытая внешняя доставка фактически выполнялась: обработчики не вызывались. [Безопасная source-квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/mail/QA74-LIVE-MAIL-CAPTURE.json).

## Новый вывод для выбранного П55/П59

Рабочий выбор Shop — П55/П59 на отдельном тестовом vhost; нынешний native Shop на этом vhost содержит другой tree. Это проект привязки, не выполненная установка. [Рабочий выбор](../shop/WORKING-DECISION.json).

Чтение точного commerce-архива выявило важную зависимость:

| Назначение | Путь в закреплённых исходниках | Пробел |
|---|---|---|
| Клиент П55 | `POST /api/v7/auth/enter/send` → native index → lk-enter → VsPublicAuthAdapter → `vseMailCodeSend` / `vsaoNativeMailCodeSend` → `vseMailSend` → `vsMailSystem(kind=auth_code)` | Нет подтверждённого test-only binding этого стека |
| Сотрудник П59 | Native admin-login → `vsdCodeSend` → `vsdMailSystem` → `vsMailSystem(kind=login_code)` | Требуется закрепить URI с учётом isolation/bridge guard и закрыть все ветви доставки |
| Общий почтовый модуль | SMTP интеграция через PHPMailer либо встроенный SMTP; при отсутствии/ошибке — PHP `mail()` | Собственный закрытый test allowlist не установлен этим source |
| Дополнительные ветви | Module-missing fallback, chief mail/SMS, уведомления о входе | Нельзя считать каждый вызов shared staff sender обычным OTP; требуется явный охват либо выключенное состояние |

Здесь важен порядок include: `VsPublicAuthAdapter.php` загружается раньше `lk-enter-lib.php`, поэтому штатное определение customer sender идёт к `vsMailSystem`; ветка `vslpMail/sendMail` из fallback-определения не является выбранной в этой нормальной последовательности. Это статический вывод по точным байтам, а не наблюдение текущего runtime. [Архив](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-commerce-concurrency-input-002.zip); [проверенные члены и наблюдения](SOURCE-OBSERVATIONS.json).

**Простое переименование QA741 callback не подходит.** У него purpose первым аргументом, точный Board-origin и `vsFullBoardConfig`; у П55 `vsMailSystem(recipient, subject, text, options)` и другой config stack. Native kinds `auth_code/login_code` также надо сопоставить явно; alerts и SMS должны оставаться закрытыми. Изменённый Shop adapter потребует собственного hash и проверки только нового, ранее не принятого scope. Старые Board9/9 и Board8/8 сохраняют PASS для прежних файлов.

## Точный шаг остановки и минимальное продолжение

Для Доски остановка — до запроса обработчика или отправления, на недоказанном выборе web callback/policy и downstream MTA. Минимальный шаг — уже существующая датированная квитанция провайдера с привязкой `vhost → pool/root → entry/loader → callback/policy → receiver` отдельно для клиента и сотрудника. Нужны безопасные metadata: equality с закреплёнными хешами, purpose, число и digest объявленного синтетического allowlist, disjoint=true, receiver closed/authenticated, внешние relay/forward/queue/fallback disabled либо отсутствуют в полном объявленном scope.

Для П55/П59 сначала требуется конкретный opt-in test mail/auth binding, его purpose map и хеши. Затем — только новые uncovered HTTP code сценарии в согласованной одноразовой песочнице. Реальную Timeweb доставку этим проектом не разрешаем и не проверяем.

Root наблюдал 19:37:38.748 UTC для Board и 19:38:14.483 UTC для Shop выбранный PHP8.4(+ionCube) и включённую опцию изоляции сайта. Это не доказательство закрытого SMTP, прав приёмника или запрета внешней отправки. [Новая квитанция](../live/SITE-PHP-SETTINGS-READONLY.json).

[Точный запрос провайдеру](PROVIDER-QUESTIONS-DRAFT.md) подготовлен как **DRAFT_NOT_SENT**. Сообщения, адреса, коды и хеши коротких OTP не сохранялись. У accepted песочниц kernel-level egress denial не заявлен; доказаны literal-loopback транспорт и закрытая реализация sink в их собственном контексте.
