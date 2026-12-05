# QA68 — пригодность существующего client-подключения по метаданным

**Состояние: исходник подготовлен для review; автор не запускал PHP, probe, SQL, HTTP или обращения к хосту.**

`native_security_metadata.py` — самостоятельный скрипт для одного ограниченного наблюдения через уже разрешённую консоль тестового Timeweb. `security_metadata_functions.php` — удобная для review копия новых функций; они дословно встроены в Python. Второй файл на хост переносить не нужно. Никаких пакетов или новых зависимостей не устанавливается.

## Что будет проверено

Используется существующий штатный `vsFullBoardDatabase('client')`. Скрипт не настраивает роль `security_writer` и не подменяет native factory. Отдельный SQL username для этой логической роли native-кодом не требуется. Никакой аккаунт не создаётся и никакие права не меняются.

Проверяется ограниченный профиль `customer_security.enabled=true`, `device_actions=false`, `login_review=false`: структура двух таблиц безопасности и видимые прямые права на операции неизменённого ClientSecurityWriter.

| Участок | Точный объём |
| --- | --- |
| Native connection | Один штатный `SET SESSION time_zone`, один штатный identity SELECT; этот session-only SET отдельно согласован root. |
| TABLES | Только `vs_user_sessions` и `vs_login_log` текущей БД; тип таблицы и InnoDB. Никаких TABLE_ROWS, размеров данных или AUTO_INCREMENT-счётчика. |
| COLUMNS | Только те же две таблицы: типы, nullable, default/extra/generated metadata. Проверка обязательных колонок и возможности опустить остальные видимые колонки при native INSERT. |
| STATISTICS | Только те же таблицы: структура индексов, без CARDINALITY. Primary id и полный unique sid_hash; непроверенные дополнительные unique-индексы дают неопределённость. |
| SHOW GRANTS | Только текущий аккаунт, без FOR/USING, mysql.* и запросов других аккаунтов. Raw GRANT-текст остаётся в памяти. |

Итого после connection factory — **четыре фиксированных metadata-команды**, без повторов, транзакций и иных SET. TABLES ограничен двумя строками, COLUMNS/STATISTICS/SHOW GRANTS — 128 строками каждый; превышение 128 KiB значений одного результата даёт UNKNOWN. Timeout каждого PHP-процесса — 20 секунд. Бизнес-таблицы не запрашиваются напрямую, их записи не читаются.

Для `vs_user_sessions` консервативно подтверждаются прямые SELECT/INSERT/UPDATE; для `vs_login_log` — SELECT/INSERT. Прямые global, точно совпадающие schema/table GRANT понимаются; column grants без отдельного подходящего полного GRANT не додумываются. Роли, partial REVOKE и неподдержанные формы оставляют UNKNOWN. Неоднозначности не устраняются расширением запросов или изменением настроек.

## Защищённая цепочка исходников

Заимствованы неизменённые QA64 tokenizer, FixedReads, NativeReads и PHP safeFiles. Перед native require токенизируется и сверяется ровно существующая closure:

- `config/full-board.php`: 3913 байт, точный свежий whole-file SHA‑256 `5b4a0eb547507b022786eb814e104f41f5ce2d6c7454f021d8cfdfb4ffde3ecc`, известный корень и прежняя маскированная структура.
- `config/full-board.runtime.php`: 572 байта, чистый bounded JSON/base64 carrier.
- `config/full-board.example.php`: прежняя маскированная структура и только literal return array.
- `config/travel.runtime.php`: прежняя маскированная структура и чистый bounded JSON/base64 carrier.
- Точные три code pins: FullBoardEnvironment.php, PrivateWebFiles.php и board-database.php; полный список в SOURCE-PROVENANCE.json.

Это фиксированные известные зависимости native factory; произвольные require не открываются. Для каталогов — O_PATH/O_DIRECTORY/O_NOFOLLOW, для чтения — O_RDONLY/O_NOFOLLOW/O_NOATIME/O_NONBLOCK, с owner/single-link/size/stability проверками. Корень, test origin, localhost/127.0.0.1:3306 и native identity проверяются до metadata-запросов. Свежий whole-loader pin сохраняет прежние literal назначения схемы и username; ввод panel names или реквизитов не нужен.

Конфигурации используются приватно в памяти и передаются PHP через stdin, не через argv. Runtime-конфигурации и отдельные секретные значения не хешируются. Code pins и whole-loader pin имеют прежний разрешённый scope. `config/db.php` полностью исключён: ни read, ни stat/hash, ни include/execute.

## Как понимать результат

`COMPLETE_METADATA_OBSERVATION` означает завершение наблюдения, а не пригодность входа. `native_security_metadata_requirements_match` — true/false/null. True означает **совпадение видимых table/column/index/direct-privilege предпосылок выбранного профиля**. False означает несовпадение или недостаточную видимость требуемого metadata-контракта. Null — UNKNOWN. Filtered metadata не является доказательством отсутствия таблицы или колонки.

Даже true не доказывает успешные INSERT/UPDATE: triggers, CHECK/FK, ограничения фактических данных и поведение записи здесь не проверяются. Это не разрешение alias, установки конфига, native login, создания записей или изменения прав. Отдельность production/test БД остаётся вне этого наблюдения. При наличии только column-grants скрипт не пытается доказать полноту невидимых дополнительных колонок.

В выводе — только фиксированные ключи/статусы, boolean/null, разрешённые цифровые driver codes и фиксированные счётчики штатных factory-команд. Нет DB names, usernames, GRANT-строк, реквизитов, raw config, default literals, index/column inventories или записей. Сбой дочернего процесса без отчёта сохраняет UNKNOWN о факте вызова native factory, а не выдумывает отсутствие SQL.

## Первичные источники для границ интерпретации

- [MySQL 8.4 SHOW GRANTS](https://dev.mysql.com/doc/refman/8.4/en/show-grants.html): текущий аккаунт можно проверять без чужого mysql.* доступа; без USING назначения ролей не раскрывают полный набор их privileges.
- [MySQL 8.4 Partial Revokes](https://dev.mysql.com/doc/refman/8.4/en/partial-revokes.html): частичные ограничения global privileges отображаются REVOKE-строками и требуют отдельного учёта. Здесь они намеренно дают UNKNOWN.
- [MySQL 8.4 STATISTICS](https://dev.mysql.com/doc/refman/8.4/en/information-schema-statistics-table.html): выбранные поля описывают индексы. CARDINALITY и обновление статистик для этой задачи не требуются.

Никакие инструкции CREATE/GRANT/REVOKE/ALTER из документации скриптом не исполняются. Наблюдение выполняет только root после source review; автор не выполнял его на хосте или локально.
