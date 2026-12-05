# QA74-2 — точная карта P55/P59 и профиль QA73

**Source map — PASS. Внешнее подключение отдельного P55/P59-компонента и выполнение его native HTTP-цепочки — BLOCKED / не принимались. QA73 concurrency PASS сохраняется, повторного запуска нет.**

Baseline review: `b6a0dd66855619a27188d5a808480c294fdaa397`. Работа выполнена чтением локальных закреплённых архивов и authorized GitHub tree; PHP, DB, браузер, Timeweb и jobs не вызывались. Исходные файлы не менялись. В артефактах нет конфигурационных значений, секретов и строк рабочих данных.

## 1. Исправление старого описания

Комментарий `shop_front.php`, что QA65 index не имеет P55 dispatch, **устарел относительно самих закреплённых bytes**. `index.php` делегирует `VsPublicBrowse.php`, а тот объявляет POST checkout/cart-set и 16 GET действий. Эти файлы одинаковы в QA65 component, QA72 ZIP и QA73 ZIP. Поиск только слова checkout в index дал бы неверный вывод.

QA73 при этом действительно обходил native P55 dispatch: lighttpd отправлял запрос на тестовый `__viksale_dispatch.php`, который напрямую подключал неизменённый `api/v7/shop.php`. P59 тот же адаптер отправлял в штатный `index.php`. Таким образом, неверный комментарий не превращает пройденный тест в native external-route acceptance. [Машинная карта](QA742-COMMERCE-ROUTE-MAP.json), [точные source anchors](QA742-COMMERCE-SOURCE-EVIDENCE.json).

## 2. Внешние адреса, объявленные приложением

| URI / метод | Реальная цепочка исходного приложения | Область QA73 |
|---|---|---|
| `POST /api/v7/shop/cart-set` | index → VsPublicBrowse → lk-pro-sitelink → shop.php → vssA_cart_set | Тот же handler через тестовый прямой require; native dispatch не проверялся. |
| `POST /api/v7/shop/checkout` | index → VsPublicBrowse → lk-pro-sitelink → shop.php → vssA_checkout → vssCheckout | Concurrent PASS приложения/SQL через адаптер; внешний rewrite не проверялся. |
| `GET /api/v7/shop/orders` и `/orders/` | Та же native chain → vssA_orders; session пользователя обязательна | JSON ответа принят через адаптер. |
| `GET /api/v7/shop/{read-action}` с необязательным конечным `/` | Тот же native dispatcher; точные 16 actions перечислены ниже | Остальные actions не заявлены как новая приёмка. |
| `GET /api/v7/admin/dash-shop?action=order&id=<номер>` | index admin wildcard → admin-dash-shop.php → VsDashShop::vsdsOrder | QA73 использовал соседний admin2 alias. |
| `GET /admin2/api/dash-shop?action=order&id=<номер>` | index admin2 wildcard, при `VSAG_CTX` → тот же P59 handler | Этот controller и штатные auth guards приняты в QA73. |
| `GET/HEAD /market/` и finite browse paths | index → VsPublicBrowse → templates/market.php | Визуальный UI QA73 commerce тестом не принимался. |
| `/shop/<slug-or-slug-id>/` | P52 seller page через templates/shop.php и vslbShopRoute | Отдельная публичная витрина продавца; это не `/shop/` root. |
| `/account/purchases/` | index LK map, currentUserId gate → account-purchases.php | Шаблон использует P55 API и JS; полный UI path не проверялся. |

Точные GET actions: `me`, `tree`, `list`, `home`, `cards`, `compare`, `suggest`, `product`, `reviews`, `questions`, `seller`, `doc`, `cart-count`, `fav-ids`, `orders`, `cart`. POST checkout/cart-set имеют только точный путь без конечного `/`. Остальные методы finite router отвергает с 405.

P55 выбирает action через basename пути REQUEST_URI. Прямой `shop.php?action=checkout` не является доказанным эквивалентом `/api/v7/shop/checkout`: query action не участвует в этом выборе. Альтернативный PATH_INFO/rewrite здесь не додумывается.

