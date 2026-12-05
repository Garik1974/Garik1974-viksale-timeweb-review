# QA74-8 — Магазин П55/П59

## Результат

**Два узких изменения П55 подтверждены настоящим Chrome: гонка быстрого перехода устранена, штатная сводка восстановлена с сохранением проверенных правил доступа.** П59 проверен после завершения загрузки и анимации: закрытое меню не перекрывает мобильный контент. Финальный отдельный П59-повтор прошёл также строгие постусловия шлюза и очистки.

Полный допуск кандидата остаётся **BLOCKED**, Timeweb — **HOLD**. Не установлены принятый визуальный эталон и зелёная тема, сохраняются отсутствующие ресурсы, неполные источники operational метрик, исходная политика нового устройства и шесть целевых условий Timeweb.

Кандидат опубликован в commit **34fd008722d29e4439fcf76f853f04951302b502**: [каталог кандидата](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/tree/34fd008722d29e4439fcf76f853f04951302b502/candidates/qa74-8-20261206). SHA-256 дерева 140 файлов: **62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3**. От QA74-7 отличаются ровно два файла; остальные 138 совпадают. [Опись](candidate/CANDIDATE-PINS.json), [дельта](candidate/QA748-DELTA.json).

Времена ниже приведены по МСК, дата исполнения — **06.12.2026**. Начальное измерение доступных компонентов: 2026-12-06T00:58:29.410+03:00; последняя браузерная квитанция: 2026-12-06T01:34:46.606+03:00.

## Исполнители и границы работы

Работали три субагента в две волны. Первая: quote — гонка, panel — оформление, device — происхождение политики. Вторая: quote — summary, panel — метрики, device — независимая сверка; panel отдельно проверил policy-документы device. Root собирал кандидат, выполнял интеграцию и публикацию. Один автор на файл; для каждой проверки с записью использована отдельная свежая БД. [Назначения](ASSIGNMENTS.json).

| № | Направление | Исполнитель | PASS/BLOCKED в указанной области | Доказанная область |
|---|---|---|---|---|
| 1 | Быстрая навигация П55 | quote | PASS | Два настоящих быстрых клика, воспроизведение старого дефекта, новый callback сохраняет корзину; quote и SQL сверены. |
| 2 | Сводка П55 и доступ | quote | PASS | Штатный GET подключён к существующему handler; native UI, guest/customer/staff-only и неверный метод проверены. |
| 3 | Оформление и мобильный П59 | panel | BLOCKED | Settled desktop/mobile PASS; готовое пустое Orders-состояние,18CSS,нулевое перекрытие. Принятый эталон/зелёная тема не установлены. |
| 4 | Источники показателей П59 | panel | PASS | Сверены 11 контрактов,14 таблиц и совместимый consent collector. Native Today сохраняет 1 ok и10 unavailable. |
| 5 | Происхождение политики нового устройства | device; cross-review panel | PASS | Документальная сверка происхождения и четырёх недостающих входов. Политика, роли, SQL и доставка этой ветки не изменены. |
| 6 | Независимая сверка и публикация | device; integration root | PASS | Независимые входные/фактические сверки, короткая регрессия, матрица и публикация с новым pin. Полный допуск не заявлен. |

PASS документальной сверки направлений 4/5 и независимой проверки не означает готовность всех метрик, исходной device policy или допуска Timeweb.

## 1. Быстрый переход в корзину

Причина найдена в штатном callback ACT.toCart: после cart-set и refreshCart поздний paintProd повторно рисовал прежнюю карточку, даже когда пользователь уже перешёл в корзину. Узкое изменение оставляет перерисовку только пока исходная кнопка находится в текущем main:

~~~diff
-toast('Товар в корзине');paintProd();
+toast('Товар в корзине');if(main.contains(b))paintProd();
~~~

