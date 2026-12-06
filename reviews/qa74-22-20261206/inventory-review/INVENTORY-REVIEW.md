# QA74-22 — опись точных входов и антивирусная граница

**PASS — инвентаризация и проверка хешей. BASE_AV принят по квитанции владельца. NEW_CALLER_AV ещё не подтверждён; выполнение до него BLOCKED.**

Среда: обычный Чат, закрытый GitHub и обработка байтов в памяти. Файловая система, shell, Python/PHP, SQL, браузер и проектные скрипты не запускались. Исполнитель — /root/qa22_inventory; только каталог reviews/qa74-22-20261206/inventory-review/. Изменений refs, main, продукта или Timeweb нет.

## Закреплённая база

- Репозиторий исполнения: Garik1974/Garik1974-viksale-timeweb-review, база QA74-21 d934e304c0d1443e8f12bfe553c3606ac7bd3d9b.
- Принятый пакет:7e81ebe21901c57f88ad105d83c39564930d59bd; кандидат869d56919c50f5c4c6a6ab443ed977cff8d6d767; COPY00d76fdd0c078e675ad673cdfffe02339e819c48.
- MANIFEST SHA256 df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202; independent acceptance306853ce38cafbdbe42bf1355637f7e191c701b5,336B/SHA8d85a1cc2df530cf2628985e13a1822823fd7e5d24fd30f0d2920541feda38bd.

Полностью перечитаны65 физических файлов пакета, все61 manifest inputs совпали по bytes/SHA256/Git blob. Дополнительно подтверждён ACCEPTANCE.json. Два ZIP разобраны только в памяти, включая внутренний ZIP; для каждого члена вычислены bytes/SHA256/CRC32 и проверены путь/тип. Ссылок-симлинков, шифрованных архивных членов и небезопасных путей не найдено.

| Архив | Байты | SHA256 | Записей |
|---|---:|---|---:|
| inputs/commerce.zip |1362514|7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6|83|
| inputs/qa65.zip |2849929|41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0|70|
| qa65.zip!extras/p55-source-136.zip |1294689|01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7|136|

Полная BASE-опись:65+1+83+70+136=355 записей. Это отдельные логические file entries, включая контейнеры и члены, а не утверждение, что антивирус обязан сообщить именно355 внутренних объектов. В записи есть источник, цепочка вложенности, размер, SHA256, классификация и безопасный относительный путь для локального сравнения.

Native141 и extended149 заново восстановлены как карты байтов в памяти; tree hashes b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71 иc82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9 совпали. Отдельная ранее заявленная synthetic qa32-sample.webp даёт150-й будущий файл webroot. Продукт не материализовался и не запускался.

## Принятая новая квитанция владельца

Первоначально доступные SHA/static/secret-pattern отчёты не были антивирусным доказательством. Затем владелец передал результат установленного Kaspersky через контролирующий Codex: Valid-подпись, базы06.12.2026 08:55, scan06.12.2026 12:45:16–12:45:20МСК,649 объектов/649OK,0 обнаружений/подозрений/пропусков/ошибок,exit0,скриптов0. Область355 совпадает с этой BASE-описью,61 package pins совпал; две CRLF-копии заменены raw-байтами до scan.

Это **ACCEPTED_OWNER_ATTESTATION**. Сырой локальный лог и SHA-список остаются у контролирующего Codex; агент их не открывал и не подменяет такой факт собственной проверкой лога. Версия движка и часовой пояс времени баз не допридуманы. Каноническая квитанция root: [BASE-AV-RECEIPT.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4fe77e04e70485a42046287a1dfdb3788082a235/reviews/qa74-22-20261206/integration/BASE-AV-RECEIPT.json), SHA f01b8d9b6a1a2676c00c626ec61ac13f293ed1b87954e21514bc5fe4613bd3c5.

Неизменную BASE355 повторно сканировать не нужно. Новый caller, workflow и companions требуют собственной точной квитанции; новый source scan не доказывает совпадение фактической следующей VM или установленных бинарников.

## Активные и архивные источники

Опись шире минимального активного маршрута, чтобы сканирование архивов было полным.27 исходных SQL-членов commerce manifest участвуют в будущей одноразовой схеме; runtime/native_runtime.py импортируется;134 неизменных члена inner136 остаются источниками кандидата, а2 старых тела заменяются уже принятыми дельтами. Архивные linux_provision.py/concurrency.py/assemble_site_v2.py/assemble_native_pinned.py не вызываются выбранным ADSRC и не разрешают установки или второй сценарий.

Изучен фактический путь: worker→setup_mail→preflight→start_gateway, затем прямой Environment.cgi. Старые start_site() с генерируемым php-cgi-wrapper не вызываются; они отмечены как неактивные рецепты, а не как искусственный запускной блокер. Активные embedded PHP-r/JS и синтетические SQL-команды покрываются закреплёнными родительскими исходниками; runtime-конфиги, ключи и данные не выдаются за заранее существовавшие файлы с выдуманным SHA.

Установленные CGI/GD/семь модулей имеют исторические pins; Chrome/driver и остальные системные компоненты имеют отдельные ожидаемые версии и местами неизвестные binary SHA. Их текущая доступность, owner/permissions и фактическое состояние — будущий preflight. Локальная антивирусная проверка исходников не подтверждает AV установленных runtime binaries.

## Инструкции владельца

