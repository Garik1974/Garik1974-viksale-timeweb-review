# QA74-7 · Закреплённый кандидат Магазина П55/П59

**Сквозной заказ: PASS (прогон 003). Полный допуск кандидата: BLOCKED. Timeweb: HOLD без изменения.**

Восстановлены согласованные родные зависимости и подключён существовавший обработчик расчёта. Все наблюдения ниже привязаны к одному дереву приложения; каждый запуск использует отдельную свежую синтетическую БД и собственные чистые сессии. Заказ и его статус не собираются из разных прогонов. Исходная политика нового устройства, принятая зелёная тема и быстрая навигация П55 остаются открытыми.

## Среда, время и закрепление

- Candidate commit: **`d73ce56fdaad3289db40def536579aef23e077d8`**. Дерево приложения SHA-256: **`8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`**, 140 файлов. Отдельная синтетическая WebP добавляет один runtime pin.
- Основной запуск заказа: [Actions 47571565958](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47571565958), точный checkout **`c60a20099bef46688df190f5f56f2f4d3a3b6f37`**. Входы: **`8616adbafd9755bf0dbcf413636b2577f2330235`**.
- Время основного запуска: **06.12.2026 00:31:01 МСК — 06.12.2026 00:34:40 МСК**. Task ID сохраняет дату начала работ 05.12; фактическое время после полуночи подписано 06.12 МСК.
- Windows `10.0.26100`, Chrome **158.0.8127.89**, Playwright **1.65.3**; PHP **8.3.6**, web SAPI **cgi-fcgi**, MySQL **8.0.46-0ubuntu0.24.04.5**. Полные capabilities — [в первичке](evidence/003/QA747-EXECUTOR-RESULT.json), `/native/environment` и `/native/mail_preflight`.
- Свежие Windows VM и owned WSL1, loopback HTTPS/БД, два пустых browser context. Production-данные и подготовленные сессии отсутствуют. Application/source pins после каждого запуска: **PASS**.

[Индекс источников, всех сред и входов](SOURCE-AND-INPUT-INDEX.json), [закрепление кандидата](candidate/CANDIDATE-PINS.json), [матрица всех шагов](STEP-MATRIX.json). База приложения — `091b28cd09cf3536104310331c02996f45da9808`; результаты QA74-6 — `19d21143d6f97b720732bd04b94f79b848591639`.

## Восемь направлений и исполнители

До трёх субагентов одновременно, работа в три волны и раздельных каталогах. Координатор отвечает за сборку среды, публикацию и сведение первичек. [Распределение файлов и стендов](ASSIGNMENTS.json).

| № | Направление / исполнитель | Итог | Доказанная область и граница |
|---|---|---|---|
| 1 | Расчёт П55 · `quote` | **PASS** | Родной quote подключён в dispatcher; числовой контракт измерен. Прежняя остановка 404 устранена. |
| 2 | Родная панель П59 · `panel` | **PASS** | Родные admin-dash/Legacy восстановлены. Orders и Today проверены с указанными первичками; полнота метрик отдельно открыта. |
| 3 | П55 после входа · `quote` | **PASS** | Штатная сессия, собственный me и инициализация VSL/VSS/root в чистом Chrome на закреплённой ревизии. |
| 4 | Оформление П55/П59 · `panel` | **BLOCKED** | Исходные логотипы восстановлены; desktop/mobile и CSS измерены по прогонам. Два auth-ресурса, принятая зелёная тема и эталон отсутствуют. |
| 5 | Исходная политика нового устройства П59 · `device` | **BLOCKED** | Native contract и отдельный draft подготовлены. Исполняемая исходная migration scope=device в проверенном комплекте не найдена; draft не включён в runtime. |
| 6 | Сквозной заказ · `quote` | **PASS** | Два native входа в раздельных сессиях, COD, П55/П59/SQL один номер/status/qty — только внутри одного указанного запуска. Быстрая навигация остаётся отдельным открытым дефектом. |
| 7 | Условия хостинга · `device` | **PASS** | Подготовлен один список шести прежних квитанций с критериями. Целевых условий закрыто 0/6, Timeweb HOLD. |
| 8 | Независимая сверка · `device; cross-review panel` | **PASS** | Сверка происхождения, хешей, среды, первичек, матриц и ограничений; PASS review не означает полный допуск кандидата. |

