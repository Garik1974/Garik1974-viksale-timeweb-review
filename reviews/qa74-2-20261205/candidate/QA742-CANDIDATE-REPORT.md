# QA74-2 · точный состав кандидата и входов QA74-3

**Фиксация известных входов — PASS. Новая полная HTTP-приёмка — не выполнялась.** Состав установлен по фактическим байтам закреплённых архивов от baseline `b6a0dd66855619a27188d5a808480c294fdaa397` и первичкам QA73/QA74-1. Код приложения, прежние архивы и закрытый почтовый callback не менялись. В этой ветке не запускались PHP, MySQL, браузер, фоновые задания или обращения к Timeweb.

Кандидат состоит из четырёх ранее согласованных файлов native-входа и двух неизменённых файлов нового test-only почтового модуля. Полные исходные приложения и зависимости сохранены отдельными пакетами. Дополнительного согласованного набора login-файлов вне этих источников не обнаружено; его существование не предполагается. Все точные размеры, SHA-256, Git blob и ссылки на исходные коммиты приведены в [машинном freeze](QA742-CANDIDATE-PINS.json).

## 1. Что заморожено

Основная проверка охватила 1 326 членов шести архивов: исходный QA72 native-пакет, его фактический QA73 continuation, Board-003, Commerce-002, QA74-1 mail и исходный четырёхфайловый кандидат. Это число членов архивов, включая повторяющиеся исходники, а не число уникальных файлов приложения. Все 383 файла native-приложения совпадают между исходным QA72 и принятым QA73; обе накладки QA73 меняли только тестовую обвязку. [Полный список членов и хешей](QA742-ARCHIVE-MEMBER-PINS.json).

Для восстановления нужны следующие четыре самостоятельных входа:

| Вход | Байты | SHA-256 | Назначение |
| --- | ---: | --- | --- |
| [QA73 native](inputs/qa73-native-account-input.zip) | 1 384 375 | `b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1` | Принятый native customer account и точный кандидат входа |
| [QA73 Board-003](inputs/qa73-board-input-003.zip) | 1 325 553 | `164786775c94a4842a97688734f102d2e007616257375901c3643a7e8c3bef48` | Отдельный Board app, 15 исходных DDL, синтетические данные |
| [QA73 Commerce-002](inputs/qa73-commerce-concurrency-input-002.zip) | 1 362 514 | `7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6` | Отдельный компонент P55/P59 и принятый сценарий API/адаптера |
| [QA74-1 closed mail](inputs/qa741-mail-input.zip) | 21 355 | `409955dcf9eecdd7f1492cb2f6ba66fa21bcec3a404d3775c1e326d30541cb81` | Неизменённый callback, отключённый пример политики, шлюз и девять тестов |

У native используется архив, совпадающий с фактической runtime-квитанцией QA73. Старый локальный архив с SHA `6086672ad002be3dca55ac37f1842f9911d8edf380fbfa00d3181bbd8cb4d4e7` исключён: его ZIP-метаданные отличались от Windows-материализации. Это не изменение приложения. Принятый `b060…580b1` восстановлен ранее с точным `ZipInfo.create_system=0` и сейчас повторно проверен только по байтам. [Квитанция фактического входа](evidence/QA73-NATIVE-INPUT-RECEIPT.json).

Дополнительно установлен точный исходный компонент P55/P59 — **136 файлов** внутри авторизованного QA65-пакета. Его размер — 1 294 689 байт, SHA-256 `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7`. Совпадение Git blob внешнего QA65 ZIP с baseline, исходный commit/member и все 136 внутренних пинов сохранены в [квитанции с точным указателем на авторизованный источник](QA742-P55-FULL-SOURCE-INPUT.json). Полный ZIP **не вложен** в новую публикацию: один дополнительный JS содержит встроенные реквизиты/контакт оператора. Значения не включены в отчёт, исходник не маскировался и не изменялся. `config59.php` отдельно разобран как literal table/UI/permission-policy; он не содержит operational DB/mail credentials, но это не означает отсутствия настроек вообще. [Безопасная privacy-квитанция](QA742-P55-SOURCE-PRIVACY-REVIEW.json).

