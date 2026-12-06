# QA74-10 — фактическая сверка ACT-01, ADSRC-01, GROWTH-01, запуск 001

**PASS в границах десяти изолированных вариантов: 10/10 вариантов, 88/88 шагов.** Это авторская сверка первичных квитанций и наблюдаемых значений; независимую проверку выполняет отдельный reviewer. Общий статус запуска 001 сохранён как **BLOCKED**: остановка отдельной проверки favicon не относится к этим десяти вариантам и не переписана задним числом.

## Закрепление исполнения

Метрики выполнялись **06.12.2026, 02:47:34–02:48:11 МСК** (время оболочек, включая создание и очистку БД). [Запуск Actions 47584248654](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47584248654), execution commit `07145da6f87e692db53eb941e295d3ceb44b3478`, result commit `c98be3bc81e245471d2b907b3efc5f6215db4e60`. [Общая первичная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/QA7410-EXECUTION.json) заново прочитана из точного коммита; её bytes/SHA-256 совпали с локальной копией.

Среда: Ubuntu image `20261129.29.1`, Linux X64, PHP CLI `8.3.6`, MySQL `8.0.46-0ubuntu0.24.04.5`, Python `3.12.3`. Gate уже имеющихся зависимостей — PASS; установок ПО — 0. Верхний статус общего dispatcher receipt остаётся BLOCKED.

| Закреплённый артефакт | SHA-256 |
| --- | --- |
| Первичная `QA7410-EXECUTION.json`, 14541 байт | `bc18ea7dee6ac601e99dbd00586bf920aa0611eaba2febde622c18d98c2f6906` |
| Входной ZIP 001, 264053 байта | `b122a5183f10a2efaf9480409b94958ca9db9ca46be77571ad1c9441654a920f` |
| `metrics/run_case.php` | `4ca1f5a7ec2553b360cba2e8473ff6a801a1d22f095a15df7c7c67ccdfb27412` |
| `metrics/DELIVERY-MANIFEST.json` | `69a525ab371b562e91b999399cbaf0095f9966d12405d4836adea81ee0e54739` |

Неизменяемый вход: `uploads/qa7410-checks-20261206-001/qa7410-input.zip` в execution commit; локальная закреплённая копия — `runtime/revisions/001/qa7410-input.zip`. Все 43 члена пакета сверены. Подготовленный manifest, helper и остальные 23 файла исходной поставки не изменялись при этой сверке.

## Наблюдаемые значения

Во всех строках статус native receipt и внешней оболочки — PASS, exit code — 0. Ссылки ведут на первичные результаты точного result commit.

| Вариант | Шаги | Фактическое наблюдение |
| --- | ---: | --- |
| [ACT-01 positive](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/act-01-positive/NATIVE-METRIC-CASE.json) | 11/11 | Guest → user в одной пустой тестовой PHP-сессии: 1 гость/0 пользователей → 0/1; повтор не создаёт дубликат `seen`. Вторая сессия даёт итог 1 гость, 1 пользователь, `seen_today=1`. |
| [ACT-01 bot](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/act-01-bot/NATIVE-METRIC-CASE.json) | 7/7 | При синтетическом headless User-Agent записи не появились: все счётчики 0, обе таблицы доступны. |
| [ACT-01 no_session](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/act-01-no_session/NATIVE-METRIC-CASE.json) | 7/7 | Без активной PHP-сессии записи не появились: все счётчики 0, источники доступны. |
| [ACT-01 absent](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/act-01-absent/NATIVE-METRIC-CASE.json) | 7/7 | Таблицы намеренно не создавались: оба `ok=false`, значения `null`. Ровно 2 ожидаемых `PDOException`, неизвестных ошибок 0. |
| [ADSRC-01 positive](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/adsrc-01-positive/NATIVE-METRIC-CASE.json) | 10/10 | 4 записи ещё ниже порога; после пятой одна сеть с `n=5`, `accounts=2`, маска корректна. Повтор первого `ad_id` оставляет 5 строк и тот же результат. |
| [GROWTH-01 positive](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-positive/NATIVE-METRIC-CASE.json) | 10/10 | `_consented`: 3 просмотра, 2 посетителя, 180 секунд; среднее `ok=true, value=90`. `_all`: 5/3/390. Повтор 3 файлов: `replayed=3`, агрегаты неизменны, 3 маркера, файлы обработаны. |
| [GROWTH-01 legacy_only](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-legacy_only/NATIVE-METRIC-CASE.json) | 9/9 | `_all`: 1/1/120, строки `_consented` нет; среднее `ok=false, value=null`. |
| [GROWTH-01 anonymous_only](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-anonymous_only/NATIVE-METRIC-CASE.json) | 9/9 | `_all`: 1/0/60; `_consented`: 0/0/0, нет посетителя для знаменателя; среднее `false/null`. |
| [GROWTH-01 time_flag_off](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-time_flag_off/NATIVE-METRIC-CASE.json) | 9/9 | 3 файла, 5 просмотров, `tm=0`; `_all`: 5/3/0, строки `_consented` нет; среднее `false/null`. |
| [GROWTH-01 valid_zero](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c98be3bc81e245471d2b907b3efc5f6215db4e60/persistent-results/47584248654/growth-01-valid_zero/NATIVE-METRIC-CASE.json) | 9/9 | Родной агрегатор создал `_consented` с 1 просмотром, 1 посетителем и 0 секунд: среднее **`ok=true, value=0`**. |