[Матрица направлений](DIRECTION-MATRIX.json) и [запись чек-листа](CHECKLIST-QA74-7.json) содержат ссылки на доказательства. Основной reviewer device не писал кандидат и runtime; panel отдельно проверил чужие device/hosting, а собственное оформление не выдаёт за независимую проверку.

## Что изменено в кандидате

| Файл | Изменение | SHA-256 |
|---|---|---|
| `lib/VsPublicBrowse.php` | узкая интеграция маршрутов | `e31998e08d799a77be2d2a50d7c44435542455c0ab85c36b9cbba571e5ec9bdc` |
| `api/v7/admin-dash.php` | точные родные байты | `6137750eeba161ea53769ac4a7a90c040645ff1582e320218ad0dca195e5c9f0` |
| `lib/dash/VsDashLegacy.php` | точные родные байты | `289b5cbee6fda6ea0c45f34be9be7f644b8454abf65c300aa8f6f5fc0d254b61` |
| `admin2/assets/viksale-logo-text-293x88-light.png` | точные родные байты | `54df07d10320b0c4c3ca66f33f1e83d7ec8736e26526371d896a3f108767eae7` |
| `admin2/assets/viksale-logo-text-293x88.png` | точные родные байты | `84f97df575e3cd466eab8f5732a0564d1aeaa22d2c9f44e52fec742704da2d0e` |

`VsPublicBrowse.php`: добавлены POST `quote`, GET `checkout-info` и прямые GET/HEAD страницы корзины/подтверждения. Расчёт, checkout и бизнес-правила уже присутствовали в закреплённом исходнике; они не переписаны. Method/CSRF/body bound/auth/ownership/idempotency сохранены. Отдельного Origin equality guard в native quote нет; его наличие не заявляется. [Контракт](quote/QUOTE-CONTRACT.json), [patch](quote/QA747-P55-ROUTING.patch).

`admin-dash.php`, `VsDashLegacy.php` и два PNG восстановлены без изменения байтов из `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`. Основание — закреплённая цепочка QA65 → QA33 → original source; пять общих зависимостей совпали с full136. Версия Доски не использована. [Происхождение](panel/SOURCE-PINS.json), [совместимость](panel/COMPATIBILITY.json), [ресурсы](appearance/SOURCE-PINS.json).

WebP для URL commerce seed — отдельная геометрическая тестовая фикстура. Она не является оригинальным изображением товара или эталоном дизайна. [Pin и генератор](appearance/FIXTURE-PINS.json).

## Прогоны: история сохранена

| Прогон | МСК: начало — конец | Функциональные шаги | Checkout commit / назначение |
|---|---|---|---|
| [001](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/3b54b0b0334ab4178b9f84f0e5d7bf37e93b43e7/persistent-results/47568510203/tasks/qa747-shop-browser-candidate-20261205-001/artifacts/QA747-EXECUTOR-RESULT.json) | 05.12.2026 23:59:36 МСК — 06.12.2026 00:04:28 МСК | 12 PASS / 5 BLOCKED | `5265eec4a10b72ed0e9e6730f61223b432cbb109` · Native COD acceptance attempt |
| [002](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7d47f6063df7c59442d759155fc3ef40a7338c58/persistent-results/47570067021/tasks/qa747-shop-browser-candidate-20261205-002/artifacts/QA747-EXECUTOR-RESULT.json) | 06.12.2026 00:15:17 МСК — 06.12.2026 00:18:45 МСК | 11 PASS / 1 BLOCKED | `eac5f5b64fbbc2a81fbf3b7a16ec37a416ffe1cb` · BOUNDED_CART_AND_NATIVE_STAFF_ORDERS_STYLES_DIAGNOSTIC_ONLY |
| [003](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/9c1135d5dbb6211358ec243a162a8fc953e042ef/persistent-results/47571565958/tasks/qa747-shop-browser-candidate-20261205-003/artifacts/QA747-EXECUTOR-RESULT.json) | 06.12.2026 00:31:01 МСК — 06.12.2026 00:34:40 МСК | 16 PASS / 0 BLOCKED | `c60a20099bef46688df190f5f56f2f4d3a3b6f37` · SAME_CANDIDATE_COD_ORDER_CONTINUATION_WITH_NATIVE_UI_READINESS |