Прочитаны актуальные закрытые копии CHATGPT_INSTRUCTIONS.md,AI_START_RU.md,TASK_SUBMISSION_PROTOCOL.md,START_HERE_RU.md и зависимые SITE_HANDLER_INTEGRATION/AI_SITE_OPERATIONS/BROWSER_PROFILES. Дополнительно прочитаны текущие SECURITY_RULES_RU.md иSANDBOX_CAPABILITIES_RU.md из уже проверенного private instruction-source Garik1974/chatgpt-cloud-agent@a64d698c48e1dc1ba41a7cf867ebd5212edc9234; размеры/SHA совпали с1.2.7. В очередь этого репозитория не обращались.

Антивирусное условие не приписывается этим документам: оно прямо задано владельцем в текущем QA74-22. SHA/static search из QA68 и старые проверки архивов засчитаны только в собственном ограниченном смысле. Прочитанные семь execution-docs и два актуальных owner-docs не дают права изменять продукт, Timeweb или запускать посторонние операции.

## Точный новый caller v3 — ревизия для независимой проверки

Обновление 06.12.2026 13:05:53 МСК ограничено NEW10. BASE355, архивы и прежняя квитанция зачтены по неизменным байтам из 5cc12ab7d7e244d6dc4a094048c8963627a2429a; повторно не обрабатывались.

Прочитан закрытый commit **61346436d844a32c8375da3a960635206acd89de**. Его10 файлов перечислены ниже; все bytes/SHA256/Git blob проверены. Манифест CALLER-FILES.json содержит9 входов, сама опись NEW включает его десятым файлом. SHA256 CALLER-FILES: **78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e**.

**NEW-CALLER-SCAN-SCOPE.json SHA256: b44b1d87f4062fd77d8bec4fd860b30eab3ab7fd738f8893f1ed00f5190b442b**. Эта ревизия ещё ожидает независимую проверку направления11; при изменении байтов требуется обновить NEW-опись. До её принятия и отдельного подтверждения нового антивирусного результата запуск BLOCKED.

| Новый файл | Байты | SHA256 |
|---|---:|---|
| `bootstrap.py` | 10216 | `96198674c802c27511a1d4890ec247e61b4d051b593a63babd15e8a6082691ba` |
| `caller.py` | 23235 | `9156eb49dd5b57ef65e9b8a7d1e0d9ac04162a001dc968453739e78d2495c532` |
| `git-askpass.py` | 122 | `1a94ce34e17c603e0d09222be4ea402ddf53d3bd0e45b1771ef41acc0fbc2297` |
| `workflow-template.yml` | 12802 | `b875470aa27ba37421daeb78f948e0122b2b9e1996cb8444ac513c57f4784f40` |
| `REQUEST.json` | 801 | `8d0edcf188d19993e97ada720c4fe64513f251ca12060317dfc5978fd194fd87` |
| `ACTIVATE-TEMPLATE.json` | 944 | `65baaa14474becac8dfa2d58c2817f98d47569d7a2cb38e0b359a35d89988fcd` |
| `AV-RECEIPT-TEMPLATE.json` | 2591 | `ea9435479b65ffda9a9ca0d2edb8046c9b804b175b0d093777f1d7f953e0830d` |
| `CALLER-CONTRACT.json` | 5554 | `1bb2669ad6e504bbb218ee01920204aa6720d88522a55266750b2b506a68dacb` |
| `README.md` | 7292 | `e0e33ab06a1d266c904fe00eb5a7773622f3f565e6d47b39aac947d0e7ae869a` |
| `CALLER-FILES.json` | 3205 | `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e` |

workflow-template.yml находится только под reviews и не запускается. Будущий `.github/workflows/qa7422-adsrc.yml` — один явно заданный alias тех же байтов/SHA, не дополнительный источник и не уже созданный workflow. В template0 remote uses/actions; embedded bootstrap byte-identical bootstrap.py, созданный пофиксированномуисточнику git-askpass byte-identical122B companion.

Замечания INV-AV-01 иINV-AV-02 закрыты в этой ревизии: оба AV gates требуют точный integer0 для suspicious/skipped/errors; caller связывает NEW inventory с exact10file set (включая self-manifest), caller commit и manifest SHA, а также единственным alias.

CLN-AV-01 закрыт в v3: фактический CLI требует реально использованный argv; GUI требует источник окна/отчёта и null/empty argv. Выдумывать CLI-команду для GUI запрещено. Обязательные нулевые счётчики, installed scanner, времена, primary_report и точный NEW10 scope сохранены. Изменились только caller.py, AV-RECEIPT-TEMPLATE.json, CALLER-CONTRACT.json, README.md и CALLER-FILES.json; bootstrap/workflow/askpass/REQUEST/ACTIVATE совпадают с v2.

[NEW-CALLER-SCAN-SCOPE.json](NEW-CALLER-SCAN-SCOPE.json) · [NEW-CALLER-SHA256.txt](NEW-CALLER-SHA256.txt) · [Инструкция локального scan](ANTIVIRUS-SCAN-INSTRUCTIONS.md)

## Передача следующему исполнителю

Обязателен конкретный frozen caller commit, его точная NEW-CALLER-SCAN-SCOPE и свежая квитанция установленного антивируса на эту область. Любая правка байтов caller после scan делает соответствующий NEW scan неприменимым; BASE355 остаётся принятой, пока её байты неизменны. Независимые проверки5/11 должны принять конечную ревизию до активации.

Интегратор остаётся единственным исполнителем одного ADSRC. Новых прогонов этой инвентаризацией не создано, Timeweb HOLD. ACT/GROWTH и реальные данные вне задания.
