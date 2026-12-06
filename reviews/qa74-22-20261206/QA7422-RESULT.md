# QA74-22 / ADSRC-01 — BLOCKED до прикладного сценария

**Единственная разрешённая попытка 47638566450, attempt1, завершилась BLOCKED: `INSTALLED_COMPONENT_UNTRUSTED`.** Проверка остановилась в неизменном `entry.py::component_paths()` до команд измерения версий, выделения внутренней среды и запуска coordinator. SQL, API и DOM П59 не достигнуты. Бюджет одной попытки израсходован; повторов не было.

## Среда, время и закрепление

| Параметр | Факт |
|---|---|
| Репозиторий | `Garik1974/Garik1974-viksale-timeweb-review`, Private |
| Ветка | `qa74-22-adsrc-20261206-001` |
| Run / job | [47638566450](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47638566450) / `146047406008` |
| Время, 06.12.2026 МСК | Run создан 13:27:48; job 13:27:51–13:28:05; конечное обновление run 13:28:06 |
| Фактический образ | `ubuntu24 / 20261129.29.1 / Linux / X64`; совпал с ожидаемыми четырьмя полями |
| Кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| Принятый пакет | `7e81ebe21901c57f88ad105d83c39564930d59bd` |
| Независимая приёмка пакета | `306853ce38cafbdbe42bf1355637f7e191c701b5` |
| Эталон COPY-VikSale | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Исходный QA74-21 / main | `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b`, сохранён |
| Просканированный caller | `61346436d844a32c8375da3a960635206acd89de` |
| Активация / workflow head | `7c3a112f07ef2053a140a1910f075498dda404a8` |
| Первичный результат и bootstrap cleanup | `6eabfed015fbd2bfc9bb6cae13fc425edff36e33` |
| Манифест пакета SHA-256 | `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202` |
| CALLER-FILES SHA-256 | `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e` |

Идентификатор образа подтверждён первичным caller и журналом runner. Команды измерения текущих PHP/CGI/Chrome-версий не достигнуты; прежние CGI PASS47625804628 и browser PASS47621420411 сохранены без повторения.

## Измеренный итог

| Стадия | Итог |
|---|---|
| Однократность | Один run, attempt1, один вызов entry; claim `consumed_even_if_blocked=true` |
| Предпусковая проверка | BLOCKED, exit2, `INSTALLED_COMPONENT_UNTRUSTED` |
| Внутренний runtime | `runtime_launches=0`, `new_diagnostic_runs=0` |
| Multipart / draft / publish | 0 / 0 / 0; штатные запросы не выполнялись |
| SQL | NOT_RUN; одноразовая БД не создавалась, исходы таблиц не измерены |
| API П59 | NOT_RUN; `today` не вызывался |
| DOM П59 | NOT_RUN; браузер и снимки не создавались |
| Созданная внешняя обвязка | Entry и caller вернули2, original request восстановлен, собственный checkout удалён |
| Native cleanup | NOT_APPLICABLE: DB/CGI/browser/profiles/netns не создавались; полный functional cleanup PASS не заявляется |

GitHub показывает `conclusion=failure` из-за exit2. Предметный итог — BLOCKED, а не измеренный FAIL публикации или метрик.

## Первичные доказательства

Префикс результата: `reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/`.

- [ATTEMPT-CLAIM.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/ATTEMPT-CLAIM.json): 273 байт, SHA-256 `8853196f8888e079b07c161aa60a3306ce2f5460c944d805a4700f94e7a34efc`.
- [QA7422-BOOTSTRAP.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-BOOTSTRAP.json): 375 байт, SHA-256 `f9c5beeb662eb08dd88d022602bf27b522c4334de7de585e44bad958d103b915`.
- [QA7422-CALLER.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-CALLER.json): 1609 байт, SHA-256 `feaad853a8d28c1f2776d83455f3c1fd92d536c96dea408e64640754e7c42aa2`.

[Квитанция антивирусного допуска](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2dec93ec7921f4010dc5533b99f7037e90ae6868/reviews/qa74-22-20261206/antivirus/AV-RECEIPT.json) была CLEAN до активации; использованный caller сохранил её SHA `6bc14be103b28977ea3ad241ae205e5d8ae2831e9430bf3326273dc51811df19`. BASE355 и NEW10 приняты по предоставленным владельцем квитанциям установленного Kaspersky. Сырые локальные журналы остаются у контролирующего Codex; собственное чтение/сканирование этих журналов не заявляется.

Безопасный четырёхстрочный фрагмент Actions сохранён в `integration/SAFE-ACTIONS-LOG.txt`; SHA-256 `50fb7cac525f70afb2bd0232de1e4dd655112620439b58446738c524002bc539`. Он содержит только образ, ограниченный bootstrap JSON и exit2. Хеш полной декодированной UTF-8 версии журнала указан в `integration/LOG-RECEIPT.json`, полный dump окружения и исходного shell-блока не публикуется заново.

