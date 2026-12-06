# QA74-22 — caller для отдельной ветки и единственной попытки

**Подготовлено к независимой статической сверке. Исполнение: BLOCKED_NEW_CALLER_AV_REQUIRED.**

Автор `/root/qa22_caller`. Среда: обычный Чат, закрытый GitHub и обработка исходников/хешей в памяти. Единственный исполнитель будущего прогона — root. Редакция v3 подготовлена 06.12.2026 в **13:02:36 МСК**; точное время коммита и повторного чтения передаётся отдельно.

На 12:52:55 МСК Private подтверждён; main и отдельная ветка `qa74-22-adsrc-20261206-001` обе указывали на `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b`. В Actions те же 57 прогонов, активных 0. Автор refs не менял. Исходная редакция `98a54b335cf89a9021e346ac62f7a8094d43496e` имела 0 push-runs.

## Комплект и контрольные хеши

В `caller/` ровно 10 файлов. [CALLER-FILES.json](../caller/CALLER-FILES.json) закрепляет девять источников; собственный SHA256 манифеста: `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e`. [README](../caller/README.md) и [контракт](../caller/CALLER-CONTRACT.json) описывают порядок.

| Файл | Байты | SHA256 |
|---|---:|---|
| bootstrap.py | 10216 | `96198674c802c27511a1d4890ec247e61b4d051b593a63babd15e8a6082691ba` |
| caller.py | 23235 | `9156eb49dd5b57ef65e9b8a7d1e0d9ac04162a001dc968453739e78d2495c532` |
| git-askpass.py | 122 | `1a94ce34e17c603e0d09222be4ea402ddf53d3bd0e45b1771ef41acc0fbc2297` |
| workflow-template.yml | 12802 | `b875470aa27ba37421daeb78f948e0122b2b9e1996cb8444ac513c57f4784f40` |
| REQUEST.json | 801 | `8d0edcf188d19993e97ada720c4fe64513f251ca12060317dfc5978fd194fd87` |
| ACTIVATE-TEMPLATE.json | 944 | `65baaa14474becac8dfa2d58c2817f98d47569d7a2cb38e0b359a35d89988fcd` |
| AV-RECEIPT-TEMPLATE.json | 2591 | `ea9435479b65ffda9a9ca0d2edb8046c9b804b175b0d093777f1d7f953e0830d` |
| CALLER-CONTRACT.json | 5554 | `1bb2669ad6e504bbb218ee01920204aa6720d88522a55266750b2b506a68dacb` |
| README.md | 7292 | `e0e33ab06a1d266c904fe00eb5a7773622f3f565e6d47b39aac947d0e7ae869a` |
| CALLER-FILES.json | 3205 | `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e` |

Исходные manifest/FUTURE-REQUEST QA74-21, принятый пакет `7e81ebe…`, acceptance `306853c…`, кандидат `869d569…` и продуктовые файлы не изменены. Новый REQUEST находится только в inert-каталоге reviews/caller и не является триггером.

## Ветка, вход и одна попытка

Будущий workflow слушает только push указанной отдельной ветки и ровно `activation/ACTIVATE.json`. Сейчас template находится вне `.github/workflows`, ACTIVATE отсутствует. Root сможет перенести точные bytes template на эту ветку и последним действием создать fully-pinned activation после проверок. Этот протокол не использует запись main или workflow_dispatch.

Права: contents:write для собственного claim/results на этой ветке; actions:read для контроля дубля. Требуются run_attempt=1 и единственный current run в истории ветки. После всех gates caller атомарно создаёт `execution/ATTEMPT-CLAIM.json` через create-only API без sha обновления. Existing/conflict/неизвестный сетевой исход или другой parent блокируют entry. Claim не сбрасывается даже после BLOCKED. Concurrency лишь дополняет этот контроль.

