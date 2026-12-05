# QA74-8 — родные источники метрик П59

**PASS — найдены и закреплены родные определения 14 таблиц и совместимая исходная цепочка `_consented`; QA74-8/003 завершил короткий native Today сценарий без runtime ошибок. Полная сводка метрик остаётся BLOCKED: доступен один из 11 ключей.** В этом направлении выполнено чтение источников и проверка первички root: приложение, схема, настройки, задания и процессы не изменялись. Новая DDL и синтетические значения для заполнения пробелов не создавались.

Основа — QA74-7@`2bf5173aaf7e85de7754b29c79cacfb7645771a2`, candidate tree `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`. Время проверки UTC/МСК и точные source pins записаны в [SOURCE-PINS.json](SOURCE-PINS.json). Все новые чтения ограничены уже разрешённым `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`, входящим в цепочку QA65 → QA33 contracts. Новые репозитории и версии по совпадающему имени не подставлялись.

## Сохраняем доказанное

В QA74-7/001 native Today ответил HTTP 200 и отрисовал штатную сводку без PHP fatal. Это был безопасный контракт частично доступных данных: `reg_today=2 / ok`, ещё десять ключей `data_status=unavailable`. Числовые скаляры отсутствующих источников были `null`; отсутствующая схема не выдана за здоровые нули. Точная историческая первичка и наблюдённый шаг сохранены в [BASELINE-TODAY-RECEIPT.json](BASELINE-TODAY-RECEIPT.json).

001 и успешный сквозной заказ QA74-7/003 использовали тот же кандидат, но разные свежие среды и базы. Исторический Today не является сводкой заказа 003 и не объявляется новым прогоном QA74-8.

## Итог короткого чтения QA74-8/003

На том же дереве приложения `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`, в новой отдельной синтетической базе, native Today прочитан **06.12.2026 01:34:44 МСК**. Исполнение `0c88e0b929276375ef79cabc36ffdfdc88fce84e`, run `47577647072`, result commit `4ebf5cf5a66b35fcd1b5b60aab60883a215a827b`. Первичка [QA748-SCENARIO.json](../evidence/003/p59/QA748-SCENARIO.json) — 129 506 байт, SHA-256 `34e106576e00fc90c235ddf80c78631d5c24d39c0e40b7909850b1815aed98f1`.

Шаг Today и весь узкий сценарий П59/003 — **PASS**. HTTP200, `reg_today=2 / ok`, ещё десять ключей `unavailable`; записанные недоступные числовые скаляры — `null`. Gateway: 66 запросов, ошибок 0; PHP fatal и browser JS errors — 0, 141 source file exact, cleanup выполнен. Это один кандидат/процесс/база с новой settled appearance квитанцией 003. Заказов в базе 0, сквозной COD-прогон не повторялся.

Отдельная запись — [RUNTIME-003-RECEIPT.json](RUNTIME-003-RECEIPT.json). Новые таблицы, producer hooks и collector не устанавливались, поэтому полный источник десяти метрик остаётся BLOCKED. Этот receipt подтверждает безопасное поведение при их недоступности; он не закрывает MT-03/04/05. Исходная политика нового устройства также не затрагивается: применялась прежняя явная синтетическая own-OTP политика.

## Сохранённый короткий receipt QA74-8/002

На кандидате `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3`, исполнение `3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20`, run `47576743571`, штатное меню Today прочитано **06.12.2026 01:26:10 МСК**. Шаг `P59_NATIVE_METRIC_UNAVAILABLE_SHORT_READ` имеет PASS: HTTP200, `reg_today=2 / ok`, ещё десять ключей `data_status=unavailable`. Записанные пять числовых счётчиков соблюдают контракт: значение при `ok`, `null` при недоступности; это не утверждение о форме всех составных полей ответа.