**001:** оба штатных входа, инициализация П55, quote HTTP 200 и родные Orders/Today П59 подтверждены. UI корзины остановился на отсутствии кнопки заказа. Numeric projection ещё не сохранялась; её не реконструируют. Checkout не выполнялся, все четыре счётчика заказа — 0. Снимки П59 показывают неприменившееся базовое оформление, П55 desktop — ещё пустой main. Capture PASS не является визуальной приёмкой. [Независимая сверка 001](independent/PRIMARY-001-REVIEW.json).

**002:** короткая диагностика только до корзины П55 и стилей Orders П59, с необходимыми новыми native входами. Checkout, Today и screenshots намеренно исключены. Сохранены числовой quote и TypeError `vs-shop.min.js:210:226`, caller `209:15`; контейнер `[data-co]` отсутствует. П59: 18/18 stylesheet в ответе/DOM и 18 читаемых CSSOM; core 333 правила, shop 217, оба HTTP 200 / text/css с точными SHA. У пяти базовых CSS П55 — ERR_PROXY_CONNECTION_FAILED; пять generic gateway errors сохраняются как отдельное ограничение, их общая причина не объявлена доказанной. [Сверка 002](independent/DIAGNOSTIC-002-RESULT-REVIEW.json), [разбор CSS](appearance/RUNTIME-002-DIAGNOSIS.json).

**003:** продолжение одного заказа с наблюдаемым завершением native добавления товара и повтором проблемных captures. Уже доказанная Today не повторяется. Исходный кандидат, БД-контракт, роли, mail receiver и политика входа сохранены. Прежние подтверждённые QA71, 170 HTTP, Chrome A/B и конкурентный набор QA743 целиком не повторялись.

## Основная цепочка одного заказа

Для каждой строки [STEP-MATRIX](STEP-MATRIX.json) хранит run, immutable source URL и JSON pointer. Флаг attempted взят из первички; отсутствие заказа в 001 не означает скрытую попытку checkout.

| Шаг | Итог | Время МСК / остановка |
|---|---|---|
| Клиент: штатная форма | **PASS** | 06.12.2026 00:34:13 МСК |
| Клиент: закрытая доставка до отправки | **PASS** | 06.12.2026 00:34:13 МСК |
| Клиент: запрос кода | **PASS** | 06.12.2026 00:34:13 МСК |
| Клиент: код, сессия и собственный me | **PASS** | 06.12.2026 00:34:15 МСК |
| П55: витрина после входа | **PASS** | 06.12.2026 00:34:16 МСК |
| П55: товар и добавление в корзину | **PASS** | 06.12.2026 00:34:19 МСК |
| П55: корзина, расчёт и элементы оформления | **PASS** | 06.12.2026 00:34:19 МСК |
| П55: заказ при получении | **PASS** | 06.12.2026 00:34:19 МСК |
| П55: подтверждение заказа | **PASS** | 06.12.2026 00:34:20 МСК |
| П55: номер и статус в покупках | **PASS** | 06.12.2026 00:34:20 МСК |
| Сотрудник: штатная форма | **PASS** | 06.12.2026 00:34:20 МСК |
| Сотрудник: закрытая доставка до отправки | **PASS** | 06.12.2026 00:34:20 МСК |
| Сотрудник: пароль и собственный код | **PASS** | 06.12.2026 00:34:21 МСК |
| Сотрудник: код и защищённая сессия | **PASS** | 06.12.2026 00:34:23 МСК |
| П59: штатный раздел заказов | **PASS** | 06.12.2026 00:34:23 МСК |
| П55/П59: один номер и статус | **PASS** | 06.12.2026 00:34:24 МСК |

Числовой quote, источник **003**: `{"groups":1,"selected_synthetic_pid":32055,"selected_quantity":1,"totals":{"n":1,"items_full":1599,"disc":0,"promo":0,"delivery":0,"total":1599},"quote_id_shape_valid":true,"private_service_fields_absent":true,"cod_available":true,"stage":2}`.

Заказ браузера: `{"id":1,"number":"VS-261205-19058","status":"new","pay":"on_receipt","p55_visible":true}`. SQL-проекция в той же БД: `[{"id":1,"number":"VS-261205-19058","status":"new","pay":"on_receipt"}]`. Счётчики: `{"orders":1,"items":1,"checkouts":1,"reserved_units":1}`.

