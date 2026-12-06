# QA74-22 — независимая сверка приватности, закреплённых входов и отсутствия дубля

**PASS — STATIC_PINS_AND_DUPLICATE_BASELINE.** Это статическая сверка доступных доказательств, не допуск антивируса и не результат ADSRC.

Проверено **06.12.2026 12:37:09 МСК** (09:37:09 UTC). Исполнитель `/root/qa22_pins`. Среда: обычный Чат, закрытый GitHub connector и обработка текстов/хешей в памяти. Запусков и изменений refs нет. Timeweb HOLD.

## Закреплённая база

| Сущность | Значение |
|---|---|
| Репозиторий | `Garik1974/Garik1974-viksale-timeweb-review`, фактически `private=true` |
| Текущий main / закрытый QA74-21 | `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b` |
| Git tree main | `9faa0a482cfd37e28c363031158ba7457af313c4`, не усечён,2086 blobs |
| Кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; private Git commit существует |
| COPY | `00d76fdd0c078e675ad673cdfffe02339e819c48`; точные8 архивных оригиналов |
| Принятый пакет | `7e81ebe21901c57f88ad105d83c39564930d59bd` |
| Независимая приёмка | `306853ce38cafbdbe42bf1355637f7e191c701b5` |

Пакет и acceptance — прямые предки main. Кандидат имеет собственный private Git tree `f62b86a5987884c20285f6e8599df7690f0ca667`; находящийся в нём `candidates/qa74-10-20261206/CANDIDATE-PINS.json` имеет тот же Git blob, что принятая копия в пакете. Все141 записи manifest сохранены; candidate tree SHA256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`, extended149 SHA256 `c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9`.

## Полные хеши основных входов

| Вход | Байты | SHA256 | Git blob |
|---|---:|---|---|
| [manifest](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e81ebe21901c57f88ad105d83c39564930d59bd/reviews/qa74-21-20261206/package/MANIFEST.json) | 47059 | `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202` | `3e15413961decc753de78fae3dfe14f015f21fd7` |
| [acceptance](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/306853ce38cafbdbe42bf1355637f7e191c701b5/reviews/qa74-21-20261206/safety-review/ACCEPTANCE.json) | 336 | `8d85a1cc2df530cf2628985e13a1822823fd7e5d24fd30f0d2920541feda38bd` | `e173b7cf145f9ce815d80a65129cbfba02c02cd5` |
| [request](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/FUTURE-REQUEST.json) | 724 | `7ab7887b6ab2c4da5be5220459c744976f7f40906ec6542c20d30adb4ba63065` | `630f541ad9225bd88dc30d01bbc16a1594b2c8fa` |
| [source_map](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/SOURCE-MAP.json) | 7803 | `db43ebc2b672bc26a30c98d3fdaf07a45cef73223110264668b64e8d9496c2c9` | `ff00cf3d39632832448aa2a697fb5f59e9e3781d` |
| [candidate_pins](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/candidate/CANDIDATE-PINS.json) | 29863 | `b330abdd8c744a48c2c15074b64a079429b82aa350a6b46a57cb76c8b67cec45` | `e3ed430f7ddf88c97885e241458121f0ace09805` |
| [instructions](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/CHATGPT_INSTRUCTIONS.md) | 7083 | `3b7d3933621aff666b7baef85cb50fbe88d192a49b931447238538bb3e557474` | `225aab8bec8d205f186af02f1e6f21dbd52eb8ab` |

Манифест совпал с заданным SHA256 `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202`. ACCEPTANCE имеет schema `qa7421.independent-acceptance/v1`, PASS / STATIC_PACKAGE_ONLY, exact package и manifest; execution_authorized=false/runtime_executions=0.

Исторический FUTURE-REQUEST QA74-21 остался отключённым: execution_authorized=false, owner_approved=false, оба поля commit=null, request_is_trigger=false. Я не менял ни его, ни исходный manifest. Новое разрешение владельца относится к отдельному QA74-22 caller после всех обязательных проверок.

Полностью перечитаны **14 тел**: шесть основных документов и восемь оригиналов. Для каждого независимо вычислены UTF-8 байты, SHA256 и Git blob SHA1. Векторные проверки SHA256/SHA1 abc и empty Git blob совпали. **8/8 оригиналов совпали** с SOURCE-MAP по всем трём признакам. В SOURCE-MAP сохранена upstream-ревизия; публичный COPY-репозиторий не открывался.

Дополнительно61/61 package pins сверены с фактическим main tree по Git blob и размеру;50/50 runtime mapping замкнуты на закреплённые источники. Физических файлов пакета65. Эта проверка не выдаётся за повторное чтение всех61 тел: полный текущий body-read выполнен для перечисленных14 входов, остальное — exact Git tree и принятая manifest-связь. Подробности в [INPUT-PINS.json](INPUT-PINS.json).

## Проверка отсутствия ранее запущенного QA74-22

- Полная доступная страница Actions: total_count57, возвращены все57; активных0.
- Полный список ветвей:58 на странице per_page100; названий QA74-22/qa7422 нет.
- Все57 существующих прогонов созданы раньше main QA74-21 (08:56:47 UTC); ни один не относится к package/acceptance/d934 head.
- Последний private run —47621420411, создан07:09:13 UTC. Принятые CGI/browser не повторялись.
- Полное дерево main:2086 blobs, truncated=false; путей QA74-22/qa7422 нет. Отдельно перечислены56 request/control/result paths.
- Имена, display titles и ветви всех57 прогонов не содержат QA74-22/qa7422.

Снимок минимальной metadata с API-адресами и полными run IDs/ветвями сохранён в [DUPLICATE-BASELINE.json](DUPLICATE-BASELINE.json). Сырые журналы, секреты и реальные данные не читались.

**Граница вывода:** отсутствие дубля подтверждено только для видимой полной истории Actions, ветвей и закреплённого main tree на время чтения. Не утверждается отсутствие удалённых/скрытых runs или не привязанных Git objects. Проверка не расходует и не резервирует разрешённую попытку. Непосредственно перед единственным dispatch root обязан перечитать состояние и применить устойчивую защиту от повторного request/attempt.

## Что остаётся до исполнения

Разрешение Игоря Владимировича на один ADSRC принято как вход задачи; оно не отменяет обязательную проверку точных скриптов и установленного антивируса. В этом направлении антивирус не запускался и его результат не заявляется. Фактический новый runner/CGI/browser также не запускался.

Следующий владелец — root: завершить остальные независимые gates, включая подтверждённое сканирование точного caller и исполняемых входов. Если такого сканирования нет, закрепить только caller и SHA-список, сообщить владельцу точный локальный набор и оставить исполнение BLOCKED. При любом несовпадении pins/приватности/изоляции — остановка без подмены или повтора.

Запись исполнителя ограничена `reviews/qa74-22-20261206/pins-review/`; только detached Git commit. Ветви, workflow, request-каталоги запуска, Timeweb, продуктовый код, БД, установки и внешние обращения не затронуты.