Для QA74-3 подготовлен [отдельный источник 11 frontend assets](inputs/qa742-p55-frontend-source-11.zip): **104 063 байта**, SHA-256 `02314c0b7a190685267e2a0a94b0ae624314db4d48a54ec86b1ee69c37ab35bc`. Каждый файл побайтно совпадает с исходным member; код не менялся. Из 12 обязательных assets один — `js/vs-suggest.min.js` — содержит hardcoded `tel:`-контакт и оставлен только как точный origin/member/SHA pointer. Его байты известны и доступны в исходном закрытом репозитории; самостоятельный новый frontend ZIP включает **11/12**, что явно записано в [машинном input receipt](QA742-P55-FRONTEND-INPUT.json). Ни новая версия с замаскированным контактом, ни полный 136-file ZIP не выдаются за вложенный кандидат.

## 2. Согласованные файлы штатного входа

Точный исходный кандидат опубликован в commit `6ad14fe4b0ab0f15d2c2ed219b07bca91e88448e`. Его архив — 99 336 байт, SHA-256 `27102a8ae34f455a88ec4ff579dc2998d6b6492ec3be46c7440775e5c5b7b7fb`; нынешний baseline содержит тот же Git blob. Каждая `after`-версия совпала с реальными файлами принятого native-пакета и Board-пакета. Исходные `before`-версии сохранены внутри оригинального архива. [Кандидат с before/after и откатом](inputs/VikSale-QA72-Native-Route-UI-Test-Candidate.zip).

| Путь | Байты after | SHA-256 after |
| --- | ---: | --- |
| `public_html/lib/ClientPage.php` | 6 057 | `29ae87a4d70fa37e9d5f2d9632b9958bdf4cbad1eb17e5ce74abb07e3bfedbf1` |
| `public_html/client-entry.php` | 27 035 | `cf0a872c7e633bdf07a6071ba8896fb23bbc9afe345f869b9de63234bd2aeffc` |
| `config/source-pins.json` | 73 962 | `dc3408f57a576d7d405ff6d37f1e9bc362a49cbeb3f4e19ca92c607d71192b5d` |
| `public_html/.htaccess` | 6 704 | `8f4e3b5688abd8dfc1e8dfabbb952a5c489d36f4011b8cc2a26fd2bc14ad6547` |

Штатная customer-цепочка замкнута в этих источниках: точные method/path rewrite → `__viksale_dispatch.php` → `board-dispatch.php` → `customer-dispatch.php` → `client-entry.php` → native OTP/session handlers. Фиксированы `/account/login`, POST отправки и проверки кода, `/account/`, обзор API и POST выхода. Полная исходная app-копия сохранена; выделенные 17 route/gateway-пинов в отчёте служат объяснением, а не заменяют полный набор зависимостей. [Карта native-входа](QA742-NATIVE-LOGIN-MAP.json).

Для staff присутствует внутренний POST `/admin2/api/login?action=password|code|resend`, ведущий к `admin-login.php` и `VsDashAccess.php`. Четырёхфайловый QA72 `.htaccess` не прикрепляет этот POST к внешнему маршруту: он разрешает GET/HEAD login-view сотрудника. Поэтому девять CLI-тестов доставки не считаются полной staff HTTP-приёмкой. Этот отдельный attachment нужен только если соответствующий сценарий включён в QA74-3. [Та же карта](QA742-NATIVE-LOGIN-MAP.json).

## 3. Неизменённый закрытый почтовый кандидат

Новый код — `private/test-mail/ClosedTestLoginMail.php`, 6 058 байт, SHA-256 `36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4`. Отключённый пример `config/closed-test-mail.example.php` — 685 байт, SHA-256 `108fb802cf1d7cc2af8a58bb3e5330d36653f53e788754781c6826d4084bf6a2`. Оба файла скопированы без изменения. Все 11 членов mail ZIP также совпали с отдельными Git blobs опубликованного baseline.

Native gateway `FullBoardEnvironment.php` и две его зависимости (`PrivateWebFiles.php`, `board-database.php`) совпадают с принятым QA73 app. Они включены в mail input как исходные зависимости и не являются новым патчем. Шлюз по-прежнему вызывает выбранную конфигурацией Closure. [Полные пины](QA742-CANDIDATE-PINS.json).