Изменён только js/vs-shop.min.js: 138590 → 138610 байт; итоговый SHA-256 **1be1e99ff9c0046877e8abd8aa6a05288df7656c31509fa91754e68195b6b20c**. Не добавлены таймеры, задержки или иной расчёт корзины. Native cart-set, refreshCart, count, toast и обычное поведение при оставшейся открытой карточке сохранены. Контролируемая проверка extracted native handlers дополнительно охватывает неизменный обычный путь и отказ cart-set; она не заменяет браузерную квитанцию.

На двух отдельных свежих БД выполнен один и тот же probe: одна W3C pointer-команда с двумя настоящими trusted кликами, без ожидания между ними, без JS click, перехвата сети или подмены DOM/quote. Реальное окно гонки измерено по уникальной связанной паре cart-set/count и завершению native callback.

| Событие, мс одного документа | Прежний кандидат | Новый кандидат |
|---|---:|---:|
| Добавить | 981.8 | 828.6 |
| Перейти в корзину | 1113.0 | 850.8 |
| Завершение связанного count | 1253.7 | 1045.9 |
| Наблюдение native callback | 1260.7 | 1047.5 |
| Поздняя перерисовка | Да; корзина исчезла | Нет |
| Native JS ошибка | NULL_PROPERTY_SET / TypeError | Нет |

У baseline PASS означает **успешное воспроизведение дефекта**, а не корректную работу старой версии. У кандидата сохранены контейнер корзины и видимая кнопка оформления. Native POST quote вернул HTTP200, SKU32055, количество1, итог1599, stage2 и доступную оплату при получении. DOM и SQL той же БД совпали: одна выбранная строка, seen_price_kop=159900. Заказ не создавался.

Доказательства: [авторская сверка](race/RUNTIME-RESULT.md), [baseline](evidence/002/baseline-race/QA748-SCENARIO.json), [кандидат](evidence/002/candidate-race/QA748-SCENARIO.json).

## 2. Сводка П55 и правила доступа

В конечный список GET-маршрутов VsPublicBrowse добавлено только summary — существующий vssA_summary, vslUid и общий writer сохранены. Файл lib/VsPublicBrowse.php: 8177 → 8187 байт; SHA-256 **b6635b9063b705470dd74da63df16d1a22e22206d326ff373332045694d5bfe4**.

Для доказательной разницы пользователей в отдельной БД добавлена одна явно синтетическая подписка существующего customer32002 на company32001. Свежесть, существующие ID и отсутствие заказов проверены до INSERT. У текущего пользователя одна подписка, у второго — ноль. Это business fixture; роли, правила и подготовленные сессии не добавлялись.

| Проверка | Результат |
|---|---|
| Гость, GET summary | 401 AUTH, counts отсутствуют |
| Штатный вход клиента и ссылка «Покупки» | HTTP200; видимый native shops=1 |
| Контракт ответа | Только counts, семь неотрицательных целых значений |
| Query с тремя чужими UID-параметрами | Собственные counts сохраняются: shops1, а не чужой0 |
| POST вместо GET | 405 METHOD, Allow: GET, counts отсутствуют |
| Штатно вошедший moderator без клиентской сессии | me.auth=false; summary401 AUTH |
| Итоговая проверка БД | Подписки1/свои1/чужие0; чтения их не изменили |

Все 11 именованных шагов — PASS. Wire body имеет верхний counts; data добавляется клиентской обёрткой, а не сервером. Фактические счётчики: {"orders": 0, "purchases": 0, "shops": 1, "returns": 0, "favorites": 0, "feedback": 0, "wait_review": 0}.

Отдельно измерен существующий **header gap**: handler задаёт private,no-store, затем общий JSON writer заменяет значение на no-store. Native no-store — PASS; явный private — BLOCKED_NATIVE_HEADER_CONTRACT_GAP. Это не переименовано в успешную проверку и не исправлялось расширением route-only patch. [Первичка](evidence/002/summary/QA748-SCENARIO.json), [контракт и результаты](summary/RUNTIME-RESULT.md).

