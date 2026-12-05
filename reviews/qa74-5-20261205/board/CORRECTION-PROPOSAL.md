# Доска · проект исправления binding/grants

**DRAFT_NOT_EXECUTED. BLOCKED для применения.** Подготовлен 05.12.2026, 22:38:06 МСК / 19:38:06 UTC. Никаких имён SQL-учёток, схем, реквизитов или исполняемых GRANT/REVOKE команд здесь нет. Это конкретный проект для отдельного решения после получения недостающих before-фактов.

## Известное before

Первичка [QA74 Board metadata](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json), 05.12.2026 19:16:25 МСК: `public/client/security_writer` используют общий tuple, `staff/placement` не назначены после пересборки `database.accounts`. Сеанс CLI увидел глобальное USAGE и schema ALL PRIVILEGES на форме `LITERAL, ONE_CHAR, LITERAL`, `partial_revokes=false`, без GRANT OPTION и без применимых/активных ролей. Effective web identity и полный definer scope не доказаны.

Это before-снимок прошлого времени; он не разрешает ни исправление живой конфигурации, ни отзыв прав учётки с неизвестными внешними потребителями. Сначала связать подтверждённые principals с согласованной тестовой средой и реестром потребителей.

## Предлагаемое after

| Объект | Намерение | Что ещё необходимо для точного after | Условие возврата |
|---|---|---|---|
| `config/full-board.php` | Явный проверяемый selector для `public`, `client`, `security_writer`, `staff`, `placement`; не терять роли при reset; fail closed при отсутствующей обязательной роли | Новый секретонезависимый loader, источник и SHA-256; совместимые schema/role IDs; сверка с feature gates и source pins | Точная закрытая before-копия loader, известный pin, режим/владелец; возврат лишь при подтверждённом before-окружении |
| Приватный carrier `config/full-board.runtime.php` / согласованное хранилище | Данные каждой согласованной роли передаются новому selector; значения остаются на закрытой стороне | Авторитетный binding к точной тестовой схеме, порт/версия/grant host; opaque secret refs без раскрытия | Закрытая копия или version receipt; не публиковать content/hash чувствительного carrier |
| Тестовые SQL-principals | Предпочтительно отдельные identities для public, client, security_writer, staff, placement; минимальные права по source contract | Действующие identities и перечень потребителей; если новых identities нет — их создание является отдельным решением, сейчас не выполняется | Закрытый own-grants/roles/default-role receipt; scoped компенсирующее восстановление согласованного before |
| Прямые SQL-grants | Точный literal test schema/object scope; public только source read objects; у остальных только доказанные нужные операции; отсутствие GRANT OPTION и необоснованных global прав | Полный role→object→operation перечень для выбранного кандидата; readback после каждого согласованного изменения | Возврат только затронутых грантов, не `REVOKE ALL` и не удаление accounts |
| DEFINER views/routines/triggers | Закрытый достижимый граф только согласованных тестовых объектов и учёток; сохранить предусмотренную source SQL SECURITY семантику | Полные доступные определения зависимостей без рабочих строк; права всех участвующих definers | Отдельный receipt определений/definers/прав, зависимости и порядок возврата |
| `config/source-pins.json` | Изменить только точные tracked entries, если loader/связанные файлы входят в действующий pin-контракт | Проверка текущего ключа и before/after SHA-256; не отключать pin guard | Восстановить точный before файл/ключ вместе с зависимыми байтами |

Простая запись `runtime.database.accounts.staff`/`placement` при старом loader не считается исправлением: [опубликованная token-shape](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4cb96d75e0dc90d7562f4c029a70a1990abd3584/reviews/qa74-timeweb-readiness-20261205/web-bindings/QA74-LIVE-CONFIG-SHAPES.json) показывает пересборку секции и фиксированные присваивания.

### Как убрать расширение маской