Для ADSRC проверены родные `vsdAdSource` → `vsdSuspicious` и сетевой порог; ветка поиска имён пользователей в этот сценарий не входит. Для GROWTH проверены `vsgStatAggregate` → `vsdAverageTime`; вход начинается на границе синтетических spool-файлов. Отличие отсутствующих данных от допустимого нуля подтверждено исполнением.

## Источники, DDL и очистка

План QA74-9 закреплён коммитом `c29b64f74c22d48e76c36bba3b5cb381f42616b5`. Четыре исходных файла `VsDash.php`, `config59.php`, `growth/Stat.php`, `growth/Core.php` сохранены побайтно из разрешённого `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`; все 40 сверок их хешей после исполнения совпали. ACT и ADSRC фактически загружали 2 файла, GROWTH — 4.

Проверены **11 различных exact CREATE-блоков, применённых 47 раз**: ACT — 2 таблицы × 3 варианта и 0 в absent; ADSRC — 1 таблица; GROWTH — 8 таблиц × 5 вариантов. Блоки взяты только из закреплённых `dash59_install.sql` и `growth57_install.sql`. SQL-пакеты целиком и неподтверждённые таблицы не применялись. Совпали хеши всех 11 синтетических файлов GROWTH. Полные SHA-256 каждого исходника, DDL-блока, fixture и первичной квитанции доступны в [машиночитаемой сверке](ACTUAL-001-REVIEW.json), [плане](inputs/ISOLATED-TEST-PLAN.json), [блоках схем](inputs/SCHEMA-BLOCKS.json) и [manifest вариантов](CASE-MANIFEST.json).

На каждый вариант создан отдельный свежий MySQL instance/datadir и уникальная пустая БД — всего 10. PDO подключался через UNIX socket при `--skip-networking`. Измеренная network namespace отличается от dispatcher, содержит только `lo`, внешних интерфейсов и default routes — 0. По каждой оболочке подтверждены DROP БД, остановка PHP/MySQL и удаление принадлежащих сценарию приватных каталогов. Остаточных процессов в namespace — 0; принудительных завершений — 0. Неожиданных native ошибок и PHP warnings — 0; 2 ожидаемые ошибки отсутствующих таблиц относятся только к ACT absent.

## Предел доказательства

**Десять показателей текущего приложения остаются `UNAVAILABLE_UNCHANGED`.** Изолированные проверки доказывают выбранные контракты producer/helper → таблицы → consumer на синтетических данных. Установка и подключение всей цепочки к П59 этим результатом не доказаны.

ACT использует пустые модульные PHP-сессии и явный синтетический UID, без штатного входа и назначения ролей. Публикация объявления и подключение её caller, браузерное consent-согласие, HTTP-приёмник `public/st.php`, шаблоны и cron не исполнялись. `vs_orders paid`, уведомления, внешние письма, платежи и Timeweb в проверку не входят. Исторический application reference `62e6393…` и кандидат отдельного favicon-сценария `b20b419…` не объявляются принятыми по результатам этих модульных тестов.

При данной сверке новых PHP/SQL запусков и повторов сценариев не было; исходные квитанции, подготовленный payload и прежние QA74-7/8 доказательства сохранены.
