# QA74-3: Доска через штатные HTTP-входы

## Область и исполнение

Этот новый harness предназначен для **отдельной новой VM и одноразового WSL1**. Он продолжает опубликованный QA74-2 `93449b4e27d460b40b1834c1d9051a5a61401bf5`; старые PASS и их исходные архивы сохранены. Старые `run.py`, `linux_flow.py`, `fixture_setup.py` и тесты с внедрением сессии здесь не запускаются.

```text
python3 -B /opt/viksale-qa743-board/harness/run.py --package-root /opt/viksale-qa743-board --artifact-dir /opt/viksale-qa743-board-results --isolation-mode DISPOSABLE_VM_LOOPBACK
```

Внешняя обвязка помещает три неизменных ZIP в `archives/native.zip`, `archives/board.zip`, `archives/mail.zip`. Это только транспортные имена: исходные имена, размеры и SHA256 находятся в `SOURCE-MAP.json` и в коде проверки. Новый малый ZIP содержит только этот harness, три новых подключения, документацию и манифест.

Обязательны Ubuntu 24.04 WSL1, Python stdlib и пакеты `ca-certificates`, `openssl`, `mysql-server-core-8.0`, `mysql-client-core-8.0`, `php8.3-cli`, `php8.3-cgi`, `php8.3-mysql`, `php8.3-mbstring`, `php8.3-gd`, `lighttpd`, `lighttpd-mod-openssl`. Версии пакетов, CLI и CGI измеряются заново. Исходные 255 PHP-файлов повторно не проверяются синтаксически; проверяются только три новых PHP-подключения. Сам HTTP также возвращает безопасные заголовки SAPI/version/modules, чтобы отличить реальный CGI-worker от CLI.

## Подключение без изменения штатных обработчиков

Материализуются все исходные входы отдельно. 380 общих файлов Native и Board имеют одинаковые SHA256; Board дополняет их двумя точными JSON-формами. Рабочий корень копируется из 382-файлового Board input. Все три файла native gateway из mail input побайтно сверяются с этим корнем. После HTTP повторно сверяются все 382 файла, frozen mail callback и три новых подключения.

| Новое подключение | Назначение |
|---|---|
| `attachment/full-board.php` | Читает приватный JSON-носитель, созданный внутри нового стенда, и выбирает неизменный `ClosedTestLoginMail.php` как `mail.send`. Не создаёт пользователя, сессию или завершённый фактор входа. |
| `attachment/board-http-router.php` | Конечный allowlist методов и URI; передаёт исходный запрос в неизменный `__viksale_dispatch.php`. Не меняет HTTPS, Host, Origin, cookie, CSRF, роль или session. |
| `attachment/public-database.php` | Добавляет отсутствующее в входном корне имя `boardPublicDatabase()`, делегируя штатному `vsFullBoardDatabase('public')`. Это тот же тип подключения, который требовался принятой ветке Board. |

Существующий `.htaccess` не редактируется. Его отсутствие POST-привязки staff API закрывает явно выделенное подключение тестового lighttpd. Поэтому результат относится к этому новому закреплённому HTTP-подключению, а не утверждает, что исходный `.htaccess` уже покрывал данный маршрут.

Frozen callback требует `board_origin=https://viksale-review-cc131013.tw1.ru`. Это значение используется только как локальная виртуальная identity в Host/SNI и собственном тестовом TLS-сертификате. HTTPS-клиент соединяется строго с literal `127.0.0.1`, передавая исходный Host. DNS этого домена и соединения с Timeweb не выполняются. MySQL и SMTP также слушают только `127.0.0.1`.

## Штатная цепочка