При наблюдаемом `partial_revokes=false` буквальные wildcard-символы в schema-level identifier требуют корректного escaping; backticks недостаточно. Предпочтительный проект — object-level grants на конечный список литерально указанных объектов. Если необходим schema-level scope, генератор должен брать **проверенное точное имя** и экранировать wildcard-символы для GRANT, отдельно от обычного quoting. После применения потребуется readback фактического grant subject и доказательство, что его множество допустимых схем равно согласованной тестовой границе. [MySQL Request Access](https://dev.mysql.com/doc/refman/8.0/en/request-access.html).

Старый широкий grant не должен сохраняться в итоговом состоянии. Однако удалять его сейчас нельзя: неизвестны effective web binding и другие потребители. Нельзя полагаться на добавление ещё одного пересекающегося wildcard-grant — MySQL имеет специальное правило первого совпадения для DML. Переключение глобального `partial_revokes` не предлагается как локальное исправление shared hosting. Переименование схемы также не устраняет уже выданную широкую маску. Семантика `partial_revokes`: [документация MySQL](https://dev.mysql.com/doc/refman/8.0/en/partial-revokes.html).

### Что является доказанным минимумом, а что ещё нужно вывести

В [закреплённом Board source map](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/board/input/SOURCE-MAP.json) определён точный архив и import order. Его `public-grants.local.sql` даёт публичной роли SELECT на `vs_public_categories`, `vs_public_ads`, `vs_public_ad_images`; последующие DDL добавляют public geo/photo views. В FACTS приведена безопасная проекция полного наблюдаемого набора таких GRANT строк с ролью получателя. Прямой `SELECT (expires_at)` на `ads` относится к locked public view definer, поэтому не должен автоматически попадать web-public.

Этот набор является входом для матрицы, **не доказательством полного минимального набора** всех enabled функций. Для `client`, `security_writer`, `staff`, `placement` требуется сопоставление всех используемых запросов/процедур и транзитивных зависимостей конкретного кандидата. QA74-3 подтвердил функциональную цепочку с fixture DML на свежей синтетической схеме и отдельно object-grants public. Он не подтвердил target least privilege; копировать fixture DML как «минимальные права» нельзя. Класс `BoardHostingDatabase` с ролями `registration/approval` также нельзя подменять за фактический `FullBoardEnvironment` путь клиента/сотрудника.

Если провайдер не поддерживает разделение прав по объектам, минимальное допустимое исключение должно быть отдельно описано владельцу: точная одна тестовая схема, все потребители и разрешённые операции. Такое исключение не получает отметку least privilege; без явно принятой тестовой границы HOLD сохраняется.

## Порядок подготовки к отдельному решению

1. Получить существующее read-only доказательство `target vhost → pool → effective loader → role → test schema/principal` и own-grants/role/definer scope. Не исполнять native factory или login handlers ради metadata. Никаких проб доступа к рабочим БД.
2. Согласовать тестовые principals и все затронутые потребители; зафиксировать закрытый before receipt loader/carrier/pins/rights/definers. Для секретных carrier наружу только наличие и успешная сверка закрытой копии, без их содержимого или хеша.
3. Составить окончательную role/object матрицу и exact after pins; подготовить узкий diff loader. Предыдущий sandbox PASS сохранить; проверять изменённый grant/loader кандидат только в новой разрешённой синтетической песочнице, по существу изменения.
4. До разрешения владельца оставаться на HOLD. Исполняемых команд для Timeweb этот проект не выдаёт.
5. После отдельного разрешения план должен исключать промежуточный доступ приложения с несогласованными bindings/rights, предусматривать последовательные проверяемые изменения и scoped компенсацию при отказе. Одной SQL-транзакцией такой набор account/grant изменений не считать откатываемым. [MySQL implicit commit](https://dev.mysql.com/doc/refman/8.0/en/implicit-commit.html).

## Измеримые критерии приёмки и отката

Для будущей приёмки: все пять обязательных role slots разрешаются в согласованные тестовые identities; public не получает write-grants; scope прямых/активируемых/definer прав входит в утверждённые тестовые объекты; расширяющей schema-mask нет; grant option отсутствует; source pins exact; enabled background-потребители перечислены. Данные рабочих таблиц для проверки не нужны.

Для возврата: loader и pin-файл совпадают с точными before bytes; закрытые carrier версии восстановлены и сверены без публикации значений; затронутые гранты/default roles/definer определения совпадают с утверждённым receipt; нет добавленных accounts/объектов вне плана; приложения не возобновляют side effects до проверки. Если прежний scope признан недопустимым или receipt неполон, автоматическое восстановление широкого grant не разрешается — требуется остановка и отдельное решение владельца.

Старый [QA72 rollback](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/EXACT-INPUTS-AND-ROLLBACK-SCOPE.json) покрывает только `public_html/lib/ClientPage.php`, `public_html/client-entry.php`, `config/source-pins.json`, `public_html/.htaccess`. Полного target backup/rollback loader, carriers, grants и DEFINER этой веткой не доказано. Поэтому проект остаётся **BLOCKED / DRAFT_NOT_EXECUTED**.
