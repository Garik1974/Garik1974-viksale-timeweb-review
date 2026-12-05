# QA74-7 — независимая сверка первичного прогона001

**Первичка подтверждена; итоговая приёмка остаётся BLOCKED.** В одном кандидате прошли оба штатных входа, инициализация П55 в заявленной области, native product/cart-set и чтения панели/сводки П59. Расчёт вернул HTTP200; UI корзины остановился. Заказ не создан.

Reviewer `/root/device`, время проверки **2026-12-06T00:10:34.796906+03:00 МСК**. Проверка выполнялась чтением артефактов и исходников; нового приложения, SQL или Chrome reviewer не запускал.

## Закрепление

- Run: [47568510203](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47568510203), API независимо подтвердил completed/failure, attempt1, head `5265eec4a10b72ed0e9e6730f61223b432cbb109`.
- Результат: commit `3b54b0b0334ab4178b9f84f0e5d7bf37e93b43e7`, SHA-256 `799066f3711ffa7f2cc671a5beff4eedf328d9162606d663d89d3a20327cff74`,134471байт; повторное чтение GitHub совпало с локальным файлом. [Первичная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/3b54b0b0334ab4178b9f84f0e5d7bf37e93b43e7/persistent-results/47568510203/tasks/qa747-shop-browser-candidate-20261205-001/artifacts/QA747-EXECUTOR-RESULT.json).
- Candidate tree: `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`; attachment `cb131e09c206d018cfedbfe58cba5241827ca3f8bb6d1efec7864a5d6cde603b`. Два input blob и inbox независимо проверены именно на execution commit, затем сопоставлены с PRE-EXECUTION BYTECHECKS.
- Время выполнения: **2026-12-05T23:59:36.651151+03:00 — 2026-12-06T00:04:28.025866+03:00 МСК**. Прогон пересёк полночь МСК; дата в task id сохранена.
- Среда: Windows10.0.26100, Chrome158.0.8127.89, Playwright1.65.3, PHP8.3.6 CGI-FCGI, MySQL8.0.46-0ubuntu0.24.04.5, fresh owned WSL1. Это изолированная песочница, не Timeweb.

Workflow завершён failure, поскольку browser exit code2 соответствует BLOCKED сценарию; native environment exit code0/PASS не означает PASS сквозного заказа. Очистка Chrome и WSL подтверждена.

## Матрица фактов

| Проверка | Статус | Область и предел |
|---|---|---|
| SAME_CANDIDATE_AND_INPUTS | PASS | Published result, workflow head, exact execution input blobs, inbox and observed candidate/source pins agree with reviewed freeze. |
| CUSTOMER_NATIVE_LOGIN | PASS | Native form/send/code/redirect/me authenticated; new context and no prepared session. |
| P55_AFTER_LOGIN | PASS | Session, market root/main, VSL/VSS, script completions and native product/cart-set proven. Desktop screenshot was before home content rendered; complete desktop visual readiness not claimed. |
| QUOTE_NATIVE_ROUTE_HTTP | PASS | Native browser POST /api/v7/shop/quote200 and authenticated native observer200. Original404 route stop is removed on this candidate. |
| QUOTE_UI_AND_NUMERIC_RECEIPT | BLOCKED | P55_NATIVE_CART_AND_QUOTE ended TimeoutError; public_quote_contract was not persisted. Source order suggests contract assertions preceded order-button wait, but no separate numeric receipt is claimed. |
| STAFF_NATIVE_LOGIN_EXPLICIT_POLICY | PASS | Ordinary password + own native OTP, guarded P59document, moderator and explicit QA746002 policy; default owner device branch not covered. |
| P59_ORDERS_AND_SUMMARY_READ | PASS | Native orders heading/dash-shop orders200 and native today summary200. No order created;10 unavailable summary sources remain open. |
| P55_P59_COD_SAME_ORDER | BLOCKED | Checkout not attempted; orders/items/checkouts/reserve all0, no order number exists to compare. |
| VISUAL_ACCEPTANCE | BLOCKED | Four captures independently viewed. P59desktop/mobile visibly unstyled; green theme not accepted. P55desktop content not ready at capture; mobile content partly rendered. |
| NATIVE_DEFAULT_NEW_DEVICE_POLICY | BLOCKED | No native migration for device scope recovered/integrated; primary run uses explicit prior staff policy only. |
| MAIL_SOURCE_AND_CLEANUP | PASS | Customer/staff one native local FIFO OTP each; no external forwarding;141 runtime pins exact; owned browser/WSL/process/private tree cleanup confirmed. |
| TIMEWEB_ADMISSION | BLOCKED | HOLD unchanged; no Timeweb requests or provider messages; six QA74-5 receipts remain open. |

