# QA74-5 — точные вопросы о фоновых потребителях

**DRAFT_NOT_SENT.** Это подготовленный запрос, не отправленное обращение и не разрешение на изменения.

Цели: `viksale-review-cc131013.tw1.ru` и `viksale-shop-review-cc131013.tw1.ru`. Нужны существующие метаданные с временем наблюдения. Корни, исполнители, схемы и transport можно обозначать стабильными обезличенными aliases; реквизиты подключения, env values, аргументы с секретами, письма и данные таблиц не нужны.

## 1. Полнота реестра

**Вопрос Timeweb:** охватывает ли видимая панель Crontab все пользовательские задания данного аккаунта? Перечислите исключённые области. Предоставьте существующий реестр потребителей, способных обращаться к двум указанным тестовым корням: account cron, service/system timers и processes, at/manual runners, process managers и известные внешние web/CLI triggers. По области, недоступной провайдеру, ответьте «не охватывается», а не «0».

**Критерий ответа:** датированный scope statement, полный перечень safe consumer IDs либо авторитетный ноль внутри явно названной области; отдельно владелец подтверждает внешние сервисы/интеграции и другие репозитории. Видимые 0 строк и единичный ps snapshot недостаточны.

**Точка остановки:** полный scope и перечень неизвестны. **Минимальный шаг:** прочитать уже существующий provider registry/панель/служебную квитанцию; не создавать задание, endpoint или доступ.

## 2. Окружение каждого существующего consumer

Для каждого ID укажите: enabled/disabled/active/dormant; trigger и последнюю существующую дату запуска; source path/hash или проверяемый alias; interpreter full version/SAPI; root alias; runtime identity/pool alias; effective test schema/principal aliases и границы прав; mail transport/receiver alias и внешний deny/fallback state. Если consumer не существует в полном подтверждённом реестре, runtime-поля — N/A с основанием, без тестового запуска.

**Критерий:** tuple привязан к именно этому consumer, а не к shell или другому vhost; все unknown поля явно названы. Статическое имя роли и выбранная PHP-версия не заменяют actual binding.

## 3. Изоляция сайта и CLI/cron

В штатных настройках обоих тестовых сайтов `Изолировать сайт` включено. Распространяется ли текущая политика на конкретные CLI/cron/manual workers, или только web context? Предоставьте существующую связь policy → consumer/root/identity и область ограничений без секретных путей. Отдельно укажите, какие DB и mail ограничения эта настройка не устанавливает.

**Критерий:** отдельный ответ для web, CLI/cron и внешних runners, с применённой policy metadata; одного checked toggle недостаточно. Политику не переключать и обходные обращения к другим корням/БД не выполнять.

## 4. Обязательные source-кандидаты для сверки

- Доска: `private/listing-expiry/expire-ads.php`, `private/board-reviews/review-correction-expiry.php`, `private/favorites/favorite-maintenance.php`. Три static gates выключены и роли не зарегистрированы в наблюдении QA74-1. Подтвердить scope действующих triggers/loader, не запускать `--apply`.
- Текущий отдельный native Shop: package manifest перечисляет `public_html/shop/cron/bots.php`, `public_html/shop/cron/stats_daily.php` и 66 `lib/bots/*.php`. Список и pins есть в CONSUMER-REGISTRY.json. Для каждого подтвердить installed/reachable/enablement или отсутствие; имя файла не доказывает функцию или запуск. При будущем размещении P55/P59 отдельно указать, какие старые consumers перестают обслуживаться, какие сохраняются и чем покрыт их откат.
- Предлагаемый P55/P59: gift cron, callbacks checkout после commit/shutdown, `vslsRecheckDue`, `vslsFrozenDue`, native auth/login-alert consumers; ссылки на отсутствующие `cron/biz-import-worker.php` и `cron/dash59-shop-watch.php`. Задать явную include/exclude политику до сборки. Платёжные/refund и notification branches не запускать. Для root mappings учитывать различие `VS_DOCROOT` и `DOCUMENT_ROOT` как имён входов, без раскрытия их значений.

## 5. Внешние producers и queue

**Вопрос владельцу существующего окружения:** какие включённые workflows, интеграции и ручные actors могут адресовать эти тестовые корни? Текущие 12 workflows включены, пять nonterminal filters вернули 0 в момент чтения; это не подтверждает отсутствие будущих запусков или других интеграций.

Если существует Cloud Agent queue, нужны уже существующие адрес/ownership/capability metadata и связь с test aliases. Только после этого допустима штатная read-only проекция `GET /tasks`. Не запускать queue_server/client/QueueManager: constructor создаёт SQLite/WAL/schema и может восстановить queued work. Raw commands, logs, SQLite и environment не нужны.

**Критерий:** охват external scopes описан, running instance установлен метаданными, counts согласованы и timestamp указан; unknown instance остаётся BLOCKED.

## Условие закрытия

HOLD по фону снимается только после полного scoped registry и actual tuples всех retained active consumers либо доказанного отсутствия их в полной области. После этого включение новых задач всё равно является отдельным изменением с решением владельца и откатом. Данный документ ничего не включает и не отправляет.