Первичка [QA748-SCENARIO.json](../evidence/002/p59/QA748-SCENARIO.json) — 163 915 байт, SHA-256 `ac65ff7212abc5d5b7e515ca645cd65631e3d73c179bb46dc3ed86b3f8f5a7ad`, result commit `31dcc4785823ee4faabbd157b32e829148c6b627`. Извлечённый точный шаг, часы UTC/МСК и границы доказательства — [RUNTIME-002-RECEIPT.json](RUNTIME-002-RECEIPT.json). Это тот же отдельный кандидат/процесс/синтетическая база, где проверены settled desktop/mobile Orders. В этой базе заказов нет, прежний сквозной COD-прогон не повторялся.

Общий сценарий П59/002 остаётся **BLOCKED**: gateway записал один `response-write /admin2/api/dash / UNCLASSIFIED`, хотя все четыре шага PASS, PHP fatal и browser JS errors равны нулю, 141 файл сохранил точные байты, cleanup завершён. Scoped PASS метрик эту ошибку не отменяет. Уточнение лишней навигации и тестового транспорта описано в [RUNTIME-002-DIAGNOSIS.json](../appearance/RUNTIME-002-DIAGNOSIS.json).

Новые найденные DDL/collector-файлы не устанавливались. Runtime снова показывает фактическую недоступность десяти источников; полный operational metrics PASS не заявляется. Независимая source-проверка другого исполнителя — [METRICS-SOURCE-REVIEW.json](../independent/METRICS-SOURCE-REVIEW.json).

## Что найдено в исходниках

Прочитаны 22 точных файла, включая 10 SQL-файлов, и metadata девяти относящихся к задаче разделов того же исходного commit. Для каждого тела закреплены размер, SHA-256 и Git blob; полные документы с частными исходными значениями не перепубликовываются. Опись и граница поиска — [REMOTE-SOURCE-READBACK.json](REMOTE-SOURCE-READBACK.json).

| Родной источник | Найденные определения, нужные Today |
|---|---|
| П59 `dash59_install.sql` | `vs_dash_online`, `vs_dash_seen_day`, `vs_dash_ad_src`, `vs_dash_cache` |
| П53 `native53_install.sql` | `vs_ad_native_campaigns`, `vs_ad_native_stat` |
| П41 `ads41_install.sql` | `ads_creatives`, `vs_ad_campaigns`, `vs_ad_creatives`, `ad_impressions` |
| П56 `bots56_install.sql` | `vs_bots` |
| П53 `admin_notify_install.sql` | `vs_admin_notify`, `vs_admin_notify_read` |
| П57 `growth57_install.sql` | `vsg_stat_day` |

В [TABLE-CONTRACTS.json](TABLE-CONTRACTS.json) каждому reader-составу сопоставлены исходные объявления колонок и ключей. Это проверка конкретных source contracts, не утверждение о совместимости полного исполняемого установщика. Полные исходные SQL содержат другие таблицы и настройки; их нельзя автоматически принять за минимальную тестовую фикстуру.

Базовые исходные `ads` и `vs_orders` не найдены в проверенном покрытии. П29 прямо предполагает существующие таблицы объявлений; П26 содержит upgrade `receipt_email`, а не создание `vs_orders`; П31 отсылает денежные таблицы к учёту ТЗ v7; П60 создаёт таблицы подключений. В четырёх закреплённых локальных архивах COMMERCE/QA33/QA58/QA55 среди относящихся к запросам CREATE найден только уже принятый synthetic `users`. Этот вывод ограничен названными SQL и архивами, а не всей историей проекта.

## Контракт каждого показателя

