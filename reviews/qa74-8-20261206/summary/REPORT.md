# QA74-8 · Направление 2 — native summary П55

**Source-supported добавление GET summary подтверждено в 002: 11 выбранных шагов PASS на отдельной fresh synthetic DB. Handler, авторизация и роли не изменены. Явный Cache-Control private отсутствует и остаётся BLOCKED.**

## Фактический результат 002

Native account link клиента вызвал GET summary HTTP200 и показал shops=1. Guest и staff-only получили 401 AUTH, POST — 405 METHOD с Allow GET. Чужой UID в query проигнорирован: собственный shops1 сохранился при SQL shops другого пользователя0. Применённая асимметричная follow fixture не меняет auth/roles; чтения не изменили её строки. Cache-Control фактически равен no-store, private=false.

Исполнение: `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`, application tree `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`, Actions `47576743571`, 06.12.2026 01:25:42–01:26:00 МСК. Полная авторская сверка первички, отдельные PASS/BLOCKED, hashes и пределы — [RUNTIME-RESULT.md](RUNTIME-RESULT.md) и [RUNTIME-RESULT.json](RUNTIME-RESULT.json). Общий aggregate002 имеет BLOCKED вне выбранной области; эта сверка не подменяет независимый отчёт device.

## Native источник и контракт

В QA74-7/003 `vAcc` вызвал `GET /api/v7/shop/summary` и получил 404. Caller находится в native `js/vs-shop.min.js`, строка 233; `get` использует обычный same-origin fetch. Native code независимо запускает `accOrders`, поэтому заказ прошёл при недоступных summary counters.

Совместимая реализация уже находится в закреплённом `api/v7/shop.php`: `vssA_summary`, строки 270–280; запись `$MAP['summary']`, строка 588; GET-only guard, строка 598. Handler получает UID через `vslUid/currentUserId`, не из query, и использует подготовленные собственные user/buyer предикаты.

Wire JSON — непосредственно `{counts:{...}}`: `vslOk` выводит переданный массив. Только native JS wrapper называет этот parsed body `r.data`, поэтому client читает `r.data.counts`. Counts: `orders`, `purchases`, `shops`, `returns`, `favorites`, `wait_review`, `feedback`; последние два равны. Orders — активные собственные checkout orders; purchases — позиции завершённых заказов; shops — **подписки `vs_shop_follows`, не принадлежащие пользователю магазины**. Остальные определения и исходные SHA закреплены в [SOURCE-PINS.json](SOURCE-PINS.json).

В `lib/VsPublicBrowse.php` добавлен только `'summary'` в конечный `$shopRead` рядом с orders. Обычный API метод остаётся GET; POST/HEAD/прочие методы получают 405 до handler. Сохранены остальные маршруты QA74-7. Обработчик по-прежнему проверяет клиентскую сессию; staff session не считается автоматически customer session.

## Асимметричная синтетическая фикстура

Установлены реальные source IDs: customer user32002, seller user32001, company32001. Предлагавшийся устно company32010 в закреплённом seed отсутствует и не используется. DDL `vs_shop_follows` имеет PK `(user_id,company_id)` и обычный created_at default.

Только в отдельной summary DB после проверки seed IDs и нулевого исходного follow count root добавляет:

```sql
INSERT INTO vs_shop_follows (user_id, company_id) VALUES (32002, 32001);
```

Это подписка существующего клиента на существующий магазин. После неё собственное `shops=1`, у другого существующего пользователя `shops=0`. Query `uid=32001&user_id=32001&buyer_user_id=32001` в клиентской сессии должен сохранить собственный `shops=1`; сравнение 1≠0 доказывает конкретную границу UID и не выдается за проверку на двух пустых ответах. Новый логин другого пользователя, роль или auth fixture не создаются.

Строгие before/after SQL критерии, нормальный guest/customer/staff-only, native account link, отказ POST и неизменность бизнес-таблиц перечислены в [TEST-CONTRACT.json](TEST-CONTRACT.json). SQL-файл [synthetic-summary-follow.sql](synthetic-summary-follow.sql) не применяется при несовпадении исходных IDs или freshness. Нет INSERT IGNORE и автоматического удаления конфликтных данных.

## Cache-Control: проверять обе части отдельно

В исходнике handler задаёт `private, no-store`, затем вызывает `vslOk`. Native `_lk_common.php:21–26` в `vslJsonHeaders` повторно устанавливает `Cache-Control: no-store`; `vslOk` вызывает его перед выводом JSON. Это source-level причина ожидать потерю явного `private` при стандартной замене заголовка.

В 002 runtime измерил `no-store` и `private` раздельно: `no_store=true`, `private=false`. `no-store` не переименовывается в успешную проверку наличия private. Сохранён отдельный **BLOCKED native header contract** и фактический PASS GET/UID/методов. Common и handler в этом направлении не исправлены; cookies и auth values не экспортируются.

## Границы

QA74-7 сохранён read-only. Исполнение и публикация — root. Владелец направления подготовил изменение и провёл авторское чтение фактических квитанций, не создавая нового запуска. Установок, внешней почты, платежей и Timeweb запросов нет. Узкий runtime не повторяет прежние большие QA-наборы или полный заказ QA74-7/003. Штатный staff prerequisite использует прежнюю явно заданную moderator/password/own OTP policy и не закрывает исходную политику нового устройства.
