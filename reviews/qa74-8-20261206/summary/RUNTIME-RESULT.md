# QA74-8 · Native summary: фактическая регрессия 002

**11 выбранных шагов — PASS: GET summary дошёл до существующего native handler, штатный клиент увидел собственный счётчик, guest и staff-only получили 401, POST получил 405. Явный `Cache-Control: private` остаётся BLOCKED.** В ответе измерен `Cache-Control: no-store`; отсутствие private не включено в число одиннадцати успешных шагов.

Это авторская проверка первичных квитанций владельцем направления `/root/quote`. Исполнение выполнил root на общем изолированном runner; независимая сверка `/root/device` оформляется отдельно. После результата не изменялись диспетчер, handler, common, probe или фикстура и не запускались новые проверки.

## Исполнение, среда и источник

- [Actions run 47576743571](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47576743571), последовательность 002.
- Execution commit: `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`.
- [Коммит первички](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/tree/31dcc4785823ee4faabbd157b32e829148c6b627): `31dcc4785823ee4faabbd157b32e829148c6b627`.
- Измеренный application tree: `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`, общий с candidate-race. В нём два изменения относительно QA74-7: guard позднего repaint и конечная GET-запись summary.
- Bundle: `d189a54e0a8e49a18fdba63b5a3201bc113c9251a1c1ab7ec5f5ba9258dac2b1`.
- Время **06.12.2026, 01:25:42.729–01:26:00.568 МСК**; UTC первички переведён в UTC+03:00.

Предустановленная среда: Ubuntu 24.04 image `20261129.29.1`, PHP CLI/CGI `8.3.6`, MySQL `8.0.46-0ubuntu0.24.04.5`, Chrome/ChromeDriver `158.0.8127.88`, Python `3.12.3` и стандартная библиотека. Установок — 0. Summary имеет отдельную свежую private DB, отличную от обоих race-стендов. Guest, customer и staff используют три отдельных пустых профиля. Customer и staff вошли штатными формами с локальным приёмником кода; готовые session не подставлялись.

Первичный `scenario.sources.candidate_tree_sha256` равен `62e63930…` и совпадает с `aggregate.cases[].candidate_tree_sha256` для summary. Дополнительно сверены bundle/manifest и проверка всех 141 файлов после исполнения относительно объявленного case candidate. Первичка не редактировалась.

В `lib/VsPublicBrowse.php` исполнено только добавление `'summary'` в конечный список GET-операций. SHA файла — `b6635b9063b705470dd74da63df16d1a22e22206d326ff373332045694d5bfe4`. Native `api/v7/shop.php` и `_lk_common.php` сохранены: SHA `70b3c9e9c57b7c518bbc6ecb3e9ccdf834b7111d11d414b28b830325bd888887` и `78ac37139fbe22f6cd71710d7811831b1bc0c39b1918e1783df9e1efecdb5b8e`. Изменение `vs-shop.min.js` относится только к направлению гонки; summary caller и контракт счётчиков не переписаны.

## Фактические шаги

| Шаг | Статус | Наблюдение |
|---|---|---|
| Fresh asymmetric fixture | PASS | Существуют два source user ID и одна компания; создана одна разрешённая synthetic follow-строка |
| Guest GET | PASS | HTTP 401, `AUTH`, counts отсутствует |
| Клиентская native форма | PASS | Пустой профиль, подготовленного session нет |
| Native вход клиента и витрина | PASS | Code autosubmit, серверная сессия и native me HTTP 200, локальная доставка |
| Native account UI | PASS | Штатный account link вызвал GET summary; HTTP 200, верхний ключ `counts`, видимый shops=1 |
| Чужой UID в query | PASS | Ответ остался собственным: shops=1 при SQL shops другого пользователя=0 |
| Customer POST | PASS | HTTP 405, `METHOD`, `Allow: GET`, counts отсутствует |
| Штатная форма сотрудника | PASS | Отдельный профиль, утверждённая роль moderator |
| Native password/OTP/session сотрудника | PASS | Пароль и собственный OTP, защищённый документ; локальная доставка |
| Staff-only GET | PASS | Customer identity отсутствует; summary HTTP 401 `AUTH`, counts отсутствует |
| Business read postconditions | PASS | Follow rows=1, own=1, other=0; чтения не изменили подписки |