Принятый entry допускает только QA21 request path и prefix. Поэтому внутренний ID — `qa7421-adsrc-qa7422-001`. После gates новая разрешённая копия REQUEST материализуется только в собственном одноразовом checkout поверх рабочей копии FUTURE-REQUEST. Оригинальные Git bytes проверяются и восстанавливаются после entry. Ошибка восстановления означает BLOCKED и сохранение своего checkout. Постоянные результаты сохраняются под QA22/execution/run-<id>-attempt-1/.

## Среда, сеть и данные

Внешняя часть использует только установленные git/Python и private GitHub. Remote actions/uses, установки и дополнительные dependency downloads отсутствуют. Bootstrap полностью включён в workflow и отдельно закреплён для антивируса; фиксированный askpass не содержит токена. GitHub token не входит в окружение entry.

Фактические Image* передаются без подстановки ожидаемых констант. Label Ubuntu24 не доказывает конкретный ImageVersion; несовпадение блокирует. Checkout находится в собственном каталоге GITHUB_WORKSPACE; общие предки не изменяются. Внутренние CGI gate, права/CSRF, HTTP/MySQL, network namespace и очистка остаются в неизменном принятом пакете.

## Антивирус и закрытые замечания

BASE_AV по неизменным 355 входам принят по [пользовательской квитанции](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/4fe77e04e70485a42046287a1dfdb3788082a235/reviews/qa74-22-20261206/integration/BASE-AV-RECEIPT.json). Это owner attestation; сырой локальный журнал автор не открывал. Повторный scan базы не требуется.

Остался NEW_CALLER_AV для десяти точных файлов после финальных независимых исправлений. NEW inventory проверяется по содержимому: exact repository/source commit, package/caller manifest, полный набор путей/размеров/SHA256/Git blobs и alias workflow с теми же bytes. Ссылка на inventory и флаг all_files сами по себе недостаточны.

INV-AV-01: оба gates требуют exact integer0 для threats/suspicious/skipped/errors, завершённое сканирование и установленный сканер. Версия engine записывается при наличии, неизвестная не выдумывается и не становится новым требованием пересканировать базу. INV-AV-02: закрыта привязка всех десяти NEW файлов к фактической описи. Дополнительно формат source SHA проверяется до git show.

CLN-AV-01 устранён в v3: вместо обязательного выдуманного argv принимается фактический метод CLI с наблюдавшейся командой либо GUI с источником квитанции от владельца/контролирующего Codex и null/empty argv. Идентифицируемый immutable primary_report обязателен для обоих вариантов. Остальные строгие gates не менялись. Bootstrap и embedded workflow побайтно совпадают с v2.

AV template не является CLEAN; activation template остаётся false/null. Fixed embedded PHP/JS входят через родительские исходники. Старые start_site CGI shell wrappers не вызываются выбранным маршрутом и не объявлены искусственным активным блокером. Scan исходников не выдаётся за текущий антивирус всех бинарников runner.

## Очистка и первичные доказательства

Entry вызывается не более одного раза. Caller не повторяет его разрушительную внутреннюю очистку и не добавляет timeout-kill, обходящий accepted cleanup. Разрешены только ограниченные JSON и обезличенные PNG. Они атомарно публикуются на той же закрытой execution-ветке.

Свой control-checkout удаляется только после подтверждения внутренней очистки, восстановления request и сохранения первичных файлов. Bootstrap проверяет dev/inode/UID/GID/mode и fd-safe rmtree; затем сохраняет отдельную квитанцию фактического удаления. При hard cancel/timeout без квитанций результат BLOCKED — очистка не предполагается.

Python parser/compiler, SQL, CGI, браузер, антивирус, local filesystem, публичный репозиторий, DeepSeek и Timeweb не использовались. Исполнительных проверок этой новой обвязки нет. Это подготовка исходников; финальные независимые отзывы и NEW scan ещё требуются.

Следующий шаг root: получить конечные отзывы направления 5 и 11, принять точные исправления и freeze, затем передать контролирующему Codex только NEW scope для установленного локального антивируса. Дополнительное «Разрешаю ADSRC» не требуется — разрешение уже получено. **Timeweb HOLD.**
