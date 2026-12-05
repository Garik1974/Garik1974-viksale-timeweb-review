# QA74-1 — фоновые потребители: источники, охват и допустимые чтения

**Итог: BLOCKED по полноте реестра потребителей и их фактическому native окружению. Проверка источников — PASS. Root выполнил два ограниченных наблюдателя через штатную консоль: снимок текущих процессов и static gates трёх задач Доски — PASS в соответствующих областях. Полнота всех потребителей и effective native окружение не доказаны.**

Базовый снимок review-репозитория: `4cb96d75e0dc90d7562f4c029a70a1990abd3584`. Это продолжение QA74 по новым источникам, одному снимку метаданных процессов и одному чтению static maintenance gates, без повторного Cron, запуска приложения или магазина. [Машинная сводка](QA741-BACKGROUND-EVIDENCE.json), [план ограниченных чтений](SAFE-READ-PLAN.json), [проверка исходных pins](SOURCE-VERIFICATION.json).

## 1. Что уже зачтено

| Наблюдение | Результат и среда | Точный предел вывода |
|---|---|---|
| Панель Crontab | **PASS, узкая область.** В текущем аккаунте Timeweb 5 декабря 2026 года в 19:00:32–19:00:42 МСК видимая таблица содержала 0 строк, загрузка закончена. | Это состояние загруженной account-панели. Оно не перечисляет внешние сервисы и процессы других областей. |
| Четыре CLI-чтения QA74 | **PASS по доступности чтения и классификации ответа.** Guard владельца корня, системных бинарников и стабильности метаданных прошёл. | Лексическая проекция установила техническое сообщение о редактировании cron через панель. Ответ не был списком заданий. |
| Снимок процессов QA74-1 | **PASS, узкая область.** 5 декабря 2026 года в 20:03:08.407986 МСК: после исключения двух диагностических процессов виден один процесс класса `SHELL_NAME`; родительский контекст присутствует, exit 0, stderr 0, guards/stability PASS. | Текущие видимые процессы effective UID. Имена, PID, аргументы и env не экспортированы; dormant/external/service scopes и source binding не установлены. |
| Три maintenance gates Доски QA74-1 | **PASS, статическая область.** В 20:08:56.801311 МСК у всех трёх `enabled=false` и `database_account_registered=false`; точный loader pin, literal example и стабильность файлов подтверждены. | Проверены pinned loader + literal example, при переиспользуемой исходной семантике задач. Runtime carriers, actual job context и все другие consumers этим наблюдением не покрыты. |
| Полнота фонового inventory | **BLOCKED.** | Нет подтверждённого охвата всех account/service/external producers, их active/enabled состояния и связи с конкретными тестовыми корнями/БД. |
| Native окружение задач | **BLOCKED.** | Исходное имя роли, CLI-наблюдатель и web-PHP другого контекста не доказывают окружение работающего job. |

Первичка сохранена в [QA74-BACKGROUND-FINAL.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/background/QA74-BACKGROUND-FINAL.json). Эти файлы не изменялись. Четыре старых чтения зачтены; в QA74-1 повторных обращений к Cron нет. Изолированный PASS магазина QA73 также зачтён без повторного запуска. Новая первичка: [QA741-LIVE-PROCESS-METADATA.json](QA741-LIVE-PROCESS-METADATA.json). Второй новый native observer — [QA741-LIVE-BOARD-MAINTENANCE-GATES.json](QA741-LIVE-BOARD-MAINTENANCE-GATES.json). Обе диагностические программы выполнил root по одному разу; приложение, PHP, задачи, БД и почта не использовались.

## 2. Что уточнила официальная документация

