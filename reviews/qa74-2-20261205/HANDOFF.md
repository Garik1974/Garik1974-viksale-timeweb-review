# ВикСейл · QA74-2 · передача в QA74-3

**Кандидат закреплён. Чистое синтетическое восстановление — PASS, 6/6. Установка на Timeweb — BLOCKED.**

Начать с [итогового отчёта](QA74-2-REPORT.md), [порядка восстановления](RESTORE-RUNBOOK.md), [машинного статуса](STATUS.json) и [точных входов/условий QA74-3](QA743-INPUTS-AND-GATES.json).

Место продолжения: закрытый `Garik1974/Garik1974-viksale-timeweb-review`, `reviews/qa74-2-20261205/`; канонический журнал — `reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md`. В `COPY-VikSale` ничего не опубликовано. Сохранённый run 47549801147 используется без повторного запуска. [Подтверждение](runtime/PRIVATE-DESTINATION.json).

## Неизменные точки продолжения

| Назначение | Commit |
|---|---|
| QA74-1 baseline | `b6a0dd66855619a27188d5a808480c294fdaa397` |
| QA73 accepted baseline | `a75b922eee59a21530283400f70789ef8ea21c92` |
| QA74-2 точные executor inputs | `701ddf5fbc4bb546f9a33c113e84cf684f0ad64b` |
| Единственный manifest / run submission | `f36f6cc775fd81342512c457d256add69b34136d` |
| Неизменяемая первичка | `ce9afd602bf4fb8cada3342ada16e49a184715b7` |

Run [47549801147](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47549801147), task `qa742-clean-restore-20261205-001`, одна попытка, retry 0. Не переисполнять старый inbox manifest; новое задание требует нового ID и нового launcher pin.

## Что зачесть

- Прежние native login/logout/guest denial, Board creation/moderation и Shop concurrency QA73 остаются PASS в их испытанных областях. Полная матрица не повторялась.
- Mail QA74-1 — **9/9 PASS** на неизменном callback/gateway в прежнем PHP 8.3.6 CLI профиле; новая полная customer/staff HTTP-цепочка с ним ещё не испытана.
- В QA74-2 четыре ZIP восстановлены раздельно: 906 файлов. Доска импортировала15 DDL и фиксированный synthetic snapshot; магазин — 27DDL/seed в другую свежую schema.
- Восстановленная карточка 74201 и фото 74203 дали 200/200. Public WebP, 136 B точно совпал со snapshot SHA `d9313bbc034c921cac3fc25e09e6f4808a9249c1361be44fd4dab0d122e15ca8`.
- Фактический профиль: PHP CLI/CGI 8.3.6, MySQL 8.0.46-0ubuntu0.24.04.5, GD WebP; обе cleanup квитанции PASS.

## Что подготовить для следующей полной HTTP-проверки

1. Явное изолированное подключение `ClosedTestLoginMail` к прежнему native HTTP fixture. Старый loader выбирает другой callback; нужны раздельные `.invalid` allowlists, закрытый receiver и RAM-only наблюдение native OTP. Staff external route закрепить отдельно. Продуктовый код из QA74-2 не менять молча.
2. Для P55/P59 — origin/document-root manifest, точный server routing attachment и выбранный finite набор URI. `POST /api/v7/shop/checkout` уже есть в native source chain; QA73 входил в P55 через adapter. P59 принимает **номер** заказа P55. Его GET пишет audit log, поэтому не применять его как read-only Timeweb probe.
3. Frontend: 12 assets имеют source pins; переносимый безопасный ZIP содержит 11. `js/vs-suggest.min.js` доступен по точному authorized origin/member pointer и не скопирован из-за встроенного контактного значения. Полный дополнительный136-file ZIP также не включён. Персональные значения и маскированные новые версии исходников не публиковались.

Подробные остановки и минимальные действия — [QA743-INPUTS-AND-GATES.json](QA743-INPUTS-AND-GATES.json). Наличие исходников и успешное восстановление не равно готовой внешней маршрутизации.

## Доказательства и упаковка

Все 116 runtime artifacts прочитаны как exact Git blobs.99 совпали с pre-Git persistence bytes;17 newline-only преобразований отдельно доказаны, первичка сохранена без редактирования. В `evidence/run-47549801147/` находятся result/executor,42 source SQL,63 safe SQL ledger files,media и integrity receipts. Reconstructed pre-Git safe bytes лежат отдельно и помечены именно как proof.

Рабочего database/media backup и offline OS/package cache нет. Использована указанная QA74 HANDOFF/RESTORE инструкция @4cb96d75; нового вложения в контексте не было. Для иного документа нужен его точный доступный экземпляр.

На Timeweb в QA74-2 не выполнялось никаких обращений или изменений. Условия web PHP/DB identity/rights, background scope и закрытого почтового маршрута остаются прежними. Основной домен не переключён; установка, запись и отправка писем этим этапом не разрешены.