## 3. Оформление П59

В финальной проверке использован документ, уже открытый штатным входом на Orders. Перед измерением подтверждены native ответ списка и готовое пустое состояние, все 18 CSS с CSSOM и завершёнными загрузками, document complete и fonts ready, завершение конечных анимаций и четыре стабильных кадра. После снимка повторно сверены геометрия, overflow и готовность. Физический телефон не заявлен: это responsive Chrome1280×900 и390×844, DPR1.

На обоих размерах перекрытие sidebar/content равно0, горизонтальное переполнение документа равно0. На мобильном закрытая sidebar полностью вне видимой области: left=-326.4, right=-6.4. Таблица сохраняет внутренний горизонтальный scroll; это не наложение меню. CSS приложения не изменялись.

В 002 дополнительно наблюдался реальный transition 0.22s с transitionend и завершённым animation promise. Это подтверждает settled состояние текущего прогона; причина старого кадра QA747003 задним числом не объявляется установленной.

Native палитра остаётся сиреневой, accent #A99FFF. Исходные документы найденной разрешённой линии описывают тёмную палитру и светлые варианты «кофе с молоком»/«В2 Капучино». Зелёный цвет статуса не доказывает принятую зелёную тему. Точный утверждённый desktop/mobile эталон не найден в проверенном покрытии; demo CSS отличается байтами и не подставлен.

Сохраняются auth404: assets/auth-original/original-shell.css, assets/auth-original/theme-button.js. В 002 отдельно зафиксированы /favicon.ico и /assets/img/favicon/favicon.ico. Их наблюдение не является полным поиском всей истории и не оправдывает произвольную замену. [Исходники/пробелы](appearance/MISSING-INPUTS.json), [наблюдения404](appearance/OBSERVED-RESOURCE-GAPS-002.json).

Снимки: [desktop](evidence/003/p59/P59-settled-desktop.png), [mobile](evidence/003/p59/P59-settled-mobile.png), [измерения](evidence/003/p59/P59-SETTLED-APPEARANCE.json). Яркие magenta-прямоугольники — маски приватных участков доказательств, не стили продукта; немаскированные PNG не сохранялись.

## 4. Источники показателей П59

Сверены все 11 ключей Today, 22 точных source-readback, 10 SQL-файлов и определения 14 таблиц с колонками потребителя. Найдены исходники P59 online/seen-day/ad-source/cache, P53 native advertising, P41 creatives/campaigns/impressions, P56 bots, admin notifications и P57 stat-day.

Уточнена совместимость collector: packaged P57 Stat.php не содержит _consented и не принят как совместимый producer. Exact-origin root lib/growth/Stat.php содержит versioned consent cohort; соответствующий public/st.php задаёт cv=1 сервером. Это источник контракта, а не доказанная рабочая конфигурация сборщика.

Родные базовые ads и paid vs_orders не найдены в названном покрытии. Требуются совместимые module/schema/config bindings, producers, hooks, flags/spool и отдельные квитанции. Пустые придуманные таблицы и прямое заполнение _consented не создавались. COD vs_biz_orders не подставлен в paid orders_today.

Штатный переход Today на том же кандидате дал HTTP200:

| Ключ | data_status | Измеренный скаляр, если предусмотрен |
|---|---|---|
| reg_today | ok | 2 |
| ads_today | unavailable | null |
| ads_moder | unavailable | null |
| orders_today | unavailable | null |
| online | unavailable | см. контракт источника |
| ads_by_hour | unavailable | см. контракт источника |
| clicks | unavailable | см. контракт источника |
| avg_time_sec | unavailable | см. контракт источника |
| users_in_today | unavailable | null |
| suspicious | unavailable | см. контракт источника |
| problems | unavailable | см. контракт источника |

Недоступные значения сохранены как unavailable/null; итог operational сводки остаётся BLOCKED. [Контракты](metrics/METRIC-MATRIX.json), [источники](metrics/SOURCE-PINS.json), [недостающие входы](metrics/MISSING-INPUTS.json), [независимая сверка](independent/METRICS-SOURCE-REVIEW.json).