Wire body имеет ровно верхний ключ `counts`. Значения: `orders=0`, `purchases=0`, `shops=1`, `returns=0`, `favorites=0`, `feedback=0`, `wait_review=0`. Native JS получил эти данные собственным вызовом и показал shops=1. Внешняя data-обёртка в JSON не придумывалась: `r.data` создаёт native клиентский wrapper.

Асимметрию обеспечивает ровно одна строка `vs_shop_follows(user_id=32002, company_id=32001)`, внесённая только в fresh summary DB после проверок источника и freshness. SHA применённого SQL — `fe49d451a24a939ac4a2ed6deac91563e2b7c75a92f279f0441c7968cd5d1169`. У существующего другого пользователя 32001 подписок 0. Запрос с `uid=32001&user_id=32001&buyer_user_id=32001` сохранил собственный результат 1. Таким образом, конкретная проверка session UID опирается на 1 против 0; остальные шесть нулевых счётчиков не выдаются за покрытие всех ветвей жизненного цикла заказов.

## Открытый header contract

Фактический native ответ: `Cache-Control: no-store`; `no_store=true`, `private=false`. Статус **BLOCKED_NATIVE_HEADER_CONTRACT_GAP** сохранён в первичке отдельно от PASS route/UID/role/method regression.

Это совпадает с закреплённым исходником: `vssA_summary` задаёт `private, no-store`, затем `vslOk` вызывает `vslJsonHeaders`, который заменяет значение на `no-store`. Отсутствие private не исправлялось в общем writer или handler в ходе этого направления. Следующий узкий шаг — отдельное source-supported исправление native header contract и проверка только заголовков; измеренный кандидат 002 остаётся неизменным.

POST проверен фактически. HEAD и другие методы описаны только по source guard и отдельно не выполнялись. Успешный staff prerequisite использует прежнюю явно заданную тестовую политику moderator/password/own OTP; исходная новая-device/owner-OTP политика этим не подтверждена.

## Сохранность и область PASS

После сценария подтверждены 141 exact file, включая synthetic WebP, unknown includes=0, fatal requests=0, пустые safe PHP diagnostics и gateway errors. У всех трёх browser profiles native JS errors пусты. Cleanup завершён. Заказов, позиций, checkouts и резервов — 0; полный заказ QA74-7/003 не повторён.

Browser HTTP receipts не усечены: guest 52, customer 68, staff 67 строк. Ожидаемые 401/405 входят в отрицательные проверки доступа/метода. Кроме них остаются auth/favicon 404, перечисленные в [JSON](RUNTIME-RESULT.json). Нет заявления об успешности всех сетевых запросов или полной комплектности оформления.

Общий aggregate 002 остаётся BLOCKED из-за другого кейса вне этой авторской области. Отдельно открыты явный private, исходная device policy и Timeweb **HOLD**. Внешней почты, реальных платежей, production data, Timeweb запросов и установок ПО — 0.

## Первичная квитанция

[summary/QA748-SCENARIO.json](../evidence/002/summary/QA748-SCENARIO.json): **143375 байт**, SHA-256 **`d9a3c6b6ca166572889ec649b9ed9b0f38936784ecba3eb8ce5af392d4405102`**. Локальные байты повторно сверены с [aggregate](../evidence/002/QA748-REGRESSION.json) и [persistence manifest](../evidence/002/PERSISTENCE_MANIFEST.json), а принадлежащие направлению входные файлы — с исполненным bundle.

Полные выбранные facts, безопасные результаты HTTP, checks, pins и пределы проверки — [RUNTIME-RESULT.json](RUNTIME-RESULT.json). Эта авторская сверка не подменяет независимый отчёт device.