[Timeweb: Cron](https://timeweb.com/ru/docs/virtualnyj-hosting/planirovshchik-zadanij-cron/) документирует управление заданиями через панель и ограничение редактирования серверной утилитой на примере `crontab -e`. В просмотренной странице нет явной гарантии, что панель перечисляет также все служебные, внешние или web-triggered потребители. Нельзя переносить описание `-e` на семантику `-l`; фактический ответ QA74 классифицирован отдельно.

В [опубликованном перечне API виртуального хостинга](https://timeweb.com/ru/docs/publichnyj-api-timeweb/metody-api-dlya-virtualnogo-hostinga/) не найден документированный метод перечисления cron-заданий. Это ограниченный результат поиска по этому каталогу, не утверждение об отсутствии внутренних API. Account-status не заменяет список задач. Включение API, изменение 2FA, получение новых ключей и чтение секретов для этой ветки не требуются.

[Официальный FAQ Python-хостинга](https://timeweb.com/ru/services/hosting/python/) допускает фоновые процессы с ограниченной длительностью. Следовательно, нулевая таблица Cron сама по себе не исключает уже работающий процесс. Это вывод из разных механизмов запуска, а не утверждение о наличии конкретного процесса на целевом сервере.

Для дополнительного снимка пригоден штатный `ps`: [официальная man-страница](https://man7.org/linux/man-pages/man1/ps.1.html) описывает текущие процессы, выбор по effective UID и отдельный столбец `comm`. Подготовленный наблюдатель запрашивает только PID/PPID/EUID/comm в RAM, экспортирует агрегаты фиксированных классов имён, а числовые идентификаторы и исходные имена удаляет. Аргументы и environment не запрашиваются. Такой снимок не видит будущие/спящие расписания и не доказывает полноту внешних или скрытых service scopes; [документация Linux `/proc`](https://docs.kernel.org/filesystems/proc.html) отдельно описывает ограничения доступа к метаданным процессов.

## 3. Реальные исходные механизмы

### Доска

В закреплённом приложении Доски обнаружены три явные maintenance CLI-точки. Их хеши совпадают с source pins. [Машинная сводка](QA741-BACKGROUND-EVIDENCE.json) содержит точные SHA-256 и ссылки на исходный компонент.

| Исходный путь | Feature и DB role | Что можно проверить чтением |
|---|---|---|
| `private/listing-expiry/expire-ads.php` | `listing_expiry` | Равенство pin, флаг feature, присутствие exact role в статически разрешённой конфигурации. |
| `private/board-reviews/review-correction-expiry.php` | `review_correction_expiry` | Те же три метаданных; задачу не выполнять. |
| `private/favorites/favorite-maintenance.php` | `favorite_maintenance` | Те же три метаданных; задачу не выполнять. |

`private/hosting/FullBoardEnvironment.php` требует массив для конкретного `database.accounts[$role]`; отсутствующая роль вызывает `HOSTED_DATABASE_ROLE_NOT_CONFIGURED`. Хост, порт и схема наследуются только после наличия роли. Это позволило выполнить строгое чтение трёх feature/role booleans без PHP-приложения или PDO. Новая первичка QA74-1 подтверждает: `listing_expiry`, `review_correction_expiry`, `favorite_maintenance` имеют `enabled=false` и `database_account_registered=false` в проверенной статической конфигурации. Старый QA74 DB observer эти три роли отдельно не проецировал; новые значения получены отдельным наблюдением, а не догадкой из его результата.

Поиск по именам файлов и характерным объявлениям CLI/cron/worker/supervisor в этом исходном снимке не обнаружил отдельной конфигурации supervisor/systemd. Это граница проверенного компонента; установленный сервер этим поиском не обследовался. Обычные очереди модерации, одноразовые токены и методы с `consume` не переименованы в фоновых workers.

### P55/P59-компонент: более широкий список исходных кандидатов

Архив `uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip` сверен с Git blob базового снимка. Вложенный `extras/p55-source-136.zip` содержит 136 файлов. Источник доступен по [закреплённой ссылке](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip).

| Источник | Наблюдение только по коду | Ограничение |
|---|---|---|
| `pay/support-gifts.php` | Реальная CLI-ветка `cron`, обращение к bootstrap и выдаче подарков; функция изменяет данные, возможны уведомления. | Не запускалась; активное расписание и установка на native target не доказаны. |
| `api/v7/_shop_lib.php` | `vssAfterCommit()` использует `DB::afterCommit`, иначе `register_shutdown_function`. | Callback жизненного цикла web-запроса, не самостоятельный scheduler. Возможен независимо от таблицы Cron. |
| `api/v7/_biz_lib.php` | Комментарий ссылается на `cron/biz-import-worker.php`. | Самого worker-файла в 136-файловом компоненте нет. Нельзя доказать его реализацию или установку по комментарию. |
| `lib/dash/VsDashShop.php` | Ссылка на `cron/dash59-shop-watch.php`. | Файл также отсутствует в данном компоненте; это ссылка-кандидат. |
| `api/v7/lk-pro-sitelink.php` | Функции recheck/frozen сопровождаются комментариями о cron. | Конкретная установленная scheduler-точка не определена. |

**Разделение корней обязательно.** QA72 фиксировал `public_html/shop/index.php` на отдельном тестовом корне магазина. Свежие Stage A/Shop stat QA74 относились к корню Доски. Отсутствие файла в корне Доски не означает исчезновение магазина в другом корне. P55/P59 bootstrap и `vs.env` также не подменяют фактический native пакет магазина, который отдельно исследует environment-ветка. Здесь это исторический источник возможных механизмов, а не утверждение о deployed factory.

### Cloud Agent / GitHub Actions

Базовое recursive tree получено полностью: 506 entries, `truncated=false`. Все 12 workflow blobs совпали с прочитанным снимком QA74. Триггеров `schedule` и `workflow_run` в них нет, но имеются `push` для `inbox/**`, `controls/**` и setup paths, а также ручные workflows. Следовательно, отсутствие расписаний в YAML не означает отсутствие внешних производителей задач. Точные pins: [BASELINE-TREE-PINS.json](BASELINE-TREE-PINS.json).

[`sandbox/dispatch_worker.py`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/sandbox/dispatch_worker.py) и [`sandbox/worker.py`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/sandbox/worker.py) определяют source-level внешнего исполнителя. Возможность обращаться к Site Handler зависит от задания/окружения; их фактическая текущая привязка к тестовому target не установлена этим source review. Метаданные запусков можно читать штатным [GET workflow runs](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository), не вызывая dispatch. Область вывода — только этот репозиторий и время наблюдения.

В [`sandbox/queue_server.py`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/sandbox/queue_server.py) существующий `GET /tasks` вызывает `QueueManager.list()` без записи в store и без запуска задач. Однако `QueueManager.__init__` создаёт `QueueStore`, а `_restore()` запускает сохранённые queued tasks; [`queue_store.py`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/sandbox/queue_store.py) создаёт SQLite/WAL/schema. Поэтому **ради проверки наличия очереди нельзя запускать сервер или создавать `QueueManager`**. `queue_client.py` тоже стартует сервер и отправляет задания. Допустим GET только уже наблюдаемого работающего экземпляра с установленной связью с этой целью; адрес/экземпляр пока не подтверждены.

## 4. Минимальные действия с точками остановки

Это перечень возможностей для центрального review root. Он не означает, что все операции необходимо выполнить. R1 и R2 выполнены root по одному разу. R3–R5 описывают границы существующих возможностей, не являются назначением новых проверок; новых observers сейчас не требуется.

| Шаг | Статус подготовки и допустимая проекция | Stop и минимальное продолжение |
|---|---|---|
| R1: текущие процессы account EUID | **PASS, ограниченная область.** `observe_current_process_metadata.py` выполнен один раз: один `SHELL_NAME`, два диагностических процесса исключены; exit 0, stderr 0, guards PASS. Только счётчики классов `comm`. | Guard/pin/формат/доступ не подтверждён → фиксированный BLOCKED без raw stderr. Не устанавливать `ps`, не повышать права. Отсутствие процессов в snapshot не закрывает inventory. |
| R2: статические gates трёх задач Доски | **PASS, статическая область.** Два fixed reads выполнены один раз: pinned `config/full-board.php` + pure literal `config/full-board.example.php`. Все три gates выключены и exact roles не зарегистрированы после reset. Runtime carriers/секреты не читались. | Loader pin, literal-array grammar, импорт example, отсутствие gate override или reset не подтверждены → фиксированный BLOCKED. Не eval/include и не открывать DB. |
| R3: Actions run metadata | **SOURCE-VERIFIED ROUTE.** Existing GitHub connector, GET только известного repository; status/conclusion/workflow ID, head SHA, времена и полнота pagination. | Доступ/страницы/лимит/динамика не позволяют полный снимок → указать точный непокрытый диапазон. Не dispatch/rerun и не читать логи. Не переносить вывод на другие репозитории. |
| R4: уже работающая Cloud Agent queue | **BLOCKED до подтверждения экземпляра.** GET `/tasks`; чистая `safe_queue_projection.py` оставляет status counts, worker counts, сверку totals. | Неизвестны existing address или связь с target → stop. Получить существующие deployment metadata, не запускать queue_server/client/QueueManager. Не читать raw SQLite, logs, commands/env. |
| R5: scope account/service/external | **BLOCKED.** Нужен авторитетный scope/реестр владельца окружения или провайдера с безопасными aliases, enabled/active flags, target/root binding. | Если штатного read-only реестра нет, указать конкретно непокрытую область. Не создавать задания/настройки для искусственного доказательства. |

R1 выполнен из проверенного [исходника](OBSERVERS.json) через [команду in-memory](OBSERVERS.json). SHA-256 исходника: `2f8bfa0419560918617a3849b6cb383eceb99f520223f17edd48c995488cbd5b`. До выполнения локально проверены pure parsers и синтаксис. Root выполнил ровно один live `ps` через этот observer; crontab не повторялся. [Исторический протокол подготовки](OBSERVER-PREPARATION.json) оставлен без изменения, его `NOT_EXECUTED` описывает стадию подготовки; фактическое выполнение подтверждает [новая первичка](QA741-LIVE-PROCESS-METADATA.json). Ограничение одного чтения относится к устройству наблюдателя, не к квоте пользовательского разрешения.

R2 выполнен из [read_board_maintenance_gates.py](OBSERVERS.json) через [команду in-memory](OBSERVERS.json); SHA-256 исходника: `81f168f08a2b6c26f08d4ef62ebf343545d5d9d64c40137f357f3d2b75b0c00a`. Переиспользованы guards и строгий Python parser из принятого optional-binding observer. Нужный раздел — `features.maintenance`; исходные задачи проверяют значение конкретного gate строго на `true`. Проверяется точный импорт example, отсутствие замены maintenance и database accounts reset. Никакая runtime-конфигурация повторно не читается. Поэтому результат относится к pinned loader + literal example, при переиспользуемой цепочке приложения; он не доказывает effective окружение job. [Исторический протокол подготовки и 5 локальных pure cases](MAINTENANCE-PREPARATION.json) сохранён; его стадия подготовки предшествует фактическому выполнению. [Первичка 20:08:56 МСК](QA741-LIVE-BOARD-MAINTENANCE-GATES.json) закрывает R2 как PASS именно static gates.

## 5. Точный оставшийся факт и запись в журнал

Для полного PASS отсутствует **авторитетный текущий реестр всех способов запуска, способных обращаться к этой тестовой цели или её БД**, с названными границами account/service/external и безопасной привязкой к двум разным native корням. Для каждого действительно действующего consumer затем нужен существующий native evidence: entrypoint/source identity, runtime/SAPI/interpreter, способ получения конфигурации, effective SQL identity alias и границы прав без строк данных и секретов. Если consumer отсутствует, это должно следовать из полного реестра его области, а не из пустого окна наблюдения процессов.

Готовая запись в журнал: **QA74-1 background — BLOCKED по полноте и native окружению; source review PASS. QA74 Cron (0 видимых задач и technical notice) переиспользован без повторения. Дополнены source candidates gift CLI/after-commit hooks, подтверждены 12 workflow pins и read-only GET существующей queue. Bootstrap очереди изменяет store и возобновляет задачи, поэтому не использовался. Process metadata observer без args/env выполнен один раз в 20:03:08 МСК: один SHELL_NAME вне двух диагностических процессов, exit 0/stderr 0/stable guards; только текущий EUID snapshot, без вывода об отсутствии всех задач. Timeweb writes/install/app/job/mail/DB отсутствуют. Второй двухфайловый observer в 20:08:56 МСК подтвердил: все три maintenance gates выключены и exact roles не зарегистрированы в static config; runtime carriers/секреты не читались. Ближайший недостающий факт — существующий authoritative actor inventory с названным охватом и native metadata действующих consumers; неизвестные области остаются явно BLOCKED. Новых observers сейчас не назначено.**