## Где остановилась цепочка

Клиент получил штатную сессию, `/market/` загрузился с `VSL=true`, `VSS=true`, root/main present, один core и один shop script с завершённой загрузкой. Затем штатная кнопка товара32055 добавила количество1 в корзину. Клиентский POST quote и native authenticated observer дали200.

Следующий итог шага — `P55_NATIVE_CART_UI_BLOCKED`, `TimeoutError`. Первичка не содержит отдельного `public_quote_contract`, поскольку harness записывает его только после видимости кнопки заказа. Порядок исходного кода позволяет предположить остановку на ожидании кнопки, но числовой контракт не объявляется отдельно измеренным. В браузере посчитана одна клиентская script error; сообщение, location и момент ошибки не сохранены. Поэтому причина остаётся предметом узкой диагностики.

COD checkout, confirmation и чтение заказа не выполнялись. SQL: orders0, items0, checkouts0, reserved_units0. В П59 открыт родной раздел заказов; сравнивать номер/статус не с чем. Сотрудник и штатная сводка проверены после остановки П55, как предусмотрено заданием.

Сводка отвечает честно: reg_today=2, десять источников unavailable; ads_today/ads_moder/orders_today/users_in_today=null. Это PASS native-контракта чтения, не полнота всех модулей и не доказательство количества COD-заказов.

## Визуальная область

Все4PNG самостоятельно получены из закреплённого result commit через base64, сверены по размерам/SHA-256/Git blob и просмотрены. `visual_checks.status=PASS` означает успешное получение изображения. На П59desktop/mobile видны одновременно оба логотипа, обычная синяя ссылка Admin, стандартные кнопки, огромные чёрные SVG на белом фоне. Тема и рабочая мобильная композиция не приняты. Измеренные themevars пусты, что согласуется с кадрами.

П55desktop снят сразу после корня: main ещё пуст. На mobile, снятом позднее, уже видны вводный блок и подборки. Эти изображения не доказывают полностью загруженную desktop-витрину. Доказательство сессии, JS-инициализации и последующей работы native product/cart-set при этом остаётся в первичке. Контактные маски присутствуют; они не являются дефектом родного оформления.

## Безопасность и полнота наблюдений

Нативные customer/staff OTP приняты локальным FIFO по одному; в preflight внешние/чужие назначения отвергнуты до транспорта. `forwarded_nonloopback=0`, CONNECT deny19; это не заявление об OS-kernel фильтрации браузера. Все141 runtime-файла (140native+1fixture) остались точными, native includes неизвестных0, fatal requests0. Сырые PHP-логи, адресаты, коды и сеансы не экспортированы; SQLSTATE/vendor/labels пусты.

Native HTTP traces сохранены35/35; browser HTTP и lifecycle не усечены. Gateway сохранён100/158 с явным `rows_truncated=true`; три изменённых media URL сохранены отдельно с200/SHA. Исправленный ограничитель удалил три повторных media rows; дополнительных gateway/native trace rows из-за размера не удалял. Payload native49052B, browser36654B. Нельзя описывать100 gateway rows как полную историю158запросов.

Исходная политика нового устройства и все шесть условий Timeweb остаются BLOCKED/HOLD. Итоговая матрица/отчёт ещё не представлены; эта сверка фиксирует первичный прогон001 и не подменяет будущую итоговую проверку.