Сквозной **PASS** требует обычного UI checkout, подтверждения, карточки покупок П55, карточки П59, одного номера/status и ровно одной строки/позиции/checkout/зарезервированной единицы в той же свежей БД. Оплата — `on_receipt`; платёжный provider и реальный платёж не вызываются. Первый фактический stop основного запуска: **не зафиксирован в необходимых шагах**. [Первичка](evidence/003/QA747-EXECUTOR-RESULT.json), [Actions receipt](evidence/003/ACTIONS-RECEIPT.json), [контракт приёмки](e2e/ACCEPTANCE-CONTRACT.json).

В 003 JavaScript errors: **0**, gateway errors: **0**, native pins: **141/141 точны**; Chrome/WSL и приватные данные очищены. При этом полный browser trace содержит 175 ответов и три HTTP404: два известных auth-ресурса и дополнительный `GET /api/v7/shop/summary`. Последний не помешал карточкам заказа, но остаётся открытым маршрутом кабинета. Его не скрывают за 16 PASS выбранной цепочки. Gateway сохраняет100/175 строк с явным флагом усечения; browser HTTP и lifecycle не усечены. [Контракт и пробел summary](quote/SUMMARY-ROUTE-GAP.json).

### Сводка П59

Родная Today подтверждена отдельно в **001**, на том же приложении. Safe facts: `{"http":200,"native_menu_clicked":true,"native_summary_root":true,"data_status":{"reg_today":"ok","ads_today":"unavailable","ads_moder":"unavailable","orders_today":"unavailable","online":"unavailable","ads_by_hour":"unavailable","clicks":"unavailable","avg_time_sec":"unavailable","users_in_today":"unavailable","suspicious":"unavailable","problems":"unavailable"},"numeric_or_null_metrics":{"reg_today":2,"ads_today":null,"ads_moder":null,"orders_today":null,"users_in_today":null},"missing_sources_not_reported_as_zero":true,"all_summary_sources_available":false,"orders_today_is_paid_vs_orders_not_commerce_cod":true}`. Доступно `reg_today=2`; десять источников возвращают `unavailable`/`null`. Они не заменены фиктивными нулями. `orders_today` читает оплаченные `vs_orders`; COD этого сценария проверяется отдельно в `vs_biz_orders`. Успешный контракт сводки не доказывает полноту всех разделов или показателей полной панели.

## Почему менялась тестовая обвязка

Инициализация теперь наблюдается через request/requestfinished/requestfailed, DOMContentLoaded, readyState и VSL/VSS/root. Старое событие response само по себе не доказывает получение тела ресурса. Контролируемый idle TCP/TLS повтор подтвердил блокировку accept-loop прежнего сервера; handshake перенесён в bounded worker. Это не ретроспективное доказательство причины QA74-6/002. [Минимальный TLS повтор](readiness/TLS-ACCEPT-REPRO.json).

После cart-set native `setQty` ещё ждёт refreshCart → GET cart-count → paintStep; затем `ACT.toCart` вызывает paintProd без проверки текущего маршрута. Ранний переход в корзину допускает перерисовку карточки поверх её контейнера. Этот механизм подтверждён исходником и согласуется с остановкой 002; сам момент удаления контейнера в 002 не записан, поэтому причинная последовательность остаётся source-supported объяснением. В 003 сценарий ждёт видимую native detail-ссылку на корзину, количество «1 шт» и исчезновение toCart, после чего нажимает штатную ссылку. Бизнес-JS не меняется. **Гонка быстрой навигации остаётся открытой**; успешная последовательность с завершённым UI не является исправлением этого дефекта. [Source trace и барьер](readiness/continuation003/REPORT.md).

Существующий `Idempotency-Key` штатного UI передаётся в CGI без генерации нового ключа. Для карточки П59 устранена неоднозначность двух native заголовков. До запуска независимая проверка исправила переполнение evidence frame, затем canonical-redirect проверку и CSP-совместимое ожидание стилей. Непригодные заморозки не запускались. [Предварительные проверки](independent/PRE-EXECUTION-REVIEW.json), [замечания 003](independent/PREEXEC-003-FINDINGS.json).

В 003 явная очередь приёма собственного proxy/gateway увеличена до 128, добавлены ограниченные категории gateway errors. Контролируемый Linux тест при намеренной паузе accept дал 6/40 соединений для default queue5 и 40/40 для queue128. Это проверка ёмкости очереди, **не доказательство причины прежних отказов** и не замена Windows/WSL наблюдению. [Повтор](transport/CONNECT-BACKLOG-REPRO.json), [окончательные входы](runs/003/INPUT-RECEIPT.json).

## Входы, роли и почта

