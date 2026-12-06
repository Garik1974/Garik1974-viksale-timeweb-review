# QA74-17: схема одного штатного сценария ADSRC-01

Пакет подготовлен для одного будущего запуска в отдельной одноразовой MySQL 8 среде. При подготовке SQL, приложение, серверы и сценарии не выполнялись. Запуском и очисткой управляет только основной worker. Данный пакет не изменяет продуктовые PHP/JS файлы и не устанавливает программное обеспечение.

Основание — кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`, его дерево `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`, исходники `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48` и принятый синтетический baseline QA74-12. Полный текст QA74-15 отдельным опубликованным артефактом здесь недоступен. Контракт восстановлен из закреплённых исходников и согласованных в чате параметров; места, где полного исходного DDL нет, обозначены `TEST_FIXTURE_ONLY`.

## Интерфейс и порядок

Файл `schema_runtime.py` предоставляет два вызова:

```python
prepare(runtime, database, report, *, legal_reference=private_reference_path)
verify(runtime, database)
```

Импорт не выполняет SQL. `prepare` вызывается ровно один раз после неизменного baseline `environment/linux_flow.py::bootstrap`, до авторизации и любого HTTP обращения приложения. Он проверяет границы владения, хеши входов, отсутствие новых таблиц/полей и прежних событий, применяет шесть файлов SQL в установленном порядке, вставляет правовую редакцию из проверенного входа только через оперативную память и проверяет результат. Повторный вызов `prepare` блокируется, включая повтор после частичного сбоя. Результат подготовки относится только к сборке схемы, не к приёмке ADSRC.

Перед сценарием и после него выполняется сравнение с явным expected metadata: 89 записей о колонках (`COLUMN_TYPE`, nullable, default, extra) и 33 записи об индексах (имя, уникальность, порядок, prefix length, тип, видимость). Полный список хранится в `SCHEMA-CONTRACT.json`. Нормализация допускает только регистр/пустые скобки функции `CURRENT_TIMESTAMP` и форматирование `EXTRA`; типы, ENUM и численные пределы не расширяются. При несовпадении receipt указывает конкретную таблицу, поле, expected и observed. Хеши actual metadata дополнительно контролируют неизменность в течение сценария.

`verify` выполняет только чтение. После сценария он допускает созданные штатным приложением строки событий, но требует неизменности схемы, правовых триггеров, ролей, флагов и справочных входов. Публикацию, её source-hook и повторные запросы этот модуль не вызывает.

## Состав схемы

| Объект | Объём | Основание и ограничение |
|---|---:|---|
| `ads` | 32 поля, PRIMARY и четыре вторичных индекса | Точный исторический CREATE из `AP008.../preflight/runtime/SCHEMA_METADATA.json`; удалён только исторический параметр следующего ID `AUTO_INCREMENT=30`. Сам сбор отчёта имел `NOT_COMPLETE`, `database_rows_read=0`, поэтому полного текущего production DDL он не доказывает. |
| `categories` | 6 полей | Имена, базовые типы, nullable и существование ключей подтверждены AP008 metadata. Длины, defaults и UNSIGNED — явное предложение только для теста. `id/parent_id INT UNSIGNED`, `name VARCHAR(255) NOT NULL`, `slug VARCHAR(255) NULL`, `sort DEFAULT 0`, `active DEFAULT 1`, PK и неуникальный индекс родителя. |
| `cities` | 4 поля | `id INT UNSIGNED` PK; `name VARCHAR(80) NOT NULL`; `lat/lng DECIMAL(9,6) NULL DEFAULT NULL`. Только выбранный `vsLocCity()`; полный исходный DDL неизвестен. |
| `geo_cities` | 5 полей | `id INT UNSIGNED` PK; `country_id INT UNSIGNED NOT NULL`; `name VARCHAR(80) NOT NULL`; `status TINYINT DEFAULT 0`; `suggest_off TINYINT DEFAULT 0`. Только выбранный `vsLocBindCity()`; полный исходный DDL неизвестен. |
| `geo_countries` | 2 поля | `id INT UNSIGNED` PK; `status VARCHAR(16) NOT NULL DEFAULT 'inactive'`. Только выбранное соединение справочников; полный исходный DDL неизвестен. |
| `vs_addad_drafts` | 7 полей | Точный CREATE пакета 29. |
| `vs_listing_ext` | 16 полей | Точный CREATE принятого board source из закреплённого отчётного репозитория. |
| `vs_dash_ad_src` | 4 поля | Точный CREATE пакета 59, включая PRIMARY по `ad_id` и индексы сети/пользователя. |
| `users.account_type` | 1 поле | `ENUM('private','business') NOT NULL DEFAULT 'private'`; в P47 эта команда находится в комментарии. Здесь она явно применяется только как дополнение к свежей синтетической схеме. Это не утверждение о выполненной исходной миграции. |
| `vs_legal_versions` | 5 полей, 2 триггера | Точный блок 1 P49: `effective_at`, `summary`, `accept_mode`, `audience`, `notify_started`; запреты правки опубликованного текста и удаления редакций сохранены. Перед блоком требуется отсутствие этих колонок и триггеров. |

Новых FK/CHECK нет. Уникальность имени города в DDL не добавляется: неоднозначность по-прежнему проверяет штатный `SELECT ... LIMIT 2`. Для положительных строк географии `status=1`, `suggest_off=0`, страна `active` заданы явно, независимо от defaults. `cities.id=geo_cities.id=741502`, `geo_cities.country_id=geo_countries.id=741501`. После сценария проверка требует, чтобы эти строки остались единственными; неожиданное создание города остановит итог.

## Синтетические входы и неизменная политика

Участник 32002 остаётся обычным пользователем `role=user`, `account_type=private`, активным, с уже проверенными контактами baseline. Сотрудник 32003 остаётся штатным `moderator`; password/собственный OTP, существующий ограниченный пропуск, настройка устройства и прочие guards сохраняются. Этот supplement не пишет роли, пропуска, пароль, сессии, флаги безопасности или политику авторизации.

Корень категории 741301 имеет slug `qa7415-goods`, лист 741302 — `qa7415-item`. Это активная ветка без работы, транспорта, услуг и дополнительных полей, для которой native schema выбирает `goods`. Город — вымышленный `QA7415 Тестоград`; координаты NULL. Выбранные данные публикации находятся в `FIXTURE-INPUTS.json`: цена 100, новое состояние, только чат, явное согласие, `photos=[]`, `f={}`, вымышленный текстовый адрес, видимость `area`, без сохранения адреса, координат, video и готового `address_id`. Два запроса — native draft, затем native publish только с возвращённым `draft_id`; их выполняет другой модуль.

`tariff.listing_days.default` записывается как JSON NUMBER `30`, а не JSON строка. Записи `ads`, `vs_addad_drafts`, `vs_listing_ext`, `vs_dash_ad_src` и событие `vs_consents.type=publication` до сценария отсутствуют. Их не заменяют синтетическими INSERT.

`feature.dash.sus_min` остаётся отсутствующим. Неизменный `feature(): bool` возвращает false, а Today приводит его к 0. Исходный default 5 в определении функции и отдельный `vsdProblems(6)` сохранены. Модуль схемы фиксирует отсутствие строки и ожидаемую семантику исходника, но не заявляет, что сам выполнил native PHP и измерил effective threshold.

`vs_dash_cache` должен отсутствовать, как в принятом baseline: native reader перехватывает ошибку cache SELECT/UPSERT и считает без кэша. Параметр TTL 15 секунд остаётся свойством исходного вызова, не заявленным действующим механизмом этой среды. Кэш, ACT таблицы, фото-таблица и GROWTH таблицы не добавляются; ожидание, flush и повтор для маскировки результата отсутствуют.

## Правовой вход и приватность

Владелец сохранил прежнюю каноническую редакцию `publication-consent/2026-10-10`. Её точный исходный текст — отдельный вход `reference/publication-consent.2026-10-10.txt`, тип `ORIGINAL_STATIC_LEGAL_REFERENCE`, 7288 байт, SHA256 `9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25`. Он может содержать реальные исходные реквизиты оператора; это неизменная правовая константа продукта, не вымышленные реквизиты клиента и не выгрузка production строк. Нельзя заявлять, что все исходные константы вымышлены.

Вход хранится с режимом 0400 (предпочтительно) или 0600 в принадлежащем запуску каталоге, вне `runtime.app_root` и webroot. `prepare` получает путь явным аргументом, проверяет realpath, отсутствие symlink, владельца, длину и SHA до мутаций, затем формирует SQL только в RAM. Текст, его hex/base64 и контактные поля не дублируются в SQL файлах, отчётах, логах или снимках. В receipts остаются тип, версия, длина, SHA и хеш сформированной команды. Подменённый текст с прежним SHA и новая неутверждённая редакция не используются. Смотрите `INPUT-PRIVACY-CONTRACT.json`.

Весь `schema/source-readback/` — только аналитический кэш и исключается из публикации пакета/отчётов. Для выбранного отдельного original reference root копирует только проверенные канонические байты в предусмотренный вход. Это не девятый исполняемый исходник приложения.

## Владение, остановка и очистка

`QA7417_OWNED_ROOT` имеет вид `/tmp/qa743-shop-qa7417-owned-<nonce>/runtime`; он и внешний каталог принадлежат текущему root-процессу и имеют 0700. `runtime.private_dir` и `runtime.app_root` должны быть реальными подкаталогами этого root, без symlink и с 0700. Имя отдельной базы допускается только в форме принятого `qa746_<14 hex>` либо `qa7417_<14 hex>`; приложение использует literal IPv4 loopback. `VS_CACHE_DIR` и `vs_city` создаёт worker внутри своей закрытой среды до запроса публикации, чтобы native postcommit flush не выходил за границы запуска.

Несовпадение источника, схемы, положительных входов, флагов, роли, приватного reference, неожиданные таблицы/события или SQL ошибка дают BLOCKED без ремонта и повторного запуска. Частично созданная схема не считается приёмкой и сохраняется только до штатной очистки одноразовой среды. Worker в `finally` закрывает свои браузеры, PHP, private mail sink, HTTP и MySQL, затем удаляет только принадлежащее ему временное дерево; отдельный receipt подтверждает процессы, порты и удаление. Этот модуль не выполняет внешнюю очистку и не обращается к Timeweb.

ACT не повторяется. GROWTH остаётся открытой цепочкой без схемы, события, cron или второго сценария. Старые первичные результаты не изменяются.

## Закреплённые первоисточники

Полные пути, ревизии, Git blob и SHA256 находятся в `SCHEMA-CONTRACT.json`. Основные источники:

- [Исторический CREATE ads](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/docs/project/checks/AP008_SYNTHETIC_CREATION_20261201/preflight/runtime/SCHEMA_METADATA.json) — SHA256 `64d559693e83a83f2bca254d5b84c709a703996e0ab871895d68adc78484b97e`.
- [Metadata категорий](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/docs/project/checks/AP008_SYNTHETIC_CREATION_20261201/schema_targeted/runtime/AP008_SCHEMA_TARGETED.json) — `5d03fa4d3ab30c38a24077c8bc98af75399e2c5f69662b0a785cb1729d2ec945`.
- [Native публикация](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublish.php) — `46782cca97f9b14df8200fa011dd5e41211ab4dbb8e8a9aa53ce238f91168d9c`.
- [Native runtime выбора города](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingRuntime.php) — `f342b9e86bddbfbb1f70d940df084f478deeee69642872e17a5e611a6ab8b326`.
- [Native location binding/store](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-location.php) — `10c9cf9ddbf8da82c52663c7b701357d2fadbfa3db160adc392cd6e2f0c0b58f`.
- [Принятый CREATE listing_ext](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/faa78a3097c5f0344766952befcdf0f6eee362c1/reviews/qa73-main33-continuation-20261205/sources/ddl/release/board_listing_ext.sql) — `5c06567e4f5e01518827d38face2d4207b75c4334ccd8ad46e8b441e2f5cdd8b`.
- P29 `addad_install.sql` — `8ed037d55566afff2c8181cd30f4f472941d0061b6c4b7d007e78839addccc6e`; P59 `dash59_install.sql` — `01cdc1216f22f24b9591c456e7d88407891ca972f10666a3298c9c28d28405b4`.
- P47 `registration_install.sql` — `ae0df7981ec3d51ad3df7fe1fd9e38f5daf55adecfacbf25a2b90fd06871537a`; P49 `legal_editions_install.sql` — `d5ead654096ac860bd901ce56d7bc0e5243f35b358aea067f3884dae2498ec08`.

`STATIC-VERIFICATION.json` фиксирует только хеши, AST и сопоставление текстов DDL без импорта модуля и исполнения SQL. Фактический результат единственного запуска будет отдельной первичкой root-worker.
