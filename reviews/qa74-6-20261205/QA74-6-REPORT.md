# QA74-6 · Штатный браузерный вход П55/П59

**Песочница: клиент — PASS в 001; сотрудник с явно выбранной политикой «пароль + собственный OTP» — PASS в 002; связанный заказ — BLOCKED.** В 002 browser-критерий готовности П55 после клиентского кода остался BLOCKED, хотя native check и серверная сессия подтверждены. В исходном профиле с дополнительным кодом Владельцу при новом устройстве вход сотрудника остаётся **BLOCKED**. Два запуска не объединяются в один полностью успешный сценарий.

**Timeweb: HOLD сохраняется.** Обращений к Timeweb и входам действующих сайтов в QA74-6 нет. Установка, изменение внешних файлов/БД, реальные письма и платежи, переключение доменов не выполнялись. Вопросы провайдеру остаются DRAFT_NOT_SENT.

## Среда, время и первичка

Все времена ниже — **МСК, UTC+3, 05.12.2026**; JSON хранит также исходный UTC с долями секунды. Каждый запуск получил отдельную свежую Windows VM и собственный WSL1 с проверенным Ubuntu 24.04 rootfs. Windows version `10.0.26100`. Два browser context первоначально пусты; готовые PHP-сессии, cookies, storage state и trusted device не подставлялись.

| Запуск | Время МСК | Браузер | PHP/MySQL | Браузерные шаги |
|---|---|---|---|---|
| 001 · [47564008320](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47564008320) | 05.12.2026 23:12:41–23:15:12 | Chrome 158.0.8127.89; Playwright 1.65.3; Python Windows 3.12.10 | PHP 8.3.6 CLI / 8.3.6 `cgi-fcgi`; MySQL 8.0.46-0ubuntu0.24.04.5 | 8 PASS / 8 BLOCKED |
| 002 · [47564856531](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47564856531) | 05.12.2026 23:21:19–23:25:10 | Chrome 158.0.8127.89; Playwright 1.65.3; Python Windows 3.12.10 | PHP 8.3.6 CLI / 8.3.6 `cgi-fcgi`; MySQL 8.0.46-0ubuntu0.24.04.5 | 8 PASS / 8 BLOCKED |

Первичные безопасные квитанции: [001](evidence/001/QA746-EXECUTOR-RESULT.json), [002](evidence/002/QA746-EXECUTOR-RESULT.json). Происхождение, commit результатов, Git blob и SHA-256 подтверждены в [Actions receipt 001](evidence/001/ACTIONS-RECEIPT.json) и [002](evidence/002/ACTIONS-RECEIPT.json). Actions помечает эти процессы `failure`, потому что сценарии вернули функциональный BLOCKED; отдельные подтверждённые PASS сохраняются.

В каждом web-CGI preflight фактически загружены PDO, pdo_mysql, mbstring, ctype, json, session, hash, openssl, filter, fileinfo, iconv, sodium; sodium secretbox доступен. Это профиль песочницы, не версия web-PHP Timeweb. Исходных PHP-файлов проверено синтаксически 45. После прогонов совпали все **136/136** хешей native source.

## Результаты всех 16 шагов

Время в ячейке — завершение шага. «Не выполнялся» означает BLOCKED по предшествующей зависимости, а не полученный неуспешный ответ. Полные времена, факты, причины, минимальный следующий шаг, immutable primary URL и JSON pointer для **каждой строки** — [STEP-MATRIX.json](STEP-MATRIX.json). Таблица опирается на `/browser/steps` [001](evidence/001/QA746-EXECUTOR-RESULT.json) и [002](evidence/002/QA746-EXECUTOR-RESULT.json).

