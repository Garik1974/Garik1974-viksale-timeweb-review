# QA74-8 · Гонка toCart: фактическая регрессия 002

**PASS в выбранной области: настоящие быстрые клики воспроизвели дефект на исходнике и прошли на исправленном кандидате.** На исходнике приложение завершило переход с ошибкой; PASS этого кейса означает успешное воспроизведение ожидаемого дефекта. Сам исходный DOM probe имеет статус BLOCKED.

Это авторская проверка первичных квитанций владельцем направления `/root/quote`. Общий запуск выполнил root. Она отделена от независимой сверки `/root/device`; дополнительного запуска, изменения кандидата или probe при составлении отчёта не было.

## Закреплённое исполнение

- [Actions run 47576743571](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47576743571), последовательность 002.
- Execution commit: `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`.
- [Коммит первичных результатов](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/tree/31dcc4785823ee4faabbd157b32e829148c6b627): `31dcc4785823ee4faabbd157b32e829148c6b627`.
- Исходное дерево QA74-7: `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`.
- Измеренный кандидат QA74-8: `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3` — два заявленных изменения, guard гонки и GET summary; остальные 138 application files совпадают с QA74-7. Синтетический WebP закреплён отдельно.
- Исполненный bundle: `d189a54e0a8e49a18fdba63b5a3201bc113c9251a1c1ab7ec5f5ba9258dac2b1`. Байтами проверено совпадение обоих авторских файлов кандидата, probe и summary fixture с членами этого bundle.

Время **06.12.2026 МСК**: baseline `01:25:01.409–01:25:29.703`; candidate `01:25:29.782–01:25:42.644`. Это перевод UTC первички в UTC+03:00, а не время повторного запуска.

В первичном `scenario.sources.candidate_tree_sha256` baseline имеет `8f5550de…`, candidate-race — `62e63930…`; оба значения совпали со своими `aggregate.cases[].candidate_tree_sha256`. Дополнительно сверены bundle/manifest и проверка `source_after_run` всех 141 файлов против `DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA`. Первичка не редактировалась.

Среда: предустановленный Ubuntu 24.04 image `20261129.29.1`, PHP CLI/CGI `8.3.6`, MySQL `8.0.46-0ubuntu0.24.04.5`, Chrome и ChromeDriver `158.0.8127.88`, Python `3.12.3` со стандартной библиотекой. Установок ПО — 0. Для каждого кейса создана отдельная свежая private DB и отдельный пустой Chrome profile; fingerprints БД различаются. Обычный клиентский вход прошёл через native форму и локальный приёмник кода. Сеансы не подставлялись. Chrome работал внутри disposable owned GitHub VM с выключенным собственным sandbox; защита всего хоста этим не заявляется.

## До и после: измеренный порядок событий

Один W3C pointer-actions запрос содержит два native клика без task pause, ожидания ответа или внедрённого `.click()`. В обоих кейсах наблюдены ровно один `ADD_CLICK` и один `CART_CLICK` с `isTrusted=true`. Timing ниже имеет единую `document.performance` шкалу внутри соответствующего кейса; шкалы разных документов между собой не сравниваются.

| Наблюдение | Исходник | Кандидат |
|---|---:|---:|
| ADD_CLICK, мс | 981,8 | 828,6 |
| CART_CLICK, мс | 1113,0 | 850,8 |
| Фактический интервал кликов, мс | 131,2 | 22,2 |
| Конец cart-set, мс | 1092,9 | 936,8 |
| Начало связанного cart-count, мс | 1146,0 | 938,6 |
| Конец связанного cart-count, мс | 1253,7 | 1045,9 |
| Native add callback наблюдён, мс | 1260,7 | 1047,5 |
| Cart click раньше конца count на, мс | 140,7 | 195,1 |
| Native cart shell создан | Да | Да |
| Поздняя карточка перезаписала cart shell | Да | Нет |
| Корзина и кнопка оформления остались | Нет | Да |
| Native JS ошибка | `TypeError / NULL_PROPERTY_SET`, 210:226 | Нет |