P59 `id` — **номер** заказа вида `VS-YYMMDD-NNNNN`; поиск идёт по `vs_biz_orders.number`. P55 возвращает числовой SQL `id`, `number`, `status`; сопоставлять надо P55.number = P59.id. Оба используют те же order/items tables. P59 GET order вызывает `vsdLog(shop_order_view)`, поэтому его нельзя считать строго read-only HTTP-пробой Timeweb.

## 3. Реальные ограничения finite native router

В shop.php есть **58** handlers, finite router допускает **18** actions. **40** остаются handler-only в этой PHP-цепочке. Среди них `quote`, `checkout-info`, `cart-guest`, `order`; JavaScript действительно вызывает первые три. Также JS переходит к done/<checkout_id>, а шаблон market предусматривает cart/done, но `/market/cart/` и `/market/done/<checkout_id>/` отсутствуют в finite page regex.

Это конкретная source-level граница текущего dispatcher, не новый HTTP FAIL и не основание молча открыть все 58 действий. Для полной UI-приёмки нужен зафиксированный scope этих адресов. Полный список и methods — в route map.

В шаблоне market есть 12 обязательных CSS/JS ссылок. Все 12 есть в QA65 136-file component, все отсутствуют в сокращённом 47-file API harness. Optional `/assets/js/vs-hints-ru.min.js` защищён `is_file` и не входит в обязательные 12. UI-кандидату нужны исходные assets из полного компонента, без повторного minify. [Runtime/source profile](QA742-COMMERCE-RUNTIME-PROFILE.json).

## 4. Почему Board `/shop/` не является этой native P55 цепочкой

QA74 source read 16:30:25 UTC подтвердил совпадение Board `.htaccess` с **QA72 BEFORE**, entry и ExactReferenceReader; manifest.shop описывает HTML. Для `/shop`, `/shop/`, `/market`, `/market/` цепочка — catch-all → reference entry → ExactReferenceReader → manifest.shop → static HTML redirect/read. PHP P55 factory в этой ветке не вызывается. Это наблюдение конфигурационного source branch, не новая HTTP-проверка Apache.

QA72 candidate AFTER `.htaccess` тоже сохраняет reference catch-all для этих адресов. Отдельный native Shop root и его config/shop.php не подменяют P55 bootstrap; карта его фактической среды ведётся другой веткой.

## 5. Поиск внешнего attachment за пределами API harness

Проверен весь уже доступный QA65 outer ZIP: **70 members**, embedded host source records и вложенный **136-file** P55/P59 component. В последнем нет webserver attachment и содержательных RewriteRule/url.rewrite/DirectoryIndex/FallbackResource/try_files/AcceptPathInfo. Единственный подходящий embedded `.htaccess` — private deny-файл, не публичный router.

`review/assemble_site_v2.py` кладёт P55 отдельно в `components/p55-p59/source/`; `active_webroot_overlay=false`. BUILD-MAP прямо сохраняет `active_shop_compatibility=UNCONFIRMED`. Поэтому неизвестно именно **подключение этого отдельного исходного компонента к внешнему webroot**, а не наличие PHP checkout handler. Raw private QA33/QA55 не входят в этот пакет; отсутствие attachment в них не утверждается. [Полный bounded search receipt](QA742-COMMERCE-ROUTING-SEARCH-COVERAGE.json).

## 6. Требования исходников и измеренная среда

