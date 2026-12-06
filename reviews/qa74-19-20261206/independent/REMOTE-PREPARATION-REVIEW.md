# QA74-19 — независимая сверка опубликованной подготовки

**PASS**, 2026-12-06T10:08:41.758794+03:00 МСК. Среда: read-only GitHub connector и локальные закреплённые файлы; браузер/SQL/PHP не исполнялись.

Подготовка [`82548abddf4549292bdc46b7cbaec9dd94eaac0b`](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/commit/82548abddf4549292bdc46b7cbaec9dd94eaac0b); tree `3ab8a75d00a42f0e728517abfcc8de7a4df91af4`; parent `bd6051c75488d3ebeac6e4f2aa791387661ce0ba`. Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; COPY `00d76fdd0c078e675ad673cdfffe02339e819c48`.

Заново прочитаны все четыре Python runtime-файла, workflow, manifest и trigger-audit: **7/7** exact по байтам/SHA256/Git blob. Все **17** additions подготовки совпадают с локальным PREPARE-MANIFEST по пути и Git blob; удалений/изменений существующих файлов нет, request в подготовку не включён. GitHub возвращает **0** запусков на preparation SHA.

Независимо проверен каталог18 workflows:17 прежних Git blobs сохранены, добавлен только QA7419. Старые triggers не задеты. Publisher `sandbox/publish_results.py` сохранил blob `86759eb554fcef99bd1e7e564ff45dd5bbf813cd`.

Конкретный request подготовил единственный исполнитель qa19_harness. Единственная разница с template — preparation SHA. Файл942B, SHA256 `b427d313632d6c57cbe1316f8b8eea19ecd0b742c810b360fb9259406787a8f3`, Git blob `c5696569f2f23a927fea6aa53d1cda716b0ea34a`. Четыре input pins точны; max attempts1, retries0, только BROWSER-EMPTY-PAGE-01. До trigger отдельного опубликованного request ещё нет.

Оба существенных ограничения подтверждены по заново прочитанным байтам: (1) ChromeDriver raw log остаётся в собственном временном каталоге, наружу разрешена только прежняя безопасная проекция; (2) coordinator/worker запускаются с чистым окружением, внутри нового network namespace сlo и без внешних маршрутов. Неизменны webdriver/Chrome flags/версии/timeout50, собственная blank page, строгие owner/no-symlink/cleanup проверки и возврат output owner.

Следующий шаг root: опубликовать **только** этот один request как единственное добавление к подготовке, наблюдать один attempt и сверить terminal primary/manifest/cleanup. При новом сбое сохранить фактическую фазу и остановить эксперимент без повторов. Этот PASS — готовность проверенного пакета к уже разрешённой диагностике, не доказательство успешной сессии.

**Timeweb HOLD.**
