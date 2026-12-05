# ВикСейл · QA74-2 · независимое чтение фактического восстановления

**PASS_WITH_LIMITS: выбранный профиль чистого восстановления выполнен, 6/6 этапов PASS.**
Проверены первичные результаты единственного запуска
[47549801147](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47549801147).
Задание `qa742-clean-restore-20261205-001`: одна попытка, `max_retries=0`, exit 0.
Обязательных исправлений по этому результату не найдено.

Исходный commit задания: `f36f6cc775fd81342512c457d256add69b34136d`;
input commit: `701ddf5fbc4bb546f9a33c113e84cf684f0ad64b`;
неизменяемый commit первички: **`ce9afd602bf4fb8cada3342ada16e49a184715b7`**.
Координатор выполнил запуск; независимый проверяющий использовал только чтение
GitHub API и локальную проверку артефактов. Повторных запусков, cancel, submit,
PHP/MySQL/HTTP исполнения проверяющим и действий на Timeweb не было.

## Фактический результат и его границы

| Компонент | Результат нового запуска | Что не утверждается |
|---|---|---|
| Четыре точных пакета | PASS: 906 файлов материализованы отдельно, ZIP и внутренние manifests проверены. | Полнота резервной копии всего рабочего сайта. |
| Native / кабинет | PASS: отдельное файловое восстановление 383 app files. | Новый повтор login/logout; прежняя приёмка наследуется. |
| Почтовый кандидат | PASS: 11 файлов материализованы отдельно, callback не активирован. | Новый mail/SMTP прогон или интегрированный staff HTTP login. |
| Доска | PASS: 15 исходных DDL, 86 отношений, фиксированный синтетический SQL/media-снимок восстановлен. | Восстановление исторических/рабочих строк либо новый photo-upload/publish/moderation flow. |
| Магазин | PASS: 27 SQL-файлов, 60 отношений, существующий синтетический product↔stock восстановлен. Orders/items/checkouts/reserved units — 0. | Новый native Shop HTTP, checkout/concurrency или платёж. |
| Публичное чтение Доски | PASS: два native GET, правильная карточка и побайтово совпавшее фото по одному listing ID. | Новая полная UI/CSS/JS матрица. |

Основная первичка — [QA742-RESTORE-RESULT.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/ce9afd602bf4fb8cada3342ada16e49a184715b7/persistent-results/47549801147/tasks/qa742-clean-restore-20261205-001/artifacts/QA742-RESTORE-RESULT.json).
Статус внешней среды и очистки — [QA742-EXECUTOR-RESULT.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/ce9afd602bf4fb8cada3342ada16e49a184715b7/persistent-results/47549801147/tasks/qa742-clean-restore-20261205-001/artifacts/QA742-EXECUTOR-RESULT.json).

## Связь снимка и публичных байтов

Listing `74201` связан с draft `74202`, photo `74203`, moderation `74204`,
owner `74211` и staff `74212`. Все восемь проверяемых linkage-counts равны 1.
Статус объявления — active; `local_test=false`. Состояние `approve` импортировано
из заранее подготовленного снимка; новое решение staff HTTP не совершалось.

| Чтение | HTTP | Байты | SHA256 |
|---|---:|---:|---|
| `/ad/74201/` | 200 | 2 955 | `aaa2402c79ee6cd2e24bc272094881e83dec519221f1b38e3304fef0290d5ebb` |
| `/ad/74201/photo/74203.webp` | 200 | 136 | `d9313bbc034c921cac3fc25e09e6f4808a9249c1361be44fd4dab0d122e15ca8` |

Изображение, полученное через настоящий PHP CGI/public-view DB role, побайтово
совпало с подготовленным reviewed WebP. Отдельно проверены исходный PNG (278 B,
SHA `76a3f0b38c3d540d1a46765fffadf62486016c7f223b3079ecaf95510d340026`),
source WebP (148 B, SHA `cca67a55f9fd12b5b2f2f02967054d1fe21579319acd7b96808cc1f63d2c29e7`)
и неизменный SNAPSHOT.json. SQL снимка сохранил SHA
`0f6a79024e70a50c15e16121c2e30315b8c343793bb3562fd89cb852f33c7a3b`.
Исходные 15 DDL Доски и 27 SQL-файлов магазина сверены с закреплёнными входами.