| Шаг | 001: default device policy | 002: собственный OTP сотрудника |
|---|---|---|
| Клиент: штатная форма | **PASS**, 23:14:58 | **PASS**, 23:24:26 |
| Клиент: закрытая почта до отправки | **PASS**, 23:14:58 | **PASS**, 23:24:26 |
| Клиент: запрос и доставка кода | **PASS**, 23:14:58 | **PASS**, 23:24:26 |
| Клиент: код, native session, переход в П55 | **PASS**, 23:15:00 | **BLOCKED**, 23:24:51 |
| П55: витрина после входа | **PASS**, 23:15:00 | **BLOCKED**, 23:24:51 |
| П55: товар и добавление в корзину | **PASS**, 23:15:02 | **BLOCKED**, 23:24:55 · не выполнялся |
| П55: корзина и quote | **BLOCKED**, 23:15:02 | **BLOCKED**, 23:24:55 · не выполнялся |
| П55: заказ с оплатой при получении | **BLOCKED**, 23:15:03 · не выполнялся | **BLOCKED**, 23:24:55 · не выполнялся |
| П55: подтверждение заказа | **BLOCKED**, 23:15:03 · не выполнялся | **BLOCKED**, 23:24:55 · не выполнялся |
| П55: номер и статус в списке заказов | **BLOCKED**, 23:15:03 · не выполнялся | **BLOCKED**, 23:24:55 · не выполнялся |
| Сотрудник: штатная форма | **PASS**, 23:15:02 | **PASS**, 23:24:52 |
| Сотрудник: закрытая почта до отправки | **PASS**, 23:15:02 | **PASS**, 23:24:52 |
| Сотрудник: пароль и собственный код | **BLOCKED**, 23:15:03 | **PASS**, 23:24:52 |
| Сотрудник: код и защищённая сессия | **BLOCKED**, 23:15:03 · не выполнялся | **PASS**, 23:24:54 |
| П59: штатный экран «Заказы» | **BLOCKED**, 23:15:03 | **PASS**, 23:24:54 |
| П55/П59: один номер и статус заказа | **BLOCKED**, 23:15:03 · не выполнялся | **BLOCKED**, 23:24:54 |

В 001 клиент использовал native `/login?back=/market/`, форму `vs-enter`, `auth/enter/send` и автоматическую отправку шестой цифры в `auth/enter/check`. Подтверждение входа — фактический переход `/market/` и `me.auth=true` в запросе самой витрины. Затем обычная кнопка native товара добавила одну единицу синтетического SKU 32055 через `cart-set`. Никаких скрытых тестовых POST или прямого вызова checkout вместо UI нет.

**В 002** check и документ `/market/` вернули HTTP 200; безопасный server observer дважды подтвердил `customer_authenticated=true`. Но браузер не увидел ожидаемый запрос самой витрины `/api/v7/shop/me` за 25 секунд, поэтому исходный шаг и зависимые UI-шаги остаются **BLOCKED**. `vs-shop.min.js` загружен с HTTP 200, но завершённый ответ `/js/vs-lk-core.min.js` в 002 отсутствует (в 001 их два). Source-порядок defer корректен; причина незавершившейся инициализации пока не установлена. Успех 001 не стирает эту неповторяемость. Минимальный следующий шаг — отдельная ограниченная диагностика загрузки/requestfailed для native core, storefront readiness/DOMContentLoaded и булевых VSL/VSS/root без повторения полного набора и без готовой сессии.

Сотрудник использовал `/admin2/login.php?back=/admin2/?s=shop_orders`, native `action=password` и `action=code`. Критерий входа — защищённый `/admin2/` HTTP 200 и реальный dashboard root; обычный экран заказов — `/admin2/?s=shop_orders`. Роль `moderator` разрешена закреплёнными меню и `VSDS_CAN.orders`; права не повышались. Фактический результат 002 указан в матрице и `/native/native_http/traces`; результат 001 не заменяется им.

## Почта: доказательство до обоих отправлений

В 001 CGI preflight завершён **05.12.2026 23:14:47 МСК**, до customer send и staff password. В 002 — **05.12.2026 23:24:16 МСК**, также до обоих действий. Для `auth_code` и `login_code` отдельно проверены разрешённый синтетический получатель, запрет адреса вне списка, запрет перекрёстного назначения и отказ до транспорта. На момент preflight receiver принял **0/0** сообщений; тестовые отказы не открыли внешнюю отправку.

Test-only `vsMailSystem(recipient, subject, text, options)` подключён через штатный guarded function binding. Native callers и их файлы проверяются по хешам и стеку вызовов. Реальный транспорт — **LOCAL_FIFO_RECEIVER**, по две FIFO 0600 в каталоге 0700 на запрос. Тип, владелец, inode и права проверяются PHP и Python; тела и OTP существуют только в pipe buffers/RAM. Это приёмка закрытого локального канала, не SMTP-интеграции.