Adapter/FIFO/preflight и fixture policy совпадают с принятой QA74-6/002. До отправлений web-CGI подтверждает закрытый synthetic allowlist и отказ вне назначения до транспорта, отключённые внешние mail/socket/curl/process функции, URL fopen/include и sendmail. Приёмник — private FIFO. Адреса, OTP, пароль, cookies и session values не экспортируются. Host-wide kernel firewall не заявлен.

П59 использует **явно закреплённую policy sec_dev_code=0, setup_mode=0, moderator, активный пропуск, пароль и собственный обязательный OTP**. Это ограниченный результат данной policy, без обхода входа и расширения прав. Исходная owner-device policy остаётся BLOCKED: native код пишет scope=device, а найденный ENUM не допускает это значение. Исполняемая исходная migration в проверенных архивах и exact lineage не найдена; отсутствие не объявляется глобальным. Проект фикстуры и owner-code preflight не интегрирован и не выполнялся.

Штатный код Владельцу **заменяет** собственный login OTP сотрудника в этой ветке; это другой native caller. Login alert не принимается за код. Родной условный SQL-рецепт `users.email_verified_at DATETIME NULL` найден в П47 как закомментированный ALTER; он поддерживает контракт прежней синтетической фикстуры, но не выдан за полную исполняемую migration. [Разбор](device/REPORT.md), [независимая проверка](independent/DEVICE-HOSTING-CROSS-REVIEW.json).

## Оформление и мобильный экран

Опись подтверждает 12/12 прямых CSS/JS П55 и 47/47 П59. Два восстановленных логотипа и synthetic WebP измерены по MIME/байтам/SHA. [Опись](appearance/RESOURCE-MATRIX.json), [ресурсы всех запусков](appearance/RUNTIME-RESOURCES.json).

Снимки доступны для desktop 1280×900 и mobile 390×844, с измерением root/overflow/CSS variables. Контактные поля/тексты и footer маскируются; розовые прямоугольники — privacy masks, DOM и тема не перекрашиваются. В 001 capture завершился, но оформление П59 явно некорректно; в 002 CSSOM П59 загрузился, новых PNG не было.

В 003 П55 desktop содержит заголовок, завершённую ленту и карточку тестового товара. П59 применяет 18/18 CSS, но его desktop кадр ещё показывает «Загружаем…»; последующая проверка карточки заказа выполнена отдельно после снимков. На mobile П59 видна полоса sidebar около112px поверх части содержимого. Возможный переход после resize не объявляется доказанной причиной без измерения; overflow0 не равен полноценной мобильной приёмке. `rendering_status=PASS` здесь ограничен CSS/readiness. [Снимки и визуальные пределы003](appearance/RUNTIME-003-DIAGNOSIS.json).

**Полная визуальная приёмка BLOCKED:** отсутствуют `assets/auth-original/original-shell.css`, `assets/auth-original/theme-button.js`, согласованный исходник принятой зелёной темы и закреплённый визуальный эталон. Родные акценты найденного CSS сиреневые; зелёный статус не является зелёной темой. [Точные источники и пробелы](appearance/MISSING-INPUTS.json).

## Условия Timeweb и следующие входы

**Timeweb HOLD; 0/6 обязательных целевых условий закрыто.** Новых live-проб, установок, production-изменений, внешних писем и платежей в QA74-7 нет. Настройка в панели не приравнена к фактическому web worker.

Единственный список — [REQUIRED-TIMEWEB-RECEIPTS](hosting/REQUIRED-TIMEWEB-RECEIPTS.json): TW-01 effective web-PHP/worker; TW-02 Board loader/principal/rights; TW-03 Shop source/factory/target binding; TW-04 полный scoped реестр consumers; TW-05 закрытый целевой mail route и external deny; TW-06 before/backup/after/rollback. Для каждого указаны необходимые поля, источник, охват, критерий и минимальное согласованное чтение. В поддержку ничего не отправлено. [Независимая сверка шести условий](independent/DEVICE-HOSTING-CROSS-REVIEW.json).

[NEXT-STEPS](NEXT-STEPS.json) сохраняет первый актуальный stop, быструю навигацию, недостающие visual/device inputs, источники метрик и шесть hosting receipts. [Итоговая независимая сверка](independent/FINAL-REVIEW.json), [запись журнала](BUILD-JOURNAL-ENTRY.md), [опись артефактов](ARTIFACT-MANIFEST.json).