Отсутствие `QA7421-ENTRY.json`, `QA7421-EXECUTION.json` и native JSON объясняется фазой: ошибка возникает до выделения `out` и до coordinator Popen. При `out=None` entry выводит ограниченный JSON в stdout; caller сохранил его как `bounded_entry_diagnostic`. Это не потеря уже измеренных SQL/API/DOM.

## Точная причина и неизвестный вход

Неизменный guard разрешает исходный alias через `resolve(strict=True)`, затем проверяет canonical target и каждого его предка: отсутствие симлинка в проверяемом canonical path, `UID==0`, `mode & 0o022 == 0`. Установленный alias сам по себе может быть симлинком; это не является доказанным дефектом.

**Первичные данные не назвали компонент, проблемного предка, UID/mode или конкретное нарушенное условие.** Причину нельзя приписать Chrome, driver, PHP, Python или другому пути. Никаких изменений прав, бинарников, guard, пакета или фильтров после отказа не делалось.

Минимальный следующий вход — отдельная read-only квитанция метаданных14 компонентов на идентификаторе образа `ubuntu24/20261129.29.1`: input path, resolved path, UID/GID, mode, symlink/readlink, device/inode, тип и исполнимость для alias, target и каждого canonical ancestor; точный failed predicate. Для `ip` нужен фактический результат поиска по закреплённому ENV PATH. Компоненты: `php_cli`, `php_cgi`, `mysql`, `mysqld`, `openssl`, `chrome`, `chromedriver`, `python`, `sudo`, `unshare`, `Xvfb`, `xvfb-run`, `xauth`, `ip`. Это следующий диагностический вход; его получение в QA74-22 не выполнялось и новой попыткой ADSRC не заменяется.

## Двенадцать независимых направлений

Реально работали **12 субагентов, максимум3 одновременно**, четыре группы по3 с запуском по освобождению слота. Автор caller — только `qa22_caller`; исполнитель единственного run — root. Все отчётные области разделены. Три прежних проверяющих отдельно сверили завершённый BLOCKED по первичным данным, без нового исполнения.

PASS статической сверки не означает сквозной PASS. OPEN в фактических стадиях означает, что выполнение остановилось до них.

| № | Субагент / направление | Сверка МСК | Фактический статус и вывод | Закреплённый отчёт |
|---:|---|---|---|---|
| 1 | `qa22_pins` — Цепочка версий и отсутствие дубля | 12:37:09 | PASS: Кандидат/пакет/манифест/приёмка совпали; одна фактическая попытка, claim сохранён. | [b772c67a2b1b31beb53e4ac4777bc386bbd2fe04](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b772c67a2b1b31beb53e4ac4777bc386bbd2fe04/reviews/qa74-22-20261206/pins-review/PINS-REVIEW.md) |
| 2 | `qa22_inventory` — Исполняемые входы и антивирусная опись | 13:05:53 | PASS: BASE355 и NEW10 закрыты квитанциями установленного Kaspersky; точные исходные байты совпали. | [72feadeafb6ac8bcf9dde7939ef89f14126c3ffc](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/72feadeafb6ac8bcf9dde7939ef89f14126c3ffc/reviews/qa74-22-20261206/inventory-review/INVENTORY-REVIEW.md) |
| 3 | `qa22_runtime` — Образ, CGI/GD и браузер | 12:43:21 | BLOCKED: Идентификатор образа совпал, installed-component trust guard остановил entry до команд версий. | [e2ee31a3ffdd8e23bfd2a2eb96c6a1c85bbf041a](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e2ee31a3ffdd8e23bfd2a2eb96c6a1c85bbf041a/reviews/qa74-22-20261206/runtime-review/RUNTIME-REVIEW.md) |
| 4 | `qa22_caller` — Закрытый caller и однократность | 13:02:36 | PASS: Просканированный caller использован один раз; одна активация/claim, повторов нет. | [61346436d844a32c8375da3a960635206acd89de](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/61346436d844a32c8375da3a960635206acd89de/reviews/qa74-22-20261206/caller-review/CALLER-REVIEW.md) |
| 5 | `qa22_isolation` — Изоляция сети, БД и файлов | 12:57:07 | OPEN: Статическая изоляция принята; внутренний namespace/HTTP/DB runtime не создавался. | [eddb998e6749d1eb277800b9ac2dac6ce7e8fb5b](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/eddb998e6749d1eb277800b9ac2dac6ce7e8fb5b/reviews/qa74-22-20261206/isolation-review/ISOLATION-REVIEW.md) |
| 6 | `qa22_auth` — Роли, вход, CSRF и сессии | 13:05:27 | OPEN: Статические роли/CSRF/сессии приняты; штатный вход в этом run не достигнут. | [fbaed70e3d56e993e3a01f703b3dde987e246593](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/fbaed70e3d56e993e3a01f703b3dde987e246593/reviews/qa74-22-20261206/auth-review/AUTH-REVIEW.md) |
| 7 | `qa22_photo` — Multipart, PNG/WebP и photo.id | 13:06:07 | OPEN: Статические PNG/multipart/фото-контракт приняты; multipart не отправлялся. | [3b01198e5cc350f15cefdda5190bee963dc35075](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/3b01198e5cc350f15cefdda5190bee963dc35075/reviews/qa74-22-20261206/photo-review/PHOTO-REVIEW.md) |
| 8 | `qa22_publish` — Draft → publish и связи по A | 13:11:28 | OPEN: Статические P/D/A и штатный publish приняты; draft и публикация не создавались. | [57a9d45d3ce59b6b07652d74e0f491ba818213e8](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/57a9d45d3ce59b6b07652d74e0f491ba818213e8/reviews/qa74-22-20261206/publish-review/PUBLISH-REVIEW.md) |
| 9 | `qa22_sql` — Штатный источник и SQL | 13:14:53 | OPEN: Статические SQL/source checks приняты; SQL в этом run не выполнялся. | [a8aadcc8ba7f22957a62d89c50134a210b535013](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/a8aadcc8ba7f22957a62d89c50134a210b535013/reviews/qa74-22-20261206/sql-review/SQL-REVIEW.md) |
| 10 | `qa22_p59` — API и видимая карточка П59 | 13:13:21 | OPEN: Статические API/DOM/snapshot checks приняты; П59 не открывался. | [76ecf1abbd055bb90670ea333b58cf8554e24e58](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/76ecf1abbd055bb90670ea333b58cf8554e24e58/reviews/qa74-22-20261206/p59-review/P59-REVIEW.md) |
| 11 | `qa22_cleanup` — Остановка и собственная очистка | 13:07:34 | PASS_CREATED_WRAPPER_ONLY: Entry/caller завершились, исходный request восстановлен, собственный checkout удалён; native cleanup N/A. | [2c5a71b23c844155a12208e67b416c16b3a12699](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2c5a71b23c844155a12208e67b416c16b3a12699/reviews/qa74-22-20261206/cleanup-review/CLEANUP-REVIEW.md) |
| 12 | `qa22_outcome` — Критерии итогов и первичные файлы | 13:20:50 | PASS_RESULT_RECONCILIATION: Первичные данные согласуются с BLOCKED/exit2 и отсутствием прикладных измерений. | [bb91e4fe980fddb076395d843b3cf3148a4f140a](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/bb91e4fe980fddb076395d843b3cf3148a4f140a/reviews/qa74-22-20261206/outcome-review/OUTCOME-REVIEW.md) |