`mail`, `mb_send_mail`, перечисленные socket/stream socket, cURL и функции внешних процессов отключены; URL fopen/include выключены, sendmail path закрыт. В receiver нет TCP/SMTP/DNS клиента, relay, forwarding, durable spool или fallback. Непредусмотренный notification caller отклоняется. Фактические native deliveries: **001 — 1 клиент / 0 сотрудник; 002 — 1 клиент / 1 сотрудник**. Ошибок протокола receiver: 0 / 0. Имена вызвавших native функций и safe mail events сохранены в первичке; адреса, тела, коды и хеши коротких OTP не сохранены.

Chrome использовал закрытый CONNECT proxy с единственным synthetic origin и фиксированным IPv4 loopback upstream. В 001/002 отклонено 17/16 чужих CONNECT; nonloopback forwarding — 0/0. Это доказательство конкретных PHP/mail/proxy ограничений; host-wide kernel firewall не заявлен.

## Почему заказ BLOCKED

В **001** обычная SPA-ссылка корзины привела к **`POST /api/v7/shop/quote → 404`**, `INDEX_ROUTE_NOT_FOUND`. В 002 до quote не дошли из-за ожидания frontend readiness. Native JS вызывает quote, но закреплённый `VsPublicBrowse.php` не маршрутизирует его к существующему `vssA_quote`. Gateway передаёт исходный URI в неизменённый index и не дополняет allowlist. Source audit также выявил отсутствующую привязку `GET checkout-info` и прямых cart/done страниц; они не выдаются за проверенный downstream runtime.

В обеих свежих БД после UI — **0 заказов, 0 позиций, 0 checkout, 0 зарезервированных единиц**. Номер заказа не создан; проверять совпадение П55/П59 по выдуманному или заранее подготовленному заказу не стали. Оплата при получении была выбранным тестовым условием, но фактическое оформление до неё не дошло.

**Следующий шаг:** отдельный закреплённый routing-кандидат для native `quote`/`checkout-info` с сохранением method/CSRF/Origin/auth guards; затем только затронутый браузерный COD-сценарий до одного номера и статуса П55/П59. Точные действия и критерии — [NEXT-STEPS.json](NEXT-STEPS.json). В QA74-6 application patch не создавался и не применялся.

## Два профиля сотрудника и границы схемы

**001:** наблюдался HTTP 500 на password до staff mail. По исходникам default `sec_dev_code=1` ведёт к дополнительному коду Владельцу для нового устройства и записи `scope=device`; импортированный exact ENUM `vs_dash_login_codes` не содержит `device`. Это **SOURCE_INFERENCE**, согласующийся с HTTP 500 и отсутствием mail call; измеренного SQLSTATE 001 нет. Даже после устранения этого DDL-расхождения потребуется отдельная закрытая синтетическая owner-code цепочка: owner recipient в текущей fixture отсутствует.

**002:** отдельно закреплённый native переключатель `sec_dev_code=0`, без изменения guard-функций. В свежей БД измерены `setup_mode=0`, выбранная policy, SMS off и moderator; остаются пароль, активный пропуск и обязательный собственный `login` OTP. Ни device record, ни сессия не seeded. Поэтому PASS 002 относится к этой явной policy и не закрывает default owner-device профиль. [Сверка политики и места остановки](environment-002/POLICY-AND-001-STOP.md); [независимая проверка политики](independent/POLICY-REVIEW.md).

Пять auth CREATE взяты без изменения из разрешённого QA73 native SQL; 27 commerce SQL сохранены в прежнем порядке. `users.email_verified_at DATETIME NULL` — отдельное **синтетическое дополнение**, поскольку точная original migration в закреплённых входах не найдена. Это не доказательство исходной миграции или совместимости Timeweb. [SQL provenance](environment/SQL-PROVENANCE.json), [первичные источники](environment/PREPARATION.md).

## Закрепление комплекта и прочие ограничения

База приложения — **091b28cd09cf3536104310331c02996f45da9808**, [shop/SOURCE-PINS.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/091b28cd09cf3536104310331c02996f45da9808/reviews/qa74-5-20261205/shop/SOURCE-PINS.json) и [codes/REPORT.md](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/091b28cd09cf3536104310331c02996f45da9808/reviews/qa74-5-20261205/codes/REPORT.md). Полный native ZIP: `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7`. Точные все входы, размеры, commits, SHA-256, runtime bindings и архивные источники — [SOURCE-AND-INPUT-INDEX.json](SOURCE-AND-INPUT-INDEX.json), [136 pins](routes/INPUT-PINS.json), [receipt 001](runtime/INPUT-RECEIPT.json), [receipt 002](runtime-002/INPUT-RECEIPT.json).

