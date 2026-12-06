# QA74-22 — независимый контроль итогов и первичных доказательств

**Статическая сверка: PASS. Сквозной результат не измерялся; допуск BLOCKED_NEW_CALLER_AV_REQUIRED.**

Направление 12, время сверки: 2026-12-06T13:20:50.000+03:00. Среда — private GitHub connector, чтение и хеширование в памяти. Проверены 17 полных входов; размеры/SHA-256/Git blobs совпали. Проектные скрипты, SQL, CGI, браузер и антивирус не исполнялись. Фактическая очистка сейчас **NOT_APPLICABLE**, поскольку среда не создавалась.

## Закрепление

Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; COPY `00d76fdd0c078e675ad673cdfffe02339e819c48`; принятый пакет `7e81ebe21901c57f88ad105d83c39564930d59bd`; приёмка `306853ce38cafbdbe42bf1355637f7e191c701b5`; baseline `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b`.

MANIFEST SHA `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202`. Caller `61346436d844a32c8375da3a960635206acd89de`, CALLER-FILES SHA `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e`. NEW10 опись `72feadeafb6ac8bcf9dde7939ef89f14126c3ffc`, SHA `b44b1d87f4062fd77d8bec4fd860b30eab3ab7fd738f8893f1ed00f5190b442b`. Root static acceptance — `14cf5cd68a089c8549b7f910657e59e7a58b45a0`, integration/CALLER-ACCEPTANCE.json, SHA `e9c95b06d367f494a2164f4b8a54bca5c8dd44cbff5acb076bfc53680e4ca75a`.

## Истинная семантика итога

| Итог | Условие | Код | Действие |
|---|---|---:|---|
| PASS | Измерены штатные P/D/A, источник по A, SQL/API/DOM и строгие снимки; подтверждены конечные права/схема/исходники/сеть/очистка и private-публикация доказательств | 0 на всех слоях | Root перечитывает первичные файлы и ref, принимает только этот ADSRC; Timeweb HOLD |
| FAIL | Завершённое наблюдение выявило BusinessMismatch, а последующие проверки и очистка подтверждены | 1 | Сохранить конкретное расхождение, без дозаписи источника и повтора |
| BLOCKED | Предусловие/среда/транспорт/тайм-аут/снимок/счётчик/квитанция/очистка или сохранение доказательств не подтверждены | 2 | Записать фактическую фазу, безопасный журнал и отсутствующее доказательство; эксперимент не повторять |

Поздняя ошибка очистки или публикации может заменить внутренний PASS или FAIL итогом BLOCKED. GitHub conclusion сам по себе недостаточен. `vsdAdSource` выполняется после commit публикации и подавляет своё исключение: HTTP200 при отсутствующем источнике выявляется SQL-сверкой как FAIL при полноценной дальнейшей очистке. Ошибка чтения SQL или транспорта означает BLOCKED.

Классификация следует точному месту отказа: ADSRC_MOSCOW_DAY_CHANGED через _need — BLOCKED; ADSRC_FINAL_NATIVE_ONE_EVENT_COUNT через _business — FAIL, включая его конечную проверку дня, если позже не возникает блокер очистки/квитанции.

Одна попытка защищена history/run_attempt=1, create-only claim и единственным entry call. Отсутствие claim после раннего отказа job не разрешает повтор. `qa7421-adsrc-qa7422-001` — внутренний request ID, не GitHub run ID.

## Первичные файлы

Общий префикс будущего результата: `reviews/qa74-22-20261206/execution/run-<GITHUB_RUN_ID>-attempt-1/`.