## 5. Происхождение политики нового устройства

Документально перепроверены восемь закреплённых baseline-файлов, три native PHP-файла, старый DDL и lineage. В проверенном ограниченном покрытии не найден executable original migration для literal scope=device. Старый ENUM его не поддерживает. Исходный owner-code путь vsagDeviceCodeNeeded → vsagDeliver → vsdMailSystem отличается от собственного staff OTP через vsdCodeSend; одинаковый kind=login_code не делает назначения взаимозаменяемыми.

Зафиксированы четыре отсутствующих входа: ND-01 original executable migration; ND-02 исходные policy/owner-channel bindings; ND-03 отдельный purpose-specific закрытый sender/receiver и effective preflight; ND-04 отдельная native browser receipt. В исходной ветке owner code заменяет собственный staff OTP, а не добавляет второй такой OTP.

QA748 не менял и не развёртывал политику, роли, permissions, SQL этой ветки или receiver allowlist. Браузерная регрессия повторно использует прежнюю явно синтетическую QA746002 policy: moderator с действующим pass, password + собственный OTP, sec_dev_code=0, setup_mode=0, SMS выключен. Это не доказательство исходной sec_dev_code=1 policy. [Отчёт](policy/REPORT.md), [входы ND-01…04](policy/MISSING-INPUTS.json), [независимая проверка другим исполнителем](independent/POLICY-CROSS-REVIEW.json).

## 6. Исполнения, среда и независимая сверка

| Прогон | Итог самого прогона | Интервал МСК | Actions | Execution commit |
|---|---|---|---|---|
| 001 | BLOCKED | 2026-12-06T01:20:38.847+03:00 — 2026-12-06T01:21:21.109+03:00 | [47576317467](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47576317467) | `abbae8a394e5214379e843270056e7b28ebdfcb7` |
| 002 | BLOCKED | 2026-12-06T01:25:01.334+03:00 — 2026-12-06T01:26:12.560+03:00 | [47576743571](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47576743571) | `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20` |
| 003 | PASS | 2026-12-06T01:34:30.022+03:00 — 2026-12-06T01:34:46.628+03:00 | [47577647072](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47577647072) | `0c88e0b929276375ef79cabc36ffdfdc88fce84e` |

001 остановился до загрузки native форм: effective PHP-CGI/local receiver PASS, но Chrome не установил ни одного CONNECT к локальному proxy. Исправление ограничено исключением literal127.0.0.1 из catch-all host resolver. Добавлены только конечные категории диагностик. Raw ошибка001 не сохранена: источник подтверждает гипотезу, а первое различие002 — реальные CONNECT и успешная native загрузка. Результат001 сохранён BLOCKED.

002 подтвердил baseline reproduction6, candidate6, summary11 и четыре функциональных шага П59. Общий П59/002 остался BLOCKED из-за одного response-write UNCLASSIFIED шлюза. Первичка не перекрашена. Код и трасса установили лишний повторный переход на тот же Orders при ещё незавершённых запросах первой страницы; точная SSL-причина002 не заявлена доказанной.

003 повторил **только П59** после узкого изменения probe: повторно использован уже открытый точный native Orders document. Добавлена ограниченная диагностика шлюза; критерий отказа при gateway errors не ослаблен. Строгие постусловия пройдены, ошибок шлюза нет. Три подтверждённых сценария П55 и прежний сквозной заказ не повторялись.

Итоговая выбранная регрессия — 002 baseline-race, candidate-race, summary и003 p59. У положительных кейсов один manifest140, но разные свежие БД и исполнения; единая сессия или одна БД для них не заявлены. Все девять созданных в001–003 БД имеют разные fingerprints; все order/item/checkout/reserve counters нулевые, все owned cleanup receipts завершены. Во всех первичках141 проверяемый файл (140 native + прежний synthetic WebP) совпал после исполнения.