| Новый/изменённый тестовый вход | SHA-256 |
|---|---|
| [Browser, оба запуска](browser/chrome_flow.py) | `da25948f8b6866ee732c1cfb3a3be7240d107fdb749af5d00465e1bfef510c5b` |
| [Почтовый test adapter, оба запуска](environment/native-observer.php) | `1697a879c65b3e47302f158da9161440c9cc5289e12e5ed5c4160aaa4370e482` |
| [FIFO receiver, оба запуска](environment/mail_receiver.py) | `a234a807912c02809bee295c2e62649f4c4e5a4c1b612ee5e12434610aca8b6a` |
| [Fixture 001](environment/synthetic-fixture-supplement.sql) | `552d0e27e2795a93b94138c5212f17eed8ddb2097f5577a4d04bcc266b07fea1` |
| [Fixture 002](environment-002/synthetic-fixture-supplement.sql) | `4c6705b65990ab4649f0d8f624e46779fbe08fdcf3b3ca3f2f2b8da3d29e2f9b` |
| [Обвязка ZIP 001](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/0d93d4d396b16c6dab8c55b23cf80a585417aac1/uploads/qa746-shop-login-browser-20261205-001/qa746-attachment.zip) | `ac318d78bf0cdafb3f2923a2c9c54512cbc2a19e27cd8680c45914a9c21163a8` |
| [Обвязка ZIP 002](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/fa0d7d6fe274fb7f88f7ef4f226ba1c564e0dc80/uploads/qa746-shop-login-browser-20261205-002/qa746-attachment.zip) | `911217ef4311fef6847cee693b8b58f601b49fcb426b3659bb7b93e7e9899204` |

Браузер зарегистрировал отсутствующие original-shell.css, theme-button.js, synthetic Shop photo и два P59 logo; в 001 также один нерасшифрованный customer script error. В 002 зарегистрировано **три** GET `/admin2/api/dash` → HTTP 500, каждый с PHP `fatal_type=1`. Закреплённый index требует `api/v7/admin-dash.php`, которого нет в full136; это конкретный missing-input source gap, согласующийся с наблюдением, без подстановки несуществующего текста runtime exception. Пустой безопасный classifier логов не означает отсутствия ошибок. Защищённый документ и `/admin2/api/dash-shop` в том же 002 отвечают HTTP 200; этот scoped PASS не является приёмкой всего dashboard.

Полная визуальная/media исправность не заявляется. Отсутствующие original assets не подменялись синтетическим оформлением. Подробный HTTP/DOM разбор — [browser/RUNTIME-ANALYSIS.md](browser/RUNTIME-ANALYSIS.md). Минимальный дополнительный вход для dashboard — совместимый разрешённый P59 `api/v7/admin-dash.php`, его зависимости и хеши, затем адресная проверка затронутых чтений. Найденный Board-вариант из QA73 native ZIP не подходит: контракт `vsdGate` и его ожидания схемы расходятся с П59. Его источник/хеш и причина отказа от подстановки — [RUNTIME-FINDINGS](environment-002/RUNTIME-FINDINGS.md) и [NEXT-STEPS](NEXT-STEPS.json).

Cleanup обоих принадлежащих задаче Chrome job и WSL — PASS; native private trees удалены, процессы остановлены, OTP RAM очищена. Это очистка одноразового стенда, не проверка отката Timeweb. Прежние QA74-1 9/9, QA74-2 восстановление 6/6 и QA74-3 две HTTP-цепочки по 8/8 зачтены только в их исходных средах и объёме. Доска и конкурентность не повторялись.

Три независимые ветки: `qa746_routes` — входы/маршруты; `qa746_environment` — fixture и закрытый transport; `qa746_browser` — реальный Chrome flow и разбор. Дополнительный `qa746_independent` сверяет первичку и выводы: [итог](independent/REVIEW.md), [машинная квитанция](independent/REVIEW.json). Модель и её настройки не переключались.

**Решение:** новый scoped sandbox evidence добавлен; общий связанный сценарий остаётся BLOCKED. Допуск к Timeweb остаётся HOLD, шесть целевых gates QA74-5 этим заданием не заменяются.