1. Создать свежий собственный datadir MySQL и пустую отдельную схему. Импортировать точные 15 DDL в прежнем порядке; изменить только привязки имён схемы и локальных principals. Столбцы, ограничения, процедуры и представления не ослабляются. Fixture principals, кроме public, получают DML в этой синтетической схеме; это не подтверждение минимальных прав Timeweb.
2. Посеять только синтетическую географию, категорию и двух пользователей. Автор — существующий активный профиль с подтверждёнными синтетическими email/телефоном. У сотрудника `users.role=admin` и отдельное штатное разрешение `vs_admin_roles.role=moderator`. Случайный пароль сотрудника только в памяти; в БД находится штатный password hash. Таблицы OTP, сессий, черновиков, объявлений, фотографий и модерации, а также PHP session stores проверяются пустыми до HTTP.
3. GET `/account/login` → CSRF штатной страницы → POST `/account/api/enter/send` → реальный SMTP DATA в закрытый приёмник → POST `/account/api/enter/check` с полученным кодом → GET `/account/`. Проверяются штатные cookie attributes, ротация сессии, использованный OTP, запись активной сессии и успешного журнала входа. Коды из БД не читаются.
4. GET scope → POST create-v3 → POST raw PNG photo-upload-v1 → GET owner preview → POST publish. Все nonce/revision/CSRF берутся или создаются по штатному контракту. Входные черновик/объявление/фото не посеяны. Связанный ID возвращает приложение. До модерации публичные карточка и фото должны возвращать 404, статус БД — pending.
5. Гостевой GET review обязан перенаправить в штатный login. GET `/admin2/login.php` → POST `/admin2/api/login?action=password` → новый реальный SMTP DATA → POST `action=code`. После пароля подтверждённая служебная сессия ещё отсутствует. После кода требуются ротация сессии, одна активная moderator-сессия, удалённая code challenge и три штатные audit-записи. Роль owner/accountant и дополнительные финансовые факторы вне этой ветки.
6. GET review и фото сотрудником → POST точной штатной approval-формы, включая свежие CSRF/photo revision/status/version. GET публичных карточки и фото того же ID должны вернуть 200. SQL join подтверждает автора, черновик, фото, модератора, решение approve и хеш полученных публичных байтов. Для пяти связанных сущностей требуется ровно одна строка; quota — один использованный бесплатный резерв. `local_test=false`: учебная публикация не используется.

Это HTTP-проверка штатных обработчиков и guards. Новый браузерный/JS/CSS suite сюда не включён; прежняя приёмка этих компонентов сохраняется в исходной области.

## Закрытая почта и данные

Выбран неизменный QA741 `ClosedTestLoginMail.php`. В приватном носителе явно заданы `enabled`, `test_only`, complete test_policy, literal loopback, случайный токен и раздельные `.invalid` allowlists customer/staff. Callback не использует PHP `mail()`, sendmail или fallback. Сохраняются принятые QA741 отрицательные тесты; они повторно не запускаются ради этой новой HTTP-привязки.

Новый `sink.py` реально принимает SMTP AUTH/MAIL/RCPT/DATA/QUIT. Он проверяет MIME, purpose, адрес только в памяти и точные шаблоны исходных customer/staff сообщений. Извлечённый шестизначный код передаётся только соответствующему следующему HTTP-запросу. Требуется ровно два TCP/RCPT/DATA/delivery и по одному сообщению каждого purpose. Приёмник не имеет очереди, дискового spool, relay, forwarding или отправляющего клиента.

В evidence нет кодов, тел/тем писем, их хешей, сессий/cookies/CSRF, паролей, ключей, реальных конфигурационных значений, случайных имён схем/principals, HTTP bodies или raw logs. SHA256 сохраняется только для исходных файлов, адаптированного DDL без паролей, нового harness и синтетических изображений. Ошибки проецируются в фиксированные phase/reason/status и безопасный номер MySQL ошибки.

PHP `mail`/sendmail fallback, внешние HTTP helpers и shell execution отключены. `stream_socket_client` оставлен для точного frozen callback с literal loopback. `DISPOSABLE_VM_LOOPBACK` — явный режим изоляции отдельной VM/WSL и закрытых test endpoints; это не заявление о kernel-level запрете любого egress.

## Результат и уборка

Единственный обязательный итог — `QA743-BOARD-RESULT.json`, schema `viksale.qa743.board-http/v1`. В нём PASS/FAIL/BLOCKED, `outcome.steps`, фактические версии/HTTP-статусы/счётчики и `cleanup.completed`. stdout — только `{status,artifact,steps,cleanup}` до 2048 байт. Артефакты ограничены корневыми JSON и тремя синтетическими MEDIA PNG/WebP; входные исходники и конфигурация не копируются в результат.

Уборка останавливает собственные CGI/MySQL процессы, SMTP listener и workers, очищает RAM приёмника и cookie jars, удаляет private runtime и распакованные входы. Внешнее удаление WSL подтверждается отдельной квитанцией Windows-обвязки; внутренний harness этого заранее не объявляет.

Timeweb requests = 0, production reads/dumps = false, external mail = 0, real payments = false. Никакая установка, запись, отправка почты, изменение прав или переключение домена на Timeweb этой веткой не выполняется и не разрешается.

До фактического запуска статус пакета — PREPARED, runtime acceptance не заявлена. Если выполнение остановится, ближайший шаг определяется точными phase/reason первички; автоматического повторного submit нет.