### Независимая послепрогонная сверка

- [POSTRUN-RUNTIME](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/bff5b6914d964b7eddf295d1081b344f68b0da75/reviews/qa74-22-20261206/runtime-review/POSTRUN-RUNTIME.md): сверка 13:34:00 МСК, readback 13:35:35 МСК, `bff5b6914d964b7eddf295d1081b344f68b0da75`.
- [POSTRUN-CLEANUP](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d91fda30c86dd606bc6bafb503db2bc32d6601bf/reviews/qa74-22-20261206/cleanup-review/POSTRUN-CLEANUP.md): сверка 13:33:11 МСК, readback 13:34:27 МСК, `d91fda30c86dd606bc6bafb503db2bc32d6601bf`.
- [POSTRUN-OUTCOME](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/f76f00a3f3fe40d1013e5a37e919aa722d70d944/reviews/qa74-22-20261206/outcome-review/POSTRUN-OUTCOME.md): сверка 13:36:22 МСК, readback 13:36:43 МСК, `f76f00a3f3fe40d1013e5a37e919aa722d70d944`.

## Сохранённые границы согласованного теста

Статически подтверждены один продавец32002 и отдельный moderator32003 для чтения П59; native вход, CSRF/Origin, принадлежность фото, различие ролей P/D/A без требования численного D≠A, один multipart/draft/publish и штатный `vsdAdSource`. Это не запускалось в данной попытке.

Источник штатно пишется после commit публикации и может подавить ошибку; HTTP200 недостаточно. API/DOM содержат агрегаты без A; связь предусматривает SQL joins по A на нулевой собственной БД. `sus_min` остаётся native false→0, без подстановки5. Draft parser структурно допускает100, выбранный publish limit10, сценарий1. Сохранены исходный фильтр даты и штатный auto-refresh П59; строгие условия снимков и единственного Today GET не ослаблены. Подробные границы статической приёмки перечислены в отдельных отчётах.

**Timeweb HOLD.** ACT принят ранее и не повторялся; GROWTH остаётся OPEN вне задания. Действующие БД, основной домен, настройки Timeweb, приложение кандидата, платежи и внешняя доставка сохранены. Повторный ADSRC в рамках QA74-22 не разрешён; попытка1/1 завершена.
