# QA74-18 · направление 3 · GROWTH-01

**OPEN; готовность полного прогона BLOCKED. Статическая сверка исходников PASS.**

Среда: чтение закреплённых GitHub-исходников и проверенных локальных артефактов. Время сверки: **06.12.2026 09:39:36 МСК**. Агент `/root/qa18_growth`. Новых сценариев, SQL, браузерных действий, изменений продукта, GitHub и Timeweb — **0**. Timeweb **HOLD**. ACT-01 сохранён; ADSRC-01 этим направлением не запускался.

Базовый кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`: **141/141** локальных файла совпали с закреплённым манифестом, дерево SHA256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`. Эталон `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`. Опорная сводка QA74-17 `29be55d76bd8f7ee756483194b1b7047f17d1522`. Результат этого направления: `DELTA-MANIFEST.json`, `CANDIDATE-SCAN.json` и настоящий отчёт. Нового кандидата ещё нет.

## 1. Предметная дельта следующего кандидата

Восемь файлов отсутствуют в базовых141. Получены именно их тела на закреплённой ревизии; SHA256 вычислен по точным байтам, Git blob SHA совпал с GitHub. Все ссылки ниже используют [закреплённый эталон](https://github.com/Garik1974/COPY-VikSale/tree/00d76fdd0c078e675ad673cdfffe02339e819c48); полные ссылки каждого файла есть в JSON.

| ADD точного оригинала | SHA256 | Git blob SHA1 |
|---|---|---|
| `assets/js/vs-stat.min.js` | `924736ce6b1553a901ee264b4b535c54de66a7671c2b65fe3702bde617a69b99` | `e3a7b17a85f9427e4fcec72646439cccaa875989` |
| `public/st.php` | `e99629ea20f3f97eb49bdd376e93be1ea6525fe8da1611145713037057333b35` | `2062a9fbbf7368e61383b9be3ef9bdeae399f160` |
| `lib/growth/Core.php` | `6c38186da2ac3117ccfd9c7692c9595547becbaec12e4e2a2df8329112b8703a` | `020174acd982780b377117161533df22ad056c50` |
| `lib/growth/Stat.php` | `a59ce9bb4ae8e2152f7eeb67c3b6f920d06473d17059a845b70bf67c4eda4f2b` | `0b7455c6ab77453f0ab5901b7012e7b8ff8d2948` |
| `lib/growth/Social.php` | `bef8828114ae30341677946d8fea8f352583088ecdcf7c629af10ce2444cbf3c` | `384196582fbe96ada4851477aa0094474f7f6711` |
| `lib/growth/Yandex.php` | `dea59a336141b818fa353d10865a00ce9f01dd96055e657ecb6d6a77cadd44e2` | `4392a190ac9bc71dcdbfdf257d715d307451cdf8` |
| `cron/_boot.php` | `3e5a40f106c2e2a0114e048c3299b6b7c73ef14f3e201530971c9a924eb1904f` | `455e517d7e00f832d7a9e55da00a622789543a3d` |
| `cron/growth-stat.php` | `ba612da2abf683586d232129e9cb1be75ade1caaa124fec5b418ac9ebf85b347` | `9f4a9a4ff3b6a169f21b0959d0baa2798042504c` |

Роли: `vs-stat.min.js` — браузерный счётчик; `public/st.php` — самостоятельный приёмник; `Core/Stat` — настройки, токен, агрегатор и уборка; `Social/Yandex` обязательны в `cron/_boot.php` как подключения, хотя их внешние операции не вызываются выбранным stat-маршрутом; `_boot/growth-stat` — штатная CLI-цепочка.

**Эти8 файлов не образуют готовый сквозной пакет.** [Пакетная инструкция подключений](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/57_%D0%A1%D0%BE%D1%86%D1%81%D0%B5%D1%82%D0%B8%2C%20%D0%AF%D0%BD%D0%B4%D0%B5%D0%BA%D1%81%20%D0%B8%20%D1%81%D1%87%D1%91%D1%82%D1%87%D0%B8%D0%BA/1_%D0%A4%D0%B0%D0%B9%D0%BB%D1%8B_%D0%B4%D0%BB%D1%8F_%D1%81%D0%B0%D0%B9%D1%82%D0%B0/patch/EDITS_hooks.txt), пункты4–5, прямо задаёт отдельные bootstrap, head и consent-подключения. [Отчёт исходного проекта](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/docs/project/checks/RECOMMENDATIONS_IMPLEMENTED_2026-11-24.md) также фиксирует, что установленный скрипт не был подключён в шаблоны, флаги/cron не включались.

| Связь | Проверено | Конкретный вход к принятию |
|---|---|---|
| Bootstrap | В `bd2e682af2a5d2f3923d5d9a2d6b72b39fadf4e50852eeb18b301ee5306b3ea3` нет загрузки Core/Stat | Узкий diff `bootstrap.php`, сохраняющий текущие auth, роли, ACT-touch и маршруты |
| HTML head | Реальный общий `<head>` — `lib_layout.php::vsPage`, после `$headExtra`; `_header.html` — шапка внутри body | Guard по `growth.stat_collect`, native `vsgStatToken()`, meta `vs-st`, deferred точный JS; heartbeat при необходимости из одной настройки |
| Сохранение принятых правок | Кандидат `lib_layout.php` SHA `6a5ffd04fcf913d986b8cffc618a7e97735cd1806036eee76d3250afdfde5579`, оригинал SHA `407927a4be9f92131b7353667056adca058ae1f0afae124f3cf39d35a8762bbe` | Не заменять файл целиком; отдельный будущий diff. Главная в `index.php` выдаёт отдельный HTML и не покрывается одним изменением `vsPage` |
| Согласие | Полный141-скан не нашёл `window.VS_CONSENT` producer, `vs_cc`, токен или tracker-meta | Закреплённый настоящий экран выбора и связь его сохранённого состояния с `VS_CONSENT.analytics` либо штатной cookie; default=false, отзыв до следующего события |
| `/st` | В просмотренных оригинальных `index.php` и `.htaccess` нет маршрута; `.htaccess` отсутствует в141-манифесте | Конечный изолированный маршрут POST `/st` к exact `public/st.php` до bootstrap, без изменения проверки Origin |
| Флаги | `feature()` этого bootstrap читает `vs_settings` по `feature.*` | В новой фикстуре фактические `feature.growth.stat`, `feature.growth.stat_collect`, `feature.growth.stat_time`; файл `flags_growth.php` сам по себе их не включает |

Оригинальные [api/v7/lk-settings.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-settings.php) и [lib/VsConsents.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/VsConsents.php) найдены: они содержат журнал/чтение `cookie_analytics`, штатные проверки и действия отзыва. Однако просмотренные файлы не производят значение для браузерного счётчика, а в141-кандидате их нет. Это **не основание автоматически добавлять весь модуль настроек**: ещё нужны его маршруты, зависимости и контракт схемы. Точный рабочий consent producer/bridge остаётся **не найденным**. Демо57 не заменяет его: демо подменяет `sendBeacon` и использует демонстрационную метку.

## 2. Приём данных и собственное локальное хранилище

[Точный tracker](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/assets/js/vs-stat.min.js) сразу завершает работу при truthy `navigator.webdriver`. [Приёмник](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/public/st.php) отдельно отклоняет bot/headless/пустой или неприемлемый User-Agent. Поэтому исправление запуска ChromeDriver само по себе **не делает** этот браузер допустимым положительным источником GROWTH. Нужно выбрать реально совместимый изолированный браузерный путь и сохранить native-фильтры. Подмена webdriver, UA, `c`, токена или событий не является исправлением тестовой обвязки.

Приёмник проверяет точный непустой Origin `https://cc131013.tw1.ru`, `Sec-Fetch-Site=same-origin`, POST, тело≤4096байт, 1..20событий, native HMAC-токен не старше12часов и не более60секунд в будущем. Штатный ответ204 используется и при отбрасывании, поэтому **204 не доказывает запись**. Каноническое имя должно быть связано только с закрытой тестовой фикстурой, с доказанным отсутствием внешнего выхода.

Нужна квитанция собственного заранее созданного каталога `VS_STAT_DIR` вне webroot и единого эфемерного `VS_STAT_KEY` длиной≥32байт в разных HTTP и app/cron окружениях. В доказательствах — только длина/совпадение/границы, без ключа. Важна последовательность: cron открывает `vsg-stat.lock` **до** `mkdir`; отсутствующий каталог может закончить программу кодом0 до подготовки.

Проверяемые входы: свежий `collect.on`≤1800секунд, отсутствие `full`, `cap.mb` из native настройки (1..200MiB, fallback20), текущая московская соль32байта, общий rotation lock. Приёмник сам ставит `cv=1`; `vh` появляется только для фактического согласия. `localStorage.vs_st_m` хранит месяц только при согласии, без постоянного visitor-ID. Фиксация и очистка должны охватить spool `.log/.work`, соли, lock/collect/cap/full, replay-маркеры своей БД и собственные session/cache-пути. Сырые IP, полныйUA и ключи в отчёт не включаются.

## 3. Полная cron-цепочка и схема

`growth-stat.php → _boot.php → api/v7/_lk_common.php → bootstrap.php`; далее обязательные `Core/Social/Yandex/Stat`. Существующие141-зависимости — `VsPublicBrowse`, `prices-tariff`, `VsBonusRead`; условно присутствующие `VsOwnerCfg` и `VsMailSystem` сохраняются. Их точные SHA и локальные источники приведены в `retained_dependencies` JSON. Наличие объявленных функций HTTP/mail не даёт разрешения их вызывать; внешний выход будущего теста должен быть закрыт отдельно.

В141 отсутствуют условные `lib/bots/VsBots.php`, `VsBotReport.php`, `registry.php`. Оригиналы найдены и захешированы в manifest, но **не включены молча в минимальные8ADD**. Их добавление вводит registry, shutdown-report, таблицы и дополнительные ветви. Для кандидата с ботами нужно принять этот дополнительный состав явно. Описания пакета57 требуют реестр56; минимальный счётчик и полная приёмка пакета56/57 — разные доказуемые объёмы.

Нормальная ветвь обновляет collect/cap/full и агрегирует закрытые UTC-минуты. Приёмник и rotation разделяют lock. Агрегаты и replay-marker фиксируются одной транзакцией; `.work` удаляется послеCOMMIT. В **00:00–00:14МСК** cron дополнительно запускает cleanup; если включён `growth.stat_users`, ещё и users/subscriptions за вчера. Безопасно молча отбросить эти ветви из требования «полныйcron» нельзя.

Все8 CREATE прежней модульной фикстуры заново проверены как точные подстроки [growth57_install.sql](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/57_%D0%A1%D0%BE%D1%86%D1%81%D0%B5%D1%82%D0%B8%2C%20%D0%AF%D0%BD%D0%B4%D0%B5%D0%BA%D1%81%20%D0%B8%20%D1%81%D1%87%D1%91%D1%82%D1%87%D0%B8%D0%BA/1_%D0%A4%D0%B0%D0%B9%D0%BB%D1%8B_%D0%B4%D0%BB%D1%8F_%D1%81%D0%B0%D0%B9%D1%82%D0%B0/sql/growth57_install.sql), SHA файла `7efc8420bf4cd0ba814bdf4fcf5b641aa0b7fb4d4e7e8c1813bff5b24c21a5c6`. Они совместимы с текущими Core/Stat и читателемП59: section `VARCHAR(24)` допускает `_consented`; `vsg_stat_day` имеет PK(day,section), unsigned `sec/visitors`; `vsg_stat_vis` — PK(day,section,vh); `vsg_stat_pv` — BINARY(8)PVID, t0/sec_used и индексday. DDL не выполнялся.

| Таблица | SHA256 точного CREATE | Граница |
|---|---|---|
| `vsg_settings` | `853a24f6f5a3f32843af2641b2d5df1b6bbc70c75e2ca6211e53d7e9ae722569` | основная8-табличная фикстура |
| `vsg_log` | `690626cb310370dc7abad3d6ea835031b5b2b75800cfc275cba7cf742cf74c7c` | дополнительная ветвь cleanup |
| `vsg_social_queue` | `b532651319349814e1aef16d83bd9cf733ab371bdb61a917c5c394e109ea93e1` | дополнительная ветвь cleanup |
| `vsg_metrika_src` | `0d8d260932e804fb34cc2c8d6a1ee4ceaa43b59ccf3a3f5eb7886597ebc147e5` | дополнительная ветвь cleanup |
| `vsg_metrika_goals` | `ee308169a075a86425a4a10433faeb8e5e9bcc1949616a7f7a086373550dfd12` | дополнительная ветвь cleanup |
| `vsg_direct_daily` | `d8450b4d382e493d7cd3b46c02a3f005db91e21d76b2b507a817e59927c7304f` | дополнительная ветвь cleanup |
| `vsg_stat_day` | `7810634155c1c9371b19929fd4bcfccfd43ac14d349da3c06eca2d9c8187cd10` | основная8-табличная фикстура |
| `vsg_stat_vis` | `f2517cc2b40d58f7e571ce5af4a4060a9b850553b53e66a71a64e524cb9c6978` | основная8-табличная фикстура |
| `vsg_stat_pv` | `7d949919589e5612f2834fbf78fea7561b86bd8e30ac194075be06dd4c321f65` | основная8-табличная фикстура |
| `vsg_stat_game` | `4bc82d77f061ca1e0bc165b76e9ce4e2c4134ced09e576a3d9050550e78b5b57` | основная8-табличная фикстура |
| `vsg_stat_src` | `bfcf3aa6924eca875bddc9596335a6739b3a291a76ed00c056b8c139a55c1a3f` | основная8-табличная фикстура |
| `vsg_stat_pages` | `bef914302d256a26198468c4fe09ab537ec198eceb019bc7c30223e25552d2e1` | основная8-табличная фикстура |
| `vsg_stat_users` | `0019c74eeb323466eef49ab663358f74f1df0ab4bc1581176dbe31b4b20e66b9` | дополнительная ветвь cleanup |
| `vsg_stat_subs` | `d87d7b04f664641ec856c6545f30ccc4bff53256d988f2348d78693d092b6f5c` | дополнительная ветвь cleanup |
| `vsg_stat_health` | `3650d2258ca07f2b8ebb5fdf302cc063acb29c34ec21aaad625b17c17e97eed3` | основная8-табличная фикстура |

Последние7 дополнительных таблиц нужны ветви cleanup сверх прежней8-табличной фикстуры. Для users-rollup исходные SQL ещё читают `users.deleted_at/created_at/last_seen_at/account_type/business_since`, `vs_vip_subscriptions`, `vs_follows`, `vs_follows_log`, `vs_consents`. Отсутствующий SQL штатно может попадать в список missing; это не подтверждает полноту данных. Полные исходные контракты этих дополнительных входов и конечная схема будущего сценария требуют принятия. Восьми прежних CREATE недостаточно для всех ветвей; импортировать весь пакет SQL с посторонними seed/интеграциями не предлагается.

## 4. Что уже доказала синтетическая фикстура

Прогон **47584248654**, первичный результат `c98be3bc81e245471d2b907b3efc5f6215db4e60`, **06.12.2026 02:47:55МСК**: PHP8.3.6 CLI, MySQL8.0.46 через UNIX_SOCKET, отдельная синтетическая БД. Источники `Core.php`, `Stat.php`, `VsDash.php`, `config59.php` совпали с заново прочитанными оригиналами и текущими retainedP59-файлами.

Подтверждён **модульный PASS**:3точных JSONL-файла → nativeaggregate;5pv/5tm; `_consented` pv3, visitors2, sec180; `_all` pv5, visitors3, sec390; nativeaverage=**90секунд**. Повторная обработка3файлов не изменила агрегат. Фикстура проверяла отделение анонимного/legacy/отозванного request от согласованной когорты.

Первичка прямо говорит `application_bootstrap_loaded=false`, `native_http_receiver_executed=false`, `application_candidate_acceptance=false`. Там не было браузера, настоящего выбора согласия, `/st`, полной cron-обвязки, API или DOM. Её вымышленные `cv/vh` нельзя переносить в сквозной сценарий как доказательство согласия. Фиксированный день **06.12.2026** не подменяет день будущего native«Сегодня». **90секунд сохраняются как результат старого модуля; значение нового сквозного теста должно следовать из фактически принятых native-событий.**

## 5. Признаки успеха доП59

Дорабатывать/дублировать reader не требуется. Exact [config59.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/dash/config59.php) читает `SELECT sec, visitors FROM vsg_stat_day WHERE day=:day AND section='_consented'`. Exact [VsDash.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/dash/VsDash.php) при трёх включённых growth-флагах возвращает `round(sec/visitors)` только при visitors≥1 и sec≥0. Иначе `null/unavailable`; числовой0 допустим лишь при реальной согласованной когорте и нуле секунд.

Штатный dashboard API `/admin2/api/dash?action=today` ведёт к [api/v7/admin-dash.php](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/admin-dash.php) и `vsdToday($A)` с обычным входом/ролью. Сохраняется15-секундный кэш по роли+сотруднику. Сопоставляются один московский день, SQL когорта, `avg_time_sec`, `avg_note`, `data_status.avg_time_sec='ok'`, затем [DOM-плитка](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/admin2/assets/vs-dash.min.js) «Среднее время на сайте»: значение `N мин SS с` и nativecaption. Не сравнивать свежийSQL со старым cachedответом. Будущая квитанция должна связать событие, append, aggregate, SQL/API/DOM и очистку, с неизменностью SHA.

## 6. Открытые входы и следующий шаг

| Вход | Что отсутствует | Владелец и минимальное действие |
|---|---|---|
| Consent bridge — первый блокер | Рабочий source+hash настоящего выбора и передачи его счётчику | Интегратор/владелец: принять точный источник или отдельно согласовать узкую новую интеграцию. Автоматически считать согласие данным нельзя |
| Допустимый браузер | Positiveпуть, совместимый с webdriver/UA-фильтрами | Владелец/интегратор: выбрать подлинное взаимодействие в закрытой среде; агент сверяет исходные условия без обхода |
| Next-candidate binding | Принятый diff8ADD+bootstrap/head+/st, конечное деревоSHA | Интегратор: собрать отдельный кандидат после принятия состава, сохранив текущие layout/ACT/accessправки |
| Privateenv/schema | Квитанции пути/ключа/флагов/временной ветвиcron/SQL/роли | Исполнитель отдельного теста: проверить собственную новуюБД, namespace, права и DDL, без рабочих настроек |
| End-to-end evidence | Один native event через receiver→cron→SQL/API/DOM и cleanup | Отдельный будущий разрешённыйGROWTH-прогон; старую фикстуру не подставлять |

Сначала закрывается consentbridge вместе с выбором допустимого браузера: ни сборка8оригиналов, ни успешныйChromeDriver не могут создать отсутствующую законную связь пользователя с событиями. Предметная дельта и hashes готовы для рассмотрения; интеграция не применялась.

## Первичные доказательства и пределы проверки

- [primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-positive/NATIVE-METRIC-CASE.json) — SHA256 `5824bd3b2e495c6514f7a53bd4c79d7b72f664426bcd3e4fb991005ccc56bbae`.
- [plan](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c29b64f74c22d48e76c36bba3b5cb381f42616b5/reviews/qa74-9-20261206/metrics/ISOLATED-TEST-PLAN.json) — SHA256 `5a16580452ed16a8acd5389552dfd8e1231bf451478978393368e3bdc8fbc689`.
- [schema](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/faa78a3097c5f0344766952befcdf0f6eee362c1/reviews/qa74-10-20261206/metrics/inputs/SCHEMA-BLOCKS.json) — SHA256 `54c1c234aef432c395b2c24982c4f48d9c303c01ccf941e783ba2fbc2e3fd7d1`.
- [qa7417_preserved](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-17-20261206/GROWTH-READONLY.json) — SHA256 `308167c647a6f0fe89f0ef1203426ca45c6940004882e9f82866aeedf507d56b`.
- [qa7417_primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-EXECUTION.json).
- [qa7412_open_inputs](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/faa78a3097c5f0344766952befcdf0f6eee362c1/reviews/qa74-12-20261206/QA7411-OPEN-INPUTS-SOURCE.json).

Две попытки recursive-tree GET GitHub завершились `Transport closed`; тела перечисленных исходников получены отдельно и проверены по Git blob. Ещё один fetch исторического baseline-report завершился `RemoteProtocolError`;141-файловая проверка выполнена по уже закреплённому локальному манифесту. Полнота отрицательного поиска заявляется для **141 кандидата**, а не для всего дерева эталона. Время новых runtime-наблюдений отсутствует, потому что новыхruntime-действий не было.