| Файл | Доказательство |
|---|---|
| QA7422-BOOTSTRAP.json | Конечный status/exit, published_commit, own checkout removed и отдельный private Git readback |
| QA7422-CALLER.json | Точные пины/AV, entry_calls=1, claim, восстановленный исходный request, runtime cleanup и SHA нижних файлов |
| QA7421-ENTRY.json | Фактические версии/образ/head/manifest, child reaped, пустая собственная группа и namespace cleanup |
| QA7421-EXECUTION.json | Один ADSRC case, source hashes, loopback-only, output audit, Xvfb/netns/owned roots removed |
| adsrc/QA7417-ADSRC.json | Фазы, native logins, browser/CGI, роли/схема/постусловия и browser/photo/native/short-path cleanup |
| adsrc/ADSRC-NATIVE-RESULT.json | P/D/A, SQL zero/before/after/final, штатный call chain, API/DOM, strict snapshot и точные изменившиеся поля |
| adsrc/ADSRC-source-card-before.png и -after.png | Два безопасных обрезанных снимка, размеры/SHA, privacy, exact label/value/caption и геометрия <0.25px |
| adsrc/ADSRC-source-card-readiness-before.png и -after.png | Только условные диагностические снимки при сбое готовности, если проходят privacy/image guards |

Отдельно — `execution/ATTEMPT-CLAIM.json` и фактические GitHub metadata: ID/head SHA/attempt/branch/event/время/conclusion. Исторические имена QA7417/QA7421 сохраняет неизменный пакет. Текущую попытку доказывают новые QA7422 envelopes, фактическое время и checkout SHA, отличный от SHA кандидата, исходного caller и последующих claim/result/receipt commits.

`QA7422-CALLER.json` сериализуется до result publication: published_commit находится в безопасном stdout и bootstrap receipt. Bootstrap JSON также создаётся до собственного receipt commit. При раннем отказе/сбое публикации Git-квитанция может отсутствовать: root сохраняет bounded Actions log, отмечает отсутствующие файлы и BLOCKED. Неизвестную очистку нельзя заменить предположением. Privacy failure может удержать PNG, сохранив причину в JSON при достижимой стадии.

## Границы

- API/DOM показывают агрегаты без A. Их связь доказывают SQL по A, нулевой baseline, единственная source-строка и неизменная финальная корреляция.
- Sus_min остаётся native false→0, порог5 не предполагается. Нижняя московская граница времени и отдельные проверки дня/окна сохраняются.
- Штатный auto-refresh П59 не отключается. Второй GET может вызвать ADSRC_SINGLE_NATIVE_TODAY_RESPONSE или ADSRC_EXACT_ONE_NATIVE_TODAY_REQUEST и BLOCKED.
- Privacy/готовность/изменение метрики — BLOCKED; семантическое несовпадение SQL/API/DOM — BusinessMismatch/FAIL при сохранной цепочке.
- Полная форма публикации, одобрение модерации, другие карточки П59, HTTP GET изображения, default owner challenge, ACT/GROWTH не принимаются этим сценарием.
- Граница стенда — network namespace и собственные пути; chroot/PID/mount isolation не заявлены. Унаследованный webdriver killpg и resource_guard/coordinator pidfd различаются.

## Следующий вход

**Контролирующий Codex:** отдельно проверить точные NEW10 установленным антивирусом и связать чистую квитанцию с caller613464… и описью72fe…/b44b…. BASE355 уже зачтён по сообщению владельца: Kaspersky,12:45:16–12:45:20 МСК,649 OK, все отрицательные счётчики0,exit0. Сырой локальный журнал данным проверяющим не читался. Повторный scan неизменной базы и повторное «Разрешаю ADSRC» не требуются.

**Root:** после новой квитанции и остальных применимых проверок вновь сверить private/ветку/отсутствие job и claim, активировать точные файлы и выполнить один case. Несовпадение фактического образа, модулей или изоляции — BLOCKED без установки, подмены или повтора. На момент моего независимого чтения 2026-12-06 10:16:12 UTC ветка была на `14cf5cd68a089c8549b7f910657e59e7a58b45a0`, main — d934…, Actions по ветке —0. Нового run ID нет.

Все 12 направлений реально назначены по сведениям интегратора, максимум3 субагента одновременно; ранний checkpoint11 — историческая отметка. Этот агент меняет только outcome-review и не исполняет сценарий. **Timeweb HOLD.**