## Среда, время и очистка

Внешнее задание выполнялось **5 декабря 2026 года, 20:47:09–20:50:22 МСК**
(17:47:09–17:50:22 UTC). Сам Linux restore: **20:49:26–20:50:11 МСК**.

- Свежая Windows VM `10.0.26100`, Python Windows `3.12.10`.
- Новая Ubuntu 24.04 WSL1; rootfs SHA проверен:
  `2a790896740b14d637dbdc583cce1ba081ac53b9e9cdb46dc09a2f73abbd9934`.
- CLI PHP **8.3.6** и отдельно измеренный CGI PHP **8.3.6**, SAPI `cgi-fcgi`.
- MySQL **8.0.46-0ubuntu0.24.04.5**, Python Linux **3.12.3**.
- `dpkg-query` подтвердил все 11 требуемых пакетов; подробности в
  `RESTORE-VERSIONS.json`.
- Внутренний `cleanup.completed=true`: процессы остановлены, private tree и
  распакованные input roots удалены. Отдельный Windows receipt:
  `wsl_cleanup_ok=true`.

Режим — явно `DISPOSABLE_VM_LOOPBACK`. Сервисы привязаны к loopback, PHP
mail/network/shell functions выключены, SMTP listener не запускался. Kernel-level
egress firewall не заявлен. Проверка не измеряет web PHP, права или mail route
Timeweb. Timeweb requests/mutations, production data reads и external mail — 0.

## Целостность публикации и переносы строк

Внешняя квитанция перечисляет **115** собранных Linux artifacts; вместе с самой
квитанцией это **116 task artifacts**. Из них **99** совпадают с исходными
PERSISTENCE size/SHA непосредственно. Ещё **17** — executor JSON и 16 SQL —
сохраняют тот же текст после нормализации CRLF/mixed-newline в Git. Это не
объявлено полным совпадением всех файлов с raw SHA из PERSISTENCE.

Все 17 случая имеют отдельное доказательство:
[NEWLINE-RECONCILIATION.json](NEWLINE-RECONCILIATION.json). В
`newline-proof/reconstructed-original/` сохранены восстановленные **безопасные
артефакты до Git**, каждый с точным исходным размером/SHA из PERSISTENCE; их
CRLF→LF преобразование точно равно опубликованным байтам. Для mixed SQL рецепт
привязан к исходному ZIP/member SHA и стабильным alias substitutions. Это не
реконструкция секретных фактических schema/principal значений и не raw config.
Опубликованная первичка сохранена без изменений.

Независимый набор проверки — 118 файлов с учётом summary и PERSISTENCE manifest.
Для 13 файлов напрямую проверены Git blob SHA; ещё 105 SQL прочитаны из полных
added-file hunks того же immutable commit, проверены counts и исходные SHA с
учётом указанной нормализации. [INTEGRITY.json](INTEGRITY.json) явно различает эти
способы. Дополнительная CRLF-нормализация summary относится к служебному файлу
вне 116 task artifacts.

Ordered ledger содержит 63 различных harness SQL statements. Все завершились
успешно хотя бы один раз. Единственный повтор — readiness `SELECT 1`: 9 попыток
до/при запуске MySQL, 1 успешная; импорты не повторялись. Шесть authentication
литералов редактированы, их raw statement SHA исключены. Оригинальные DDL,
hash фактически переданного SQL и безопасный опубликованный текст различаются
явно. Native application SQL не перехватывался этим ledger.

Проверка текстов не обнаружила фактических случайных schema/principal names или
неотредактированных `IDENTIFIED BY` literals. Это ограниченная проверка заданных
проекций, а не утверждение абсолютного отсутствия любых секретов. Raw server
logs/configs не запрашивались.

## Следующий шаг

Передать в QA74-3 неизменные четыре source ZIP, snapshot/harness ZIP
`b7d4062bbd5ad215e46a92f6dc4df099efe0bcdebb1d74606a1eeab08cff61f4`, внешний
wrapper/bootstrap pins и эту immutable первичку. Невидимое новое вложение с
инструкцией не было додумано: выполнен явно описанный профиль существующего
QA74 HANDOFF/runbook. Исторический полный database/media backup, offline OS
cache и разрешение/готовность Timeweb к установке остаются отдельными входами.
