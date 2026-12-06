# QA74-17 — ADSRC-01: BLOCKED до прикладного сценария

**Выполнена одна попытка, run 47613284132 / attempt 1. Итог первичной проверки — BLOCKED, exit 2.** Подготовка изолированной схемы прошла, затем инициализация первого клиентского браузера завершилась `TimeoutError`. До входа, публикации объявления, регистрации источника и SQL/API/DOM П59 выполнение не дошло. Повторных запусков нет. [Первичный результат](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-EXECUTION.json).

## Привязка результата

| Поле | Подтверждённое значение |
|---|---|
| Run / attempt | [47613284132 / 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47613284132) |
| Workflow / job | `442684915` / `145967622080` |
| Actions | 06.12.2026, 08:29:03–08:30:27 МСК |
| Измеренное окно координатора | **08:29:21.716556–08:30:20.735295 МСК**, 59.018739 секунды; 05:29:21.716556–05:30:20.735295 UTC |
| Подготовительный коммит | `deb57e9d3f1506446f93e24454520a903b705f45` |
| Коммит исполнения | `bd2965e9009e79192bbe2863d47a20a228ecf404` |
| Коммит первичных результатов | `2d391a367e331149f18fb9677e4abf989e967465` |
| Базовый кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| Эталон восьми оригиналов | `Garik1974/COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Входной ZIP | 294134 байта; SHA256 `2f8f816257efc366235a4d33e62401f6b7a6f6ae402c76af7ab39ec30eb9bf82` |

Подготовительный коммит не вызвал workflow. Коммит исполнения добавил ровно один request; для него подтверждён ровно один run, attempt 1. GitHub Actions завершился `failure`; прикладная классификация в первичках — `BLOCKED`, а не измеренный функциональный FAIL. [Независимая сверка подготовки](independent/REMOTE-PREPARATION-VERIFICATION.json), [сверка результата](independent/POSTRUN-REVIEW.json), [ограниченный фрагмент job log](JOB-LOG-EXTRACT.json).

## Что подтверждено и что не достигнуто

| Участок | Фактический результат |
|---|---|
| Установленные компоненты и образ | PASS: Ubuntu 24.04, image `20261129.29.1`; Python 3.12.3, PHP CLI/CGI 8.3.6, MySQL 8.0.46, Chrome/ChromeDriver 158.0.8127.88, OpenSSL 3.0.13. Все pins совпали с ранее использованной средой. |
| Изоляция | PASS: новый namespace, единственный интерфейс `lo`, внешних/default routes нет; новый private MySQL datadir и отдельная синтетическая БД. |
| Сборка схемы | PASS: восемь новых таблиц, исполнены шесть закреплённых SQL файлов и подготовлен правовой reference. |
| Фактические метаданные | PASS: 89 записей о колонках и 33 позиции индексов совпали с контрактом. Проверены типы, nullable/default/extra, имена, уникальность и состав индексов. Финальная сверка и fingerprints также совпали. |
| Начальное состояние событий | `ads`, drafts, listing_ext, source rows и publication consents — 0 до сценария. |
| Роли и настройки | PASS: customer 32002 — ordinary user/private; staff 32003 — moderator. Before/after fingerprints ролей, настроек и схемы равны. |
| Web-CGI и закрытый почтовый приёмник | PASS. Нативных OTP-доставок customer/staff — 0/0. Внешней доставки нет. |
| Инициализация customer Browser | **BLOCKED / TimeoutError**. |
| Вход, native schema GET, draft POST, publish POST, Today | **Не достигнуты**. Прикладных запросов gateway — 0. |
| Выполнение штатного `vsdAdSource`, SQL/API/DOM и снимки | **Не измерены**. `ADSRC-NATIVE-RESULT.json` и PNG не создавались. |

Основание — [capabilities primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-NO-INSTALL-CAPABILITIES.json) и [worker primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json). Проверка бинарных версий не является доказательством успешно созданной браузерной сессии.

Единственный CGI trace — `/__qa746_preflight.php`, внутренний подготовительный запрос. Его нельзя засчитать как публикацию или обращение к П59. Финальные SQL-счётчики ADSRC-событий отдельно не опубликованы; начальные нули и отсутствие прикладных запросов не выдаются за новую SQL-выборку после остановки. Пройденная сборка схемы не доказывает ещё не выполненный маршрут чтения и записи приложения. [Независимая сверка схемы](independent/SCHEMA-POSTRUN-VERIFICATION.json).

`feature.dash.sus_min` остался отсутствующим. По неизменному исходнику `feature()` возвращает `false`, которое Today приводит к `0`; числовой порог 5 в фикстуру не подставлялся. Отдельный Problems сохраняет явный порог 6. Сам native Today в этой попытке не выполнялся. [Контракт](schema/SCHEMA-CONTRACT.json), [карта маршрута](harness/SOURCE-MAP.json).

## Подтверждённая причина остановки

Worker сохранил:

```json
{
  "reason": "BOUNDED_SCENARIO_FAILURE",
  "error_type": "TimeoutError",
  "browser_initialization_failures": [
    {"actor": "customer", "cleanup_confirmed": true}
  ],
  "browser_receipts": []
}
```

Исключение возникло внутри `Browser(...)` до возврата конструктора и до customer login. Координатор не исчерпал свой общий лимит: `timed_out=false`, процесс вернул exit 2. [Первички](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/tree/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132).

**Точная WebDriver-команда и первопричина тайм-аута не записаны.** Неизменный `webdriver.py` после проверки driver readiness выполняет `POST /session`, затем CDP-настройку через HTTP с timeout 50 секунд. Журнал ChromeDriver отключён и направлен в `/dev/null`. Поэтому имеющиеся данные не позволяют выбрать конкретную команду или утверждать, что Chrome вообще не стартовал. Это граница сохранённых доказательств, не диагноз приложения. [Независимая сверка маршрута и остановки](independent/ROUTES-POSTRUN-VERIFICATION.json).

Минимальный следующий вход — безопасная фазовая квитанция инициализации WebDriver: создание session либо название конкретной CDP-операции, длительность и разрешённые сведения о состоянии принадлежащего тесту процесса. Такие сведения нужно получать в тестовой обвязке с сохранением приватности, native guards и фильтров. В QA74-17 новый запуск для их получения не выполнялся.

## Сохранность пакета и границы данных

После остановки подтверждены **150/150 точных runtime-файлов**: 141 базовый native файл, восемь неизменённых оригиналов и одна прежняя синтетическая media fixture. Все 41 payload member входного ZIP также сохранились. Базовое дерево — `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`; расширенное дерево 149 native-файлов — `c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9`. Исходники кандидата не редактировались. Восемь добавлений относятся к отдельному изолированному пакету; они не объявляются содержимым исходного коммита кандидата. [Frozen package](preparation/FROZEN-PACKAGE.json), [worker primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json).

Исторический `CREATE ads` и предлагаемые test-only контракты справочников имеют отдельные источники и отметки в [схеме](schema/README.md). Полной production-совместимости этот результат не устанавливает. Точный самостоятельный текст прежнего чат-отчёта QA74-15 недоступен; его наличие не выдумывается. В пакет включены восстановленные закреплённые исходники/DDL и явно обозначенные синтетические допущения.

Операционные записи вымышленные. Канонический правовой текст редакции `2026-10-10` сохранён как **ORIGINAL_STATIC_LEGAL_REFERENCE**, 7288 байт, SHA256 `9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25`. Он содержит исходные статические реквизиты, поэтому все исходные константы вымышленными не называются. Reference использован из закрытого входа вне webroot; тело и реквизиты не экспортированы в результаты или SQL файлы. [Контракт приватности](schema/INPUT-PRIVACY-CONTRACT.json).

## Очистка и первичные доказательства

**Очистка подтверждена.** Native процессы остановлены, private tree с временной БД и профилем, staging и package удалены, OTP RAM очищена. Очистка ресурсов неудавшейся инициализации браузера подтверждена. На обоих уровнях namespace: residual, forced_kill и remaining — **0**; аварийное удаление оставшихся private roots не потребовалось. [Квитанция очистки, выведенная из неизменных первичек](QA7417-CLEANUP-RECEIPT.json).

Независимо проверены пять файлов, перечисленных publisher manifest: **41198 байт**, все SHA256 совпали. Output audit — PASS; в `adsrc/` сохранён только worker JSON. Снимков нет. Дополнительно GitHub сохранил artifact **15972565549**, 12970 байт, digest `954280dbdc22fad348cb605481bf3325c6e4c64f6b143b82700f9638c6215fcd`. [PERSISTENCE_MANIFEST.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/PERSISTENCE_MANIFEST.json).

| Первичка | SHA256 |
|---|---|
| `QA7417-EXECUTION.json` | `4bf69e9c8c2fe5c68ede1904bd423a81c31f2fd0dd143c54cbce25cc3cc64c20` |
| `adsrc/QA7417-ADSRC.json` | `17373e700611c9662de49a4ba09e53c6dcc9c1d5362f65d0d2a28d9b11ffaba3` |
| `QA7417-NO-INSTALL-CAPABILITIES.json` | `7d726bc8fda1c21eb90e5faf77fc520a7dbd39154fe82974fa3db784c6001adb` |

Машиночитаемый итог координатора — [QA7417-RESULT.json](QA7417-RESULT.json). Независимые сверки схемы, маршрута и артефактов сохранены рядом в `independent/`; их положительный статус означает сверку **BLOCKED**, а не PASS ADSRC.

**ACT-01 не повторялся:** принятие QA74-12 сохранено, исходный QA74-11 BLOCKED не переписан. **GROWTH-01 остаётся открытым**; подтверждённые входы и прежняя модульная первичка сохранены в [GROWTH-READONLY.json](GROWTH-READONLY.json), новый сценарий не запускался. **Timeweb — HOLD**. Обращений к Timeweb, изменений действующих БД, основного домена, платежей, внешней доставки и установок ПО — 0.