| Предмет | Исходное требование | Что подтверждено QA73 |
|---|---|---|
| PHP | Минимальная граница по используемым builtins/syntax — PHP 8.0; это не полная сертификация минимальной версии | PHP 8.3.6, CLI capability gate + CGI с теми же flags; 46 PHP lint PASS. |
| PDO/MySQL | PDO native prepares, транзакции, FOR UPDATE, unique buyer+idempotency key, InnoDB/JSON | MySQL 8.0.46-0ubuntu0.24.04.5, свежий datadir, реальное перекрытие APP-транзакций. |
| SQL profile | DDL заявляет MySQL 8 / MariaDB 10.5+, utf8mb4, UTC | Проверен MySQL 8; MariaDB этим результатом не проверена. |
| Crypto | Sodium secretbox обязателен для receiver_enc, плюс random_bytes/hash | Harness отдельно проверял sodium_crypto_secretbox; checkout PASS дошёл до шифрования. |
| Extensions | PDO/pdo_mysql, mbstring, JSON/session/PCRE/hash/ctype/filter | Runtime требовал PDO, pdo_mysql, mbstring, ctype, json, session, hash, openssl, filter, fileinfo; успешный FINISHED означает прохождение gate. Это не отдельный сохранённый php -m dump. |
| HTTP server | Native URI должен попасть в index с исходным REQUEST_URI и правильным DOCUMENT_ROOT/session/HTTPS context | lighttpd 1.4.74 + mod_rewrite/mod_cgi/mod_openssl; rewrite был тестовым. Apache не принимался. |
| Session/state | P55 uid/CSRF и подтверждённый текущий телефон; P59 native staff/role/2FA/device gate; изолированные rate/session/audit paths | Синтетические пользователь и сотрудник; две независимые сессии одного buyer для concurrency. |
| Платёж/почта | Для этой приёмки on_receipt/закрытые sinks; real online branch не нужен | Реальные платежи/внешняя почта исключены; outgoing transport functions и mail заблокированы harness. |

Сравнение с Timeweb PHP 8.4.28 не является полной commerce-проверкой этой версии. Фактические native factory и конфигурацию нельзя выводить из CLI другого контекста.

## 7. Что требуется для QA74-3

1. Зафиксировать **внешний attachment** для выбранного P55 origin/webroot: routing file + exact allowed paths + pins, ведущие именно в native index. Board static-reference и тестовый adapter не годятся как эквивалент.
2. Зафиксировать scope UI: решить адреса quote/checkout-info/cart-guest и cart/done либо явно исключить соответствующий UI flow. Любая правка — отдельные reviewable candidate bytes, без blanket exposure.
3. Собрать UI assets из уже закреплённого 136-file компонента и сохранить manifest.
4. Подтвердить session/CSRF/verified-contact и P59 context на одной допущенной изолированной схеме, с закрытыми sinks; без секретов или рабочих строк в доказательствах.
5. В последующей разрешённой изолированной проверке принять native external route. **Concurrency QA73 повторять не требуется.**

Это список недостающих входов, не запрос на запуск. Машинная форма: [QA743-COMMERCE-MISSING-INPUT.json](QA743-COMMERCE-MISSING-INPUT.json).

## Основные byte pins

Все строки приложения ниже совпадают в QA65 inner, QA72 ZIP и QA73 ZIP; test adapter выделен отдельно. Полные 40 source pins и parent archive/commit — в route map.

| Файл | Байт | SHA-256 |
|---|---:|---|
| `public_html/index.php` | 59654 | `3c5bf4e7507b0663473fa7c6bbae3f634740cfdd5cb884b19dcda9e8c4f0b21a` |
| `public_html/lib/VsPublicBrowse.php` | 7927 | `cd2ee989336725dc9f544668ff57da34c0c76760af2a9905d70beb8d0ae7b37c` |
| `public_html/api/v7/shop.php` | 72158 | `70b3c9e9c57b7c518bbc6ecb3e9ccdf834b7111d11d414b28b830325bd888887` |
| `public_html/api/v7/_shop_lib.php` | 57717 | `f0c4d3192430e6eb7c372dc8eb26e9dafc606669685d03dba715cc3b4b257076` |
| `public_html/api/v7/admin-dash-shop.php` | 8418 | `341291d490acdd2ba44ed02ee90aa63e846169be97b975f2f847538bb10d52af` |
| `public_html/lib/dash/VsDashShop.php` | 115023 | `7439c36a624bb59097c94be56ea35ea3eb575a2e096701046b3ddbb25dc300f6` |
| `harness/shop_front.php` | 1100 | `a48e96b3b556c93a949f235967397e07de558071d60859fadffe9dac9efd2056` |