| `data_status` | Источник и условие | QA74-8 |
|---|---|---|
| `reg_today` | `users.created_at` в UTC-границах суток МСК | 003 PASS: `2 / ok` на двух fixture accounts |
| `ads_today` | `ads.created_at` | BLOCKED: исходная базовая схема объявлений |
| `ads_moder` | `ads.status='moderation'` | BLOCKED: та же базовая схема |
| `orders_today` | Оплаченные `vs_orders`, `status='paid'`, `paid_at` | BLOCKED: исходный учёт v7 |
| `online` | `vs_dash_online`, окно 300 секунд, native `vsdTouch` | Источник DDL найден; collector/runtime BLOCKED |
| `ads_by_hour` | `ads.created_at`, час МСК, 24 позиции | BLOCKED: исходная базовая схема |
| `clicks` | Оба SQL-источника P53/P41 должны прочитаться; native creatives исключены из banner-ветки | Источники DDL найдены; сбор/сверка BLOCKED |
| `avg_time_sec` | Только `_consented`, три feature flags, `visitors>=1` | Совместимый source pipeline найден; binding/runtime BLOCKED |
| `users_in_today` | В закреплённом config колонка last-login не выбрана; fallback на `vs_dash_seen_day` | Источник DDL найден; hook/runtime BLOCKED |
| `suspicious` | Два запроса `vs_dash_ad_src` по пользователю/сети плюс маскированное имя | Источник DDL найден; native ad hook/runtime BLOCKED |
| `problems` | Боты, unread warning/bad notifications по native роли и suspicious sources | Источники DDL найдены; совместное чтение/producer receipt BLOCKED |

Полная машинная матрица — [METRIC-MATRIX.json](METRIC-MATRIX.json). Кэш `today:v2:<role>:<admin id>` имеет TTL 15 секунд и допускает пересчёт без таблицы кэша; он сам не доказывает доступность метрик.

`orders_today` не считает принятый COD-заказ Магазина из `vs_biz_orders`. Подмена этой таблицы ради показателя изменила бы смысл native контракта; она не выполнялась. Созданные пустые таблицы также не доказывали бы работающий сбор данных. `vsdTouch` исключает bot/headless UA; это отдельный источник возможного нулевого счётчика, который нельзя скрыть добавлением готовых строк.

## Важное различие версий статистики

Packaged П57 `lib/growth/Stat.php` имеет SHA-256 `eaa71cfdf3dbbac88a200b25efe40bb7db1f3cfe5867f53f6b0cb43ce60a0dc9`; он агрегирует `_all` и не содержит `_consented`. Такой файл не заменяет зависимость текущего reader.

В корне того же разрешённого commit найден `lib/growth/Stat.php` с SHA-256 `a59ce9bb4ae8e2152f7eeb67c3b6f920d06473d17059a845b70bf67c4eda4f2b`. Он использует versioned cohort `_consented`, один snapshot флага времени и одинаковый день МСК для числителя/знаменателя. С ним связан native `public/st.php` SHA-256 `e99629ea20f3f97eb49bdd376e93be1ea6525fe8da1611145713037057333b35`: приёмник сам задаёт `cv=1`, посетительский hash создаётся при consent flag данного запроса; значение `cv` из браузера не принимается. Старые spool-записи не превращаются в новую согласованную выборку.

Также закреплены exact root Core/Social/Yandex, client script и cron loader. Это источник совместимого контракта, а не его новая установка. Нужны подтверждённые feature flags, private spool/key binding, native route/template hook, DB factory и отдельная синтетическая квитанция производителя и потребителя. Никаких секретных значений или реальных событий не использовано. Детали — [COHORT-CONTRACT.json](COHORT-CONTRACT.json).

## Что остаётся открытым

[MISSING-INPUTS.json](MISSING-INPUTS.json) содержит пять конкретных входов: исходные базовые `ads`, исходные paid `vs_orders`, совместимый полный module/schema binding для найденных определений, receipt native consent pipeline и isolated native producer/consumer receipt. Короткий новый Today receipt закрывает только наблюдение безопасного частичного ответа; полный пятый вход остаётся открыт. Автор направления ничего не устанавливал и не исполнял; root использовал существующую среду и отдельную свежую синтетическую базу без новых metric tables/collector. Действий Timeweb, внешней доставки или платежей нет. Безопасная недоступность сохраняется до подтверждения этих входов.