Среда: приватный GitHub Actions ubuntu-24.04, image 20261129.29.1; предустановленные Python3.12.3, PHP8.3.6 cgi-fcgi, MySQL8.0.46-0ubuntu0.24.04.5, Chrome/ChromeDriver158.0.8127.88. Host ini не загружен, требуемые PHP modules/sodium и закрытый FIFO transport измерены effective web-CGI preflight. Установок ПО0; старый Windows inbox с установками не использовался. Это новая среда, отличная от QA747 Windows/WSL/Chrome.89; совместимость доказывается отдельными source pins и фактическими квитанциями.

Внешняя почта, реальные платежи, обращения/изменения Timeweb, домена и боевых данных —0. Native PHP имеет закрытые mail/socket/curl/process/URL пути; browser использует fixed CONNECT к owned IPv4 loopback и исключение TLS только для собственного SPKI. Область этих утверждений указана в ENVIRONMENT.json; host-wide kernel firewall или Chrome sandbox не заявлены.

Независимый device проверил байты входов, native источники, отдельность БД, helper/cleanup contracts, результат и матрицу. Авторские runtime reviews quote/panel отделены от независимых. Policy-документы device дополнительно проверены panel. [Независимый итог](independent/FINAL-REVIEW.json), [матрица каждого шага и постусловий](STEP-MATRIX.json), [среда](ENVIRONMENT.json), [все commits/хеши результатов](RUN-LEDGER.json).

## Сохранённый сквозной заказ QA74-7/003

Сохраняется подтверждённый заказ **VS-261205-19058**, id1, status new, pay on_receipt: тот же номер/статус в П55, П59 и SQL. Это16PASS на прежнем кандидате 8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9. SHA-256 первички **e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9**.

Результат взят из immutable commit9c1135d5dbb6211358ec243a162a8fc953e042ef; [исходная опубликованная первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2bf5173aaf7e85de7754b29c79cacfb7645771a2/reviews/qa74-7-20261205/evidence/003/QA747-EXECUTOR-RESULT.json). [Сверенные исторические pins](baseline/PRESERVED-QA747.json). Полный заказ QA748 не повторён и не заявлен как новый PASS.

## Timeweb и оставшиеся пункты

Закрыто **0 из6** прежних целевых условий. Новых действий на Timeweb в QA748 нет. Один прежний список квитанций с критериями сохранён по ссылке из [hosting/STATUS.json](hosting/STATUS.json); новые требования для обхода HOLD не вводятся.

| Квитанция | Условие | Статус |
|---|---|---|
| TW-01 | Фактический web-PHP и связь каждого vhost с worker | BLOCKED |
| TW-02 | Доска: фактический loader, SQL-роль и границы прав | BLOCKED |
| TW-03 | Магазин: текущий source context и привязка предлагаемого П55/П59 | BLOCKED |
| TW-04 | Полный scoped реестр фоновых и внешних потребителей | BLOCKED |
| TW-05 | Целевой почтовый путь клиента/сотрудника и запрет внешней доставки | BLOCKED |
| TW-06 | Полный before, существующая закрытая копия и проверяемый обратный порядок | BLOCKED |

Открытые входы и минимальное продолжение перечислены в [NEXT-STEPS.json](NEXT-STEPS.json). Новый callback, route summary и settled mobile проверка закрыты в своей области; визуальная приёмка, полные метрики, исходная device policy и целевой допуск остаются открытыми.

## Навигация по артефактам

[Чек-лист](CHECKLIST-QA74-8.json) · [Направления](DIRECTION-MATRIX.json) · [Источники/входы](SOURCE-AND-INPUT-INDEX.json) · [Журнал исполнений](RUN-LEDGER.json) · [Запись строительного журнала](BUILD-JOURNAL-ENTRY.md) · [Опись всех файлов отчёта](ARTIFACT-MANIFEST.json).
