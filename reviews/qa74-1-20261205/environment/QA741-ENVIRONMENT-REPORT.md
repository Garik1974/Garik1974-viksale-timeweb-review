# QA74-1 — окружение, штатные привязки и границы доказательства

Baseline: `4cb96d75e0dc90d7562f4c029a70a1990abd3584`. Основная тестовая площадка: `https://viksale-review-cc131013.tw1.ru/`. Все действия в панели и SSH выполняет координатор; эта независимая ветка изучает закреплённые источники, готовит ограниченные наблюдатели и проверяет первички.

**Итог: BLOCKED для полной готовности окружения; разрешённые ограниченные чтения завершены.** Получено новое подтверждение PHP на существующей серверной странице провайдера; свежая панель связала отдельный тестовый домен Магазина с его каталогом; два native source pins совпали. У Доски условная роль shop_strip статически выключена. Получен один ограниченный snapshot процессов account. Объявленный DB input Магазина оказался pure JSON/base64 carrier. Его host/port совпадают со статическим Board input, а схема и username отличаются; поэтому grants Доски на Магазин не переносятся. Соединение с Shop DB не открывалось. Ни одно из этих наблюдений не приравнивается к фактически выбранной identity соединения web-PHP целевого сайта.

## Контексты, которые разделены в этом отчёте

| Метка | Что именно означает |
|---|---|
| `PANEL` | Сведения штатной панели о привязке домена, каталога и выборе PHP. |
| `WEB_PROVIDER` | Исполнение существующей PHP-страницы на имени сервера Timeweb, выбранном из поля «Хост». |
| `WEB_TARGET` | Исполнение в реальном HTTP-контексте конкретной тестовой площадки с её vhost, SAPI, окружением и фабрикой БД. |
| `SOURCE` | Совпадение исходников с закреплёнными байтами и статически доказанная цепочка вызовов. |
| `STATIC_CONFIG` | Ограниченный разбор конфигурационных данных в памяти сервера без исполнения PHP-конфигурации. |
| `CLI_METADATA` | Прямое соединение из наблюдателя с реквизитами, статически выбранными из тестовой конфигурации. |
| `ACCOUNT_SNAPSHOT` | Наблюдаемые в один момент процессы текущего EUID; это не полный реестр заданий. |

## Зачтено из QA74 без повторного запуска

Из [отчёта QA74](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-WEB-BINDINGS-REPORT.md) и его первичек зачтены следующие факты:

- Доступ к штатной панели и SSH; точный основной тестовый домен привязан к каталогу Доски. Выбор в панели — PHP 8.4.
- Статическая source-цепочка `/shop/` в **корне Доски** ведёт через reference reader к HTML. Она не доказывает текущую HTTP/vhost интерпретацию и не является фабрикой отдельного штатного Магазина.
- CLI PHP 8.4.28. Это отдельное наблюдение от новой серверной web-страницы провайдера.
- Статические роли Доски `public`, `client`, `security_writer` используют один tuple. Роли `staff` и `placement` не получили account assignment после сброса loader-ом секции accounts. Измеренное CLI-соединение подтвердило совпадение выбранной схемы и principal с этим tuple.
- В прямых grants этого account есть `USAGE` на глобальном уровне и `ALL PRIVILEGES` на шаблон схемы. `USAGE` не трактуется как глобальный доступ к данным. При `partial_revokes=false` шаблон имеет форму `LITERAL → ONE_CHAR → LITERAL`; он семантически шире одного буквального имени схемы. Доступ к какой-либо посторонней либо рабочей схеме не проверялся и не утверждается.
- Видимых enabled/applicable roles не было; пять видимых view используют `DEFINER` текущего account. Это ограничено доступностью метаданных данному account.
- Штатная страница Cron показала ноль видимых задач. Предыдущий `crontab -l` вернул техническое уведомление панели, а не полную выдачу cron. Эти чтения не повторяются.

Ключевые первички: [привязка панели](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-PANEL-BINDING.json), [PHP панели](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-PANEL-PHP.json), [Board CLI metadata](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json), [статический `/shop/` маршрут, V2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-TARGET-SHOP-ROUTE-V2.json).