**QA74-1 9/9 засчитываются в исходной области:** неизменённые gateway/callback/input, PHP **8.3.6 CLI**, `mbstring`, отключённые PHP `mail()` и URL fopen, реальный приёмник на literal `127.0.0.1`, временная аутентификация, режим `DISPOSABLE_VM_LOOPBACK`. Два положительных случая доставили по одному полному SMTP-сообщению; семь отрицательных не вызвали транспорт. Запуск — `47545143550`; первичка сформирована **05.12.2026 17:01:55 UTC / 20:01:55 МСК**. MySQL этот тест не использовал. Ограничение egress на уровне ядра не заявлялось. [Первичный результат](evidence/QA741-MAIL-RESULT.json), [измеренная среда и очистка](evidence/QA741-EXECUTOR-RESULT.json).

Прежний native HTTP input выбирает `CustomerLoginMail.php` через `harness/bootstrap.py::CONFIG_SUFFIX` и `harness/mail_control.py::SyntheticMailCallback`. Новый callback там автоматически не зарегистрирован. Для будущего HTTP-сценария нужен отдельный reviewed test-only loader: полный `test_policy`, disjoint `.invalid` allowlists, временный локальный порт и секрет в RAM. Прежние синтетические адреса `.example.test` не проходят новую политику. Кроме того, native OTP должен выдать само приложение; QA74-1 передавал заранее подготовленные subject/body непосредственно шлюзу. Значит, будущая обвязка должна наблюдать native-код в памяти закрытого приёмника. Копирование архива или успешное восстановление файлов этого поведения не подтверждает. [Конкретные входы следующего этапа](QA743-REQUIRED-INPUTS.json).

## 4. P55/P59: точные маршруты и граница старого PASS

В настоящем исходном `index.php` уже есть вызов `vsBrowseRoute` из `lib/VsPublicBrowse.php`. Для **POST `/api/v7/shop/checkout`** цепочка определена как `index.php` → `vsBrowseRoute` → `vsBrowseDispatch` → `lk-pro-sitelink.php` → `shop.php::vssA_checkout`. Тот же finite router содержит POST `cart-set` и 16 GET-действий. Комментарий тестового `shop_front.php`, будто закреплённый QA65 index не имеет P55-dispatch, не соответствует фактическим байтам: index делегирует маршрутизацию библиотеке. Его код не исправлялся; несоответствие комментария зафиксировано. [Точная карта всех путей и source pins](commerce-map/QA742-COMMERCE-ROUTE-MAP.json).

QA73 использовал иной вход для P55: `harness/shop_front.php`, скопированный в `__viksale_dispatch.php`, напрямую подключал `api/v7/shop.php` и сохранял REQUEST_URI. Для P59 этот же адаптер переходил в настоящий `index.php`. Принятый concurrency результат остаётся действительным для этой испытанной цепочки и одной синтетической БД; он не доказывает ещё не проверенную внешнюю цепочку P55 через native front controller. Повторный concurrency-тест для данной source-задачи не нужен.

P59 читает тот же заказ через **GET `/api/v7/admin/dash-shop?action=order&id=<номер>`**, с разрешённым admin2-alias при его штатных gates. В P55 есть числовой SQL `id` и строковый `number`; в параметре P59 `id` ожидается именно `number`. Связь задают общие `vs_biz_orders`, `vs_biz_order_items`, `vs_biz_stock`. Статус берётся из той же строки заказа. GET P59 также вызывает audit-log и не является пригодным read-only probe для Timeweb. [Карта P59 и соответствие идентификаторов](commerce-map/QA742-COMMERCE-ROUTE-MAP.json).

Обнаружен конкретный неполный контракт: finite router открывает **18** API-действий, а endpoint содержит **58** handlers. Оригинальный JS вызывает в том числе `quote`, `checkout-info`, `cart-guest`, отсутствующие в этом finite наборе; также отсутствуют страницы `/market/cart/` и `/market/done/<checkout_id>/`. Само наличие handler не подтверждает внешний маршрут, а прямой query `action=` к `shop.php` его не заменяет. Это source-находки, без новой HTTP-попытки. [Пределы маршрутов и недостающие входы](commerce-map/QA743-COMMERCE-MISSING-INPUT.json).