Значение `inter_click_task_delay_ms=0` означает отсутствие намеренного ожидания между действиями. Оно не означает интервал 0 мс между наблюдёнными click-событиями: фактические интервалы приведены в таблице.

Count связан с единственным post-click cart-set условием `count.start >= set.responseEnd`. Затем проверено `CART_CLICK < count.responseEnd <= callback`. Initial boot count не используется для положительной оценки. Stale-render флаг появляется только после наблюдённого `[data-co]` shell, поэтому обычный переход от карточки к корзине не считается дефектом.

На исходнике cart shell появился на 1115,3 мс, затем на 1260,6 мс исчез и снова появилась `.vss-pp`; native `paintCo` упал на присваивании `box.innerHTML`. На кандидате callback завершился, но старый `paintProd` не затронул корзину: `[data-co]` и оформление сохранились, `.vss-pp` отсутствует. Это соответствует минимальному guard `main.contains(b)` и фактам [контролируемой проверки native handlers](UNIT-REGRESSION.json).

## Расчёт, запись корзины и границы результата

В каждом кейсе выполнены шесть шагов: обычная клиентская форма; native вход и витрина; native карточка; быстрый переход; public quote; SQL readback корзины. Все шесть шагов сценария — PASS, с описанным выше смыслом baseline reproduction.

На обоих стендах native quote вернул HTTP 200: SKU `32055`, qty `1`, items/total `1599`, скидка/promo/delivery `0`, stage `2`, COD доступен. В кандидате это совпало с native DOM корзины. SQL того же отдельного стенда подтвердил одну выбранную строку: customer `32002`, SKU `32055`, qty `1`, `seen_price_kop=159900`. Заказов, order items, checkouts и резервов — 0; оформление не выполнялось.

В каждом стенде после работы проверены **141 exact file**, включая отдельный synthetic WebP; unknown include и PHP fatal — 0, cleanup завершён. В кандидате native JS errors и gateway errors пусты. На исходнике сохранена ожидаемая ошибка приложения. Первичные browser HTTP журналы не усечены: 126 строк у baseline и 123 у candidate. У обоих остались 404 `/assets/auth-original/original-shell.css`, `/assets/auth-original/theme-button.js`, `/favicon.ico`, `/assets/img/favicon/favicon.ico`; данный PASS не закрывает комплектность этих ресурсов.

Один native fast pair на исходнике и один на кандидате подтверждают указанную гонку в измеренном порядке событий. Это не статистическая оценка всех сетевых расписаний и всех видов навигации. Полная цепочка заказа QA74-7/003 сохранена исторически и не повторялась. Общий aggregate 002 имеет **BLOCKED** из-за другого кейса вне этой авторской области; допуск на Timeweb остаётся **HOLD**. Исходная политика нового устройства и визуальная тема этим исправлением не принимаются.

## Первичка и авторская сверка

| Первичка | Размер | SHA-256 |
|---|---:|---|
| [baseline-race](../evidence/002/baseline-race/QA748-SCENARIO.json) | 116359 | `8dc9088956227cbf799d4be4e2d54e9611ab9339947b41f97bc1418f642c23f6` |
| [candidate-race](../evidence/002/candidate-race/QA748-SCENARIO.json) | 113433 | `64d00c5eeb298c7a8524f2ffa534b9ae3ccb8c8b04abbfa3a89ef3ca0e99ba5c` |

Локальные SHA/размеры повторно вычислены и совпали с [aggregate](../evidence/002/QA748-REGRESSION.json) и [persistence manifest](../evidence/002/PERSISTENCE_MANIFEST.json). Исходный JS имеет SHA `d10893b77bbbd8fd70d74b337add05e03c75f00e55d47226512df47f15bf5549`; исправленный — `1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c`; один и тот же probe — `48fe641e2f3362586d7d33343dee21dc5e5933bc94953a3566807c736fd1cb11`.

Полные выбранные facts, источники, интервалы МСК и явные ограничения сохранены в [RUNTIME-RESULT.json](RUNTIME-RESULT.json). Внешней почты, платежей, production data и Timeweb запросов в этих кейсах не было.