Ранее скрытый условный account assignment закрыт новым static read ниже: shop_strip выключен, account не зарегистрирован. Grants заново не измерялись.

## Новое: существующая web-страница PHP провайдера

**PASS — только `WEB_PROVIDER`.** 5 декабря 2026 года, **19:49:39.628 МСК / 16:49:39.628 UTC**, координатор прочитал существующую страницу `https://<server>.timeweb.ru/phpinfo.php`. Имя сервера взято из видимого поля «Хост» авторизованной панели; equality origin с этим полем подтверждена без публикации имени сервера.

Разрешённая проекция показала:

| Факт | Результат |
|---|---|
| PHP Version | `8.4.28`, найден один заголовок версии |
| Server API | `UNKNOWN`: поле не найдено выбранной безопасной проекцией |
| Новый файл на сайте | Не создавался |
| Выгрузка phpinfo/config/env | Не выполнялась |
| Фактический web-runtime целевой площадки | Не доказан |

Первичка: [QA741-PROVIDER-WEB-PHP.json](QA741-PROVIDER-WEB-PHP.json).

Маршрут описан в официальных документах Timeweb: [«Настройка параметров PHP»](https://timeweb.com/ru/docs/virtualnyj-hosting/php/nastrojka-parametrov-php/) и [«Параметры сервера»](https://timeweb.com/ru/docs/virtualnyj-hosting/drugie-voprosy-i-instrukcii/parametry-servera/). Документы отдельно описывают создание страницы PHP в каталоге конкретного сайта; в этой работе такой файл не создаётся. Совпадение `8.4.28` с CLI является совпадением двух наблюдаемых значений, не доказательством одинакового web-контекста.

**Минимальный недостающий факт для `WEB_TARGET`:** существующий маршрут либо предоставленная провайдером метаинформация, которая связывает именно этот vhost с реально исполненными `PHP_VERSION` и `PHP_SAPI`. Обнаруженные handler-маршруты с bootstrap ensure/migrate/GC для такого чтения не используются. Обычные журналы доступа сами по себе не считаются запретом; исключены конкретные выявленные побочные операции bootstrap-а.

## Новое: отдельный исходный контекст штатного Магазина

**PASS — `PANEL` и два `SOURCE` pins; effective native binding пока BLOCKED.** В авторизованном репозитории найден полный manifest отдельного native Shop пакета. Он отличается от P55/P59-компонента с `VS_PRIVATE_DIR`/`vs.env` и от reference HTML в корне Доски.

Источник: `Garik1974/chatgpt-cloud-agent@af6024fca45c54ccf08e76de69664c1d9c2984d4`, [SHOP_PACKAGE_MANIFEST.json](https://github.com/Garik1974/chatgpt-cloud-agent/blob/af6024fca45c54ccf08e76de69664c1d9c2984d4/artifacts/c22a313ddc9e4773b30123255dd5187e/SHOP_PACKAGE_MANIFEST.json).

Источник задаёт отдельный test context:

- Origin: `https://viksale-shop-review-cc131013.tw1.ru/`.
- Root: `SEPARATE_NATIVE_SHOP_TEST_ROOT` — подтверждённый отдельный тестовый каталог, буквальный путь не публикуется.
- Document root: относительный `public_html` внутри этого каталога.

5 декабря, **20:01:00.920 МСК / 17:01:00.920 UTC**, координатор подтвердил эту привязку по фактическому `href` ссылки в раскрытой строке отдельного Shop: найдено ровно одно совпадение полного ожидаемого origin, каталог совпал с source root. Настройки не изменялись. [Первичка](QA741-NATIVE-SHOP-PANEL-BINDING.json). Ранее усечённая подпись домена и отсутствие полного имени в `innerText` не использовались как доказательство отсутствия домена.

| Точный относительный путь | Байт | SHA-256 |
|---|---:|---|
| `public_html/shop/index.php` | 16 843 | `c86248e3213d05a677b740669913911c77478013d09eedf8810871ec01ccf5db` |
| `public_html/shop/lib/Db.php` | 6 598 | `e019ee57b230a31c144085653feedd59c2ca715bc8b881ec21ccb16d0f08bddf` |
| `config/shop.php` | 3 636 | `ab51aefae68a58bfbb13ba6111f4ecd2ffbb487a87481bd7fc91530580475d6a` |

Полный source manifest содержит 923 файла пакета; исходная native сборка проверяла 916 исходных файлов. Сам факт сборки или загрузки архива не используется как доказательство нынешней установки. Source-derived runtime candidates — `config/db.local.php` и `config/shop.runtime.php`; в первом новом чтении их содержимое не читается. Файлы ключей SSO и пароль preview исключены.

Полный `config/shop.php` доступен в закреплённом PATCH_BUNDLE и совпал с manifest pin. Его исполнение ради метаданных недопустимо: loader читает SSO-ключи, вызывает `putenv` и изменяет session options. Сам loader не содержит DB factory. Фабрику нужно установить по точному `shop/lib/Db.php` и вызывающему entrypoint, без исполнения приложения.

Первичка источников: [QA741-NATIVE-SHOP-SOURCE-REFERENCE.json](QA741-NATIVE-SHOP-SOURCE-REFERENCE.json). Integrity: [SOURCE-INTEGRITY.json](sources/SOURCE-INTEGRITY.json). Для manifest восстановлены CRLF после текстовой нормализации connector-а и удалён один добавленный terminal LF; восстановленные байты одновременно совпали с Git blob `1f0ad36db99d64c5b81b1b05cd271e44f3f36088` и исходным SHA-256 `d4d731535ee3ee37c078aa00e9d09034da93009949b35296c5723821b281e812`, размер 297 053 байта. Это проверенное восстановление исходных байтов, не неучтённое изменение источника.

### Первое чтение Магазина и точная причина остановки

Наблюдатель `read_native_shop_source_shapes.py` ([provenance](QA741-SAFE-OBSERVER-PROVENANCE.json)), SHA-256 `20004cd1551bb1c4c6663df5fdfe79311d8f1e73b26b4aa914b30b4212194ce0`, был выполнен после точной свежей panel binding.

Он читает только три source файла из таблицы, проверяет все три pins, затем запускает фиксированный PHP tokenizer через `php -n` с отключёнными побочными функциями. PHP-код источников не исполняется. Наружу выходят только структура, известные DB selectors, допустимые source-relative пути и глубина `dirname`; неизвестные literals, имена окружения и переменных редактируются. Два runtime candidate файла получают только `O_PATH`/stat. Внешние вызовы, подключения БД, чтение ключей и protected handler config исключены.

**BLOCKED — 20:01:46.800 МСК / 17:01:46.800 UTC**, до tokenizer/PHP execution и до извлечения runtime-полей. [Первичка](QA741-LIVE-NATIVE-SHOP-SOURCE.json) показывает: native `index.php` и `Db.php` совпали с таблицей; текущий `config/shop.php` не совпал с историческим review-loader pin. Буквальные байты этого файла читались в RAM только для pincheck, его неизвестное содержимое и хеш не экспортировались и не интерпретировались. Это не доказательство drift: текущая lineage loader-а пока не установлена.

`config/db.local.php` существует и прошёл stat guards; `config/shop.runtime.php` отсутствует по stat. Содержимое обоих runtime candidates не читалось. Свежего подключения Shop к БД не было.

Новые authorized activation/privacy архивы, включая nested closure source, не содержат замены `config/shop.php` либо нового pin. Узкий поиск source lineage нашёл исходный manifest, но не объяснение текущих байтов. [Локальная проверка V1](QA741-NATIVE-SHOP-SOURCE-LOCAL-REVIEW.json); [provenance V1](QA741-SAFE-OBSERVER-PROVENANCE.json).

**Continuation 002 подготовлен:** `read_native_shop_factory_shapes_002.py` ([provenance](QA741-SAFE-OBSERVER-PROVENANCE.json)), SHA-256 `89a3279bae845207ec4cb611308ae3d53a3b98d6aeea3c6a7cbcb3db9b239eb7`. Он читает только два уже совпавших source файла, чтобы получить новую информацию о фабрике и порядке её вызовов. Unknown `config/shop.php` и runtime stat не повторяются. Это снимает избыточную зависимость source-анализа `Db.php` от неизвестного settings loader-а, сохраняя exact pin guard на каждом читаемом файле. [Preparation](QA741-NATIVE-SHOP-FACTORY-002-PREPARATION.json), [provenance](QA741-SAFE-OBSERVER-PROVENANCE.json). 002 был выполнен, но полная JSON-первичка потерялась при ограничении terminal buffer: BEGIN отсутствует, END присутствует. [Capture evidence](QA741-SHOP-FACTORY-002-CAPTURE-LIMIT.json). По 002 source topology не принимается.

Continuation 003 меняет только вывод: вместо большой index shape — ограниченные dependency/order flags; для Db — полные функции с PDO constructor либо db.local dependency, с явным bound; весь JSON ограничен 18 000 символов. Fixed source paths, pins и read guards сохранены. SHA-256 `34bbccb712c893d3c47664f5b4c3c7a9deb2213d82373de407e127286195a364`; [preparation](QA741-NATIVE-SHOP-FACTORY-003-PREPARATION.json). **PASS — `SOURCE` projection, 20:10:41.886 МСК / 17:10:41.886 UTC.** [Полная первичка 003](QA741-LIVE-NATIVE-SHOP-FACTORY-003.json) получена с обоими markers. В entry найден один settings require и autoload registration; прямых `Db::` references в этом файле нет, поэтому порядок полной цепочки не доказан.

Полное выделенное тело `pdo()` имеет 103 tokens. Оно требует `config/db.local.php` от корня, вычисленного как `dirname(__DIR__, 3)`, и использует поля `host`, `port`, `name`, `user`, `pass`. Конструктор в безопасной проекции имеет скрытый identifier `ID:I2`; `contains_new_pdo=false`. Поэтому он не называется доказанным прямым `new PDO`, и не утверждается, что неизвестный settings loader либо обёртка конструктора не влияют на соединение. Нового соединения БД не было.

Последний bounded шаг завершён. Первая версия допускала только literal return array и остановилась **20:14:18.407 МСК / 17:14:18.407 UTC** с `STATIC_EXPRESSION_UNSUPPORTED`; это ограничение parser-а, а не доказанный дефект конфигурации. [Первичка попытки](QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT.json).

**PASS — `STATIC_CONFIG`, 20:16:18.671 МСК / 17:16:18.671 UTC.** V2 добавила ранее проверенную строгую грамматику pure JSON/base64 carrier, не исполняя PHP. [Финальная первичка](QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json) подтвердила `PURE_JSON_BASE64_CARRIER`, сопоставимые типы пяти объявленных полей и стабильность всех anchors/files. В памяти повторно разрешён тот же Board test input; его grants и серверная identity повторно не читались.

Host и port двух статических inputs равны; schema и username различаются. Полный tuple поэтому различается. Значения, raw identities и runtime hashes не экспортированы; сравнение секретного поля здесь не публикуется. **Grants Доски нельзя считать grants Магазина.** Нужна самостоятельная привязка отличающихся Shop schema/principal к подтверждённому тестовому контексту до любого нового соединения.

Нет PHP/config evaluation, PDO, network, mail, protected handler config либо чтения неизвестного Shop settings loader-а. Unknown settings loader и скрытый constructor identifier остаются явными ограничениями: этот результат касается объявленного входного файла и не доказывает выбранную web identity. [Безопасный SHA manifest наблюдателей](QA741-SAFE-OBSERVER-PROVENANCE.json), [V2 preparation](QA741-NATIVE-SHOP-STATIC-DB-INPUT-V2-PREPARATION.json).

**Stop:** отсутствие точной panel binding, несовпадение pin, symlink/ownership/stability mismatch либо недоступный `O_NOATIME` означает остановку без чтения соседних файлов. После source-shape возможен отдельный reviewed static-config → RAM → прямой PDO metadata observer, только если фабрика и тестовый tuple разрешимы. Нельзя автоматически использовать P55/vs.env или считать Board-root `MISSING` доказательством исчезновения native Shop.

## Новое: ограниченный разбор условного `shop_strip` account Доски

В [закреплённом native source](QA741-BOARD-OPTIONAL-SOURCE-REFERENCE.json) `private/shop-strip/BoardShopStrip.php` найден вызов `vsFullBoardFeature('shop_strip')` и `vsFullBoardDatabase('shop_strip')`. Ранее выведенная QA74 loader shape содержала одну дополнительную условную account-ветку. Подготовлен новый разбор именно этого условия, без повторного PDO и без проверки посторонней схемы.

`read_board_optional_binding.py` ([provenance](QA741-SAFE-OBSERVER-PROVENANCE.json)), SHA-256 `f8d67471638aca8cfcd6057ab9c302dafee6cab7c8a80725613cae3cca12c771`, читает ровно два файла прежнего подтверждённого Board root: pinned `config/full-board.php` и его pure JSON/base64 carrier `config/full-board.runtime.php`.

Он проверяет точный runtime selector, выражение `enabled === true` и единственный account assignment внутри соответствующего `if`. Выводит только `enabled`, регистрацию account в статической конфигурации и, если ветка включена, equality labels по полям к уже известному Board tuple. Реквизиты остаются в RAM. Никакого PHP, PDO, SQL, app bootstrap, network или mail. [Локальные synthetic parser cases](QA741-BOARD-OPTIONAL-LOCAL-REVIEW.json); [provenance](QA741-SAFE-OBSERVER-PROVENANCE.json).

**PASS — `STATIC_CONFIG`, 20:01:27.981 МСК / 17:01:27.981 UTC.** [Первичка](QA741-LIVE-BOARD-OPTIONAL-BINDING.json) подтверждает exact loader pin, pure JSON carrier и точную conditional shape. `shop_strip.enabled=false`; account `shop_strip` этой веткой не регистрируется. Поскольку ветка выключена, её реквизиты не разрешались и подключение не предпринималось. Это закрывает один ранее скрытый static account assignment; фактическое исполнение web-ветки не наблюдалось.

## Фоновые потребители

Независимая source-ветка оформлена в [отчёте background](background/QA741-BACKGROUND-SOURCE-REPORT.md). Старые Cron UI и `crontab -l` зачтены без повтора. Проверены 12 неизменных workflows baseline и native queue источники. Существующий GET `/tasks` допустим только для уже работающего, заранее установленного экземпляра: запускать queue server ради чтения нельзя, его bootstrap создаёт SQLite/WAL и возобновляет задания.

**PASS — частичный `ACCOUNT_SNAPSHOT`, 20:03:08.407 МСК / 17:03:08.407 UTC.** Один `ps` текущего EUID показал один процесс класса `SHELL_NAME` после исключения двух диагностических процессов. Args/env не запрашивались; PID, UID, исходные имена и raw output/hash не экспортировались. Команда завершилась с кодом 0, stderr пустой, root/binary guards стабильны. [Первичка](background/QA741-LIVE-PROCESS-METADATA.json). Этот результат не доказывает отсутствие фоновых потребителей вне момента и области snapshot.

**PASS — три ограниченных maintenance gates, `STATIC_CONFIG`, 20:08:56.801 МСК / 17:08:56.801 UTC.** Из exact pinned Board loader и pure literal example, без runtime-carrier/секретов/PHP/DB, установлено: `listing_expiry`, `review_correction_expiry`, `favorite_maintenance` имеют `enabled=false`; ни один из этих accounts не зарегистрирован после reset. Приложение и задачи не запускались. [Первичка](background/QA741-LIVE-BOARD-MAINTENANCE-GATES.json). Этот результат относится к трём source-проверенным gates, а не ко всем возможным фоновым системам.

Полный inventory нельзя выводить из нуля видимых Cron, отсутствия YAML `schedule`, нуля текущих PHP-процессов либо отсутствия известного имени скрипта. Задания могут быть dormant, запускаться push/manual producer-ами или находиться во внешнем worker/service scope. Для каждого класса требуется либо авторитетный реестр, либо точный ограниченный scope и недостающий факт.

## Итог по веткам и точный следующий шаг

| Ветка | Итог | Среда и доказательство | Ближайший недостающий факт / действие |
|---|---|---|---|
| PHP провайдера | **PASS**, узкая проекция | `WEB_PROVIDER`; [версия 8.4.28](QA741-PROVIDER-WEB-PHP.json), 19:49:39 МСК | Server API выбранной проекцией не найден. Не переносить provider version на целевой vhost. |
| Фактический web-PHP целевого сайта | **BLOCKED** | `WEB_TARGET`; panel 8.4 и CLI/provider 8.4.28 не замыкают контекст; [baseline route audit](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-WEB-BINDINGS-ROUTE-AUDIT.json) | Существующее provider/site-specific свидетельство, связывающее target vhost с исполненными PHP_VERSION/PHP_SAPI. В изученных источниках допустимый endpoint не установлен; HTTP POST к side-effecting handlers не выполнялся. |
| Доска: прямые метаданные и статические роли | **PASS** в наблюдённой области; полная web binding **BLOCKED** | `CLI_METADATA` QA74 + новый `STATIC_CONFIG`; [shop_strip false](QA741-LIVE-BOARD-OPTIONAL-BINDING.json) | Реальный web account и полный effective/transitive scope. Измеренный schema wildcard шире одного буквального имени; чужие и рабочие схемы не проверялись. |
| Отдельный native Shop: привязка, source и объявленный input | **PASS**, ограниченная область | `PANEL` + `SOURCE` + `STATIC_CONFIG`; [panel](QA741-NATIVE-SHOP-PANEL-BINDING.json), [factory 003](QA741-LIVE-NATIVE-SHOP-FACTORY-003.json), [input V2](QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json) | Ни одна проверка не объявляется исполнением настоящей web factory. Исторический shop.php pin не совпал; текущая settings lineage не установлена. |
| Native Shop: identity и grants | **BLOCKED** | Нового SQL-соединения не было; schema/username статического input отличны от Board | Сначала самостоятельное подтверждение тестового назначения отличающихся Shop schema/principal штатной панелью или авторизованным source mapping. Затем возможен отдельный reviewed metadata-only read; значения не требуются в чате. Board grants не переиспользуются для этого account. |
| Фоновые consumers: новые ограниченные факты | **PASS**, частичный охват | [Current-EUID snapshot](background/QA741-LIVE-PROCESS-METADATA.json) + [три maintenance gates false](background/QA741-LIVE-BOARD-MAINTENANCE-GATES.json) | Старый Cron повторно не читался; задачи не запускались. |
| Фоновые consumers: полный реестр и native права | **BLOCKED** | [Независимый background report](background/QA741-BACKGROUND-SOURCE-REPORT.md) | Авторитетный current registry с границами account/service/external и безопасной привязкой действующих consumers к тестовым корням/БД. Ноль видимых задач и один shell в snapshot полноту не доказывают. |

## Завершение и режим безопасности

Последнее live чтение среды завершено **5 декабря 2026 года в 20:16:18.671 МСК / 17:16:18.671 UTC**. Новых live observers после него не назначено. Следующие пункты в таблице — точные недостающие доказательства для дальнейшего этапа, а не автоматически разрешённые подключения к неизвестной БД или предложение установить endpoint.

Подготовленные чтения файлов сайта использовали фиксированные пути, проверку владельца, no-follow/no-atime и повторную проверку неизменности. Наблюдатели передавались через stdin и не устанавливались на Timeweb. Значения конфигурации, credentials, PII, рабочие строки и необработанные grant identities не публикуются. Код и transport с буквальными host-root literals остаются вне публичного пакета; публикуются безопасные SHA/provenance и primary receipts.

Основной домен не переключался. Установка, DB/file writes, отправка писем и запуск приложения или фоновых задач на Timeweb этой веткой не выполнялись. PHP использовался только в фиксированном tokenizer-е исходников; strict config-data projections выполнялись в Python без PHP. Изолированные тесты QA73 и закрытые ветки QA74 зачтены без повторения.