Проверяемая внешняя привязка относится к **отдельному компоненту P55/P59**, который QA65 собирает в `components/p55-p59/source/` и явно не накладывает на active webroot. Board catch-all `.htaccess` ведёт `/shop/` и `/market/` к `ExactReferenceReader` и статическому HTML. Отдельный native Shop test-root, наблюдённый ранее в панели, использует другую исходную фабрику. Эти три контекста не объединяются по совпадению слова «магазин». Новая source-карта не выдаётся за измерение живого HTTP/vhost. [Source-карта](commerce-map/QA742-COMMERCE-ROUTE-MAP.json).

## 5. Совместимость и следующий вход

| Компонент | Проверенные ранее параметры | Что требуется источниками / предел вывода |
| --- | --- | --- |
| Native customer account | PHP 8.3.6 CGI, MySQL 8.0.46, Apache 2.4.58; Chrome 158.0.8127.89, Playwright 1.65.3 | Завершённый capability gate проверял PDO/mysql, mbstring, ctype, json, session, hash, openssl, filter, fileinfo; native gateway требует MySQL ≥8.0, запрещает MariaDB и сверяет exact configured server-version/identity. |
| Board same-ID | PHP 8.3.6 CGI, MySQL 8.0.46, GD/WebP подтверждён | Отдельные schema/fixture. Старый PASS не означает проверенный новый mail overlay. |
| P55/P59 | PHP 8.3.6 CGI, MySQL 8.0.46; capability gate и Sodium проверены | PDO native prepares, транзакции/row locks, JSON, sodium key shape. DDL comments допускают MariaDB 10.5+, но такой runtime не проверялся. |
| ClosedTestLoginMail | PHP 8.3.6 CLI, mbstring, реальный loopback SMTP; без MySQL | Старые 9/9 относятся к этой точной конфигурации. CGI/native HTTP и иной набор ограничений функций — отдельный профиль. |

Указанные расширения native/P55 установлены по исходному обязательному gate и факту завершённого принятого runtime, а не по отдельному новому `php -m`. Полный минимальный PHP для всего продукта не сертифицировался: фиксируется фактически проверенный 8.3.6 и необходимые исходные API. Историческое поле Timeweb 8.4.28 в QA73 не используется как новая характеристика стенда. [Сравнение native/Board/mail](QA742-RUNTIME-PROFILES.json), [сравнение Commerce](commerce-map/QA742-COMMERCE-RUNTIME-PROFILE.json).

**Ближайший шаг QA74-3:** подготовить конкретный test-only HTTP attachment нового mail callback, выбрать и закрепить отдельную P55 source-to-webroot привязку и конечный набор путей. Для frontend использовать 11 приложенных исходников и объявить точное разрешение 12-го member из существующего авторизованного private origin с проверкой SHA, без повторной публикации встроенного контакта. Затем явно разрешить route-пробелы и измерить фактический объединённый профиль. До этих входов будущая native HTTP-приёмка имеет статус **BLOCKED**; готовность четырёх сохранённых сценарных пакетов к независимому восстановлению — **PASS по байтам**. Полный список причин и минимальных действий находится в [QA743-REQUIRED-INPUTS.json](QA743-REQUIRED-INPUTS.json).

## 6. Целостность доказательств

Шесть первичных JSON сверены с Git blob текущего baseline и сохранены без преобразования. Для native primary Git-копия использует LF, а runtime receipt описывает исходные Windows CRLF: соответствующие SHA не смешиваются. LF native result — `4e7024b4…9d93`; исходный CRLF — `3b574dbc…3c9d`. Обратимая нормализация и оба полных хеша уже доказаны отдельной [квитанцией](evidence/QA73-NATIVE-ARTIFACT-VERIFICATION.json). [Ссылки, размеры и полные хеши всех переиспользованных первичек](QA742-RUNTIME-PROFILES.json).

Основной домен, Timeweb, текущие конфиги, реальные учётки и рабочие строки БД не затрагивались. Публикацией в закрытый репозиторий и новым restore-run управляет координатор отдельно; эта ветка выполнила только чтение авторизованных источников, вычисление хешей и создание точных локальных копий.
