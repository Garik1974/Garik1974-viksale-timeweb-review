# QA74-18 — направление 1: доказанная граница QA74-17

Проверка чтением завершена **06.12.2026 09:38 МСК**. В данной подзадаче нет нового браузерного запуска, SQL или записи GitHub/Timeweb. Владелец следующего шага — root: независимое ревью и один разрешённый диагностический workflow. **Статическая готовность пакета PASS; состояние фактической браузерной диагностики OPEN до её первичного результата. Timeweb HOLD.**

## Опорные версии

| Объект | Закрепление |
|---|---|
| Кандидат приложения | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` — не загружается и не изменяется диагностикой |
| COPY-VikSale | `00d76fdd0c078e675ad673cdfffe02339e819c48` — не загружается диагностикой |
| QA74-17 execution checkout | `bd2965e9009e79192bbe2863d47a20a228ecf404` |
| QA74-17 result revision | `2d391a367e331149f18fb9677e4abf989e967465` |
| QA74-17 итоговая сводка | `29be55d76bd8f7ee756483194b1b7047f17d1522` |
| QA74-17 run | `47613284132`, attempt `1` |
| Исходная обвязка webdriver.py | SHA-256 `4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d` |

## Что подтверждено

Первичный coordinator имеет статус **BLOCKED**, exit `2`, `timed_out=false`. Его наблюдение длилось **08:29:21.716556–08:30:20.735295 МСК**, worker — **08:29:22.153811–08:30:20.702474 МСК**. Это штатно записанный результат worker, а не срабатывание 480-секундного общего ограничителя.

Первичный worker сохранил `reason=BOUNDED_SCENARIO_FAILURE`, `error_type=TimeoutError`, `browser_initialization_failures=[{actor: customer, cleanup_confirmed: true}]`, `browser_receipts=[]`. Подготовка одноразовой схемы и CGI закончилась; product requests, OTP, вход, draft/publish и П59 не начинались. CGI-preflight был служебной собственной проверкой среды, не ADSRC-публикацией. Cleanup worker и namespace подтверждены: остаточных процессов, принудительно убитых процессов и оставшихся собственных временных путей — 0.

Доказанная верхняя граница — **конструктор первого Browser customer, до возврата успешно созданного browser receipt и до первого штатного входа**. Исходный readiness-loop ловит ошибки raw и по истечении своей проверки выдаёт именованный `CHROMEDRIVER_START`. После readiness конструктор выполняет `POST /session`, затем пять CDP-команд; каждая использует исходный transport timeout `50` секунд. Необработанный `TimeoutError` совместим с любым из этих шести HTTP-вызовов. По старым артефактам нельзя выбрать один из них или утверждать, что Chrome не стартовал/сессия не создавалась.

Старый запуск выключал журнал драйвера: `--log-level=OFF --log-path=/dev/null`, stdout/stderr DEVNULL. Поэтому причины ChromeDriver/Chrome в сохранённых доказательствах нет. Гипотеза о длине пути или Unix socket **не доказана**; готовый diagnostic сохраняет прежнюю длину/вложенность TMPDIR/profile и только измеряет их. Если новый лог подтвердит конкретный дефект, отдельным следующим шагом можно менять только тестовую обвязку; в этом одном baseline-прогоне нет корректирующей попытки или fallback.

Исходный `Browser.close()` останавливает собственную process group и tunnel, сохраняет `cleanup_details`, но сам не удаляет `self.private`. Удаление делает внешний runtime/coordinator. Новый subclass сохраняет безопасную проекцию лога до и после остановки процесса, а координатор удаляет runtime. Исходные байты не изменены.

## Первичные доказательства

- [QA74-17 primary coordinator](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-EXECUTION.json), SHA-256 `4bf69e9c8c2fe5c68ede1904bd423a81c31f2fd0dd143c54cbce25cc3cc64c20`.
- [QA74-17 primary worker](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/adsrc/QA7417-ADSRC.json), SHA-256 `17373e700611c9662de49a4ba09e53c6dcc9c1d5362f65d0d2a28d9b11ffaba3`.
- [QA74-17 capabilities](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/2d391a367e331149f18fb9677e4abf989e967465/persistent-results/47613284132/QA7417-NO-INSTALL-CAPABILITIES.json), SHA-256 `7d726bc8fda1c21eb90e5faf77fc520a7dbd39154fe82974fa3db784c6001adb`.
- [QA74-17 input bundle с неизменённым webdriver.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/bd2965e9009e79192bbe2863d47a20a228ecf404/uploads/qa7417-checks-20261206-001/qa7417-input.zip), bundle SHA-256 `2f8f816257efc366235a4d33e62401f6b7a6f6ae402c76af7ab39ec30eb9bf82`.
- [QA74-17 итог](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/29be55d76bd8f7ee756483194b1b7047f17d1522/reviews/qa74-17-20261206/QA7417-RESULT.md).

Подготовленный diagnostic уточнит **фазу, версию, exit, время, безопасный сигнал драйвера и очистку**. Успех пустой страницы разрешает планировать отдельный ADSRC-запуск; он сам не доказывает фото, публикацию, атрибуцию или совпадение SQL/API/DOM П59. Исторический BLOCKED QA74-17 и принятый ACT-01 сохраняются.
