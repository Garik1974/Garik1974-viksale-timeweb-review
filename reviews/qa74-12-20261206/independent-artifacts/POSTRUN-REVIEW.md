# QA74-12 — независимая проверка результата

**Вердикт: PASS_NARROW_ACT_NATIVE_CAPTURE.** Единственный представленный runtime ACT-01 прошёл исходные проверки БД → API → нативные плитки П59 и сохраняет шесть безопасных снимков. Применённый capture patch не ослабил проверки значений, подписей или геометрии. Это приёмка узкой синтетической цепочки ACT.

## Идентификация

- Run **47595589351**, attempt **1**, GitHub Actions `completed / success`.
- Execution commit: `3bb98914ff8271b7efd2b5c6df382d1adfb23034`.
- Candidate: `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; дерево SHA256 `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71`.
- Immutable result commit: `c3749d27758bce7a4e99c730b710dc6ee28d2b73`.
- Выполнение: `2026-12-06T01:56:09.492876+00:00` — `2026-12-06T01:56:32.516098+00:00`; **06.12.2026, 04:56:09–04:56:32 МСК**.
- Среда: существующие Ubuntu24 image `20261129.29.1`, Python 3.12.3, PHP CLI/CGI 8.3.6, MySQL 8.0.46, Chrome/ChromeDriver 158.0.8127.88, headed Chrome в Xvfb; изолированный namespace только с loopback.
- Capture harness: 42 001 bytes, SHA256 `29d3fbaacb5a4219d8a165818511764821fba7348472394cf6d5175ba5f32ff6`.

[Первичный результат](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/QA7411-EXECUTION.json), [worker](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/act/QA7411-ACT.json), [нативный результат](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/act/ACT-NATIVE-RESULT.json), [Actions run](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47595589351).

## Независимость и целостность

Проверка включала чтение GitHub по immutable result commit, локальное чтение точных полученных файлов, расчёт Git blob SHA1 и SHA256, разбор PNG и визуальный просмотр оригиналов. Приложение, браузерный сценарий и workflow повторно не запускались; GitHub и Timeweb не изменялись.

**15/15 файлов** совпали с GitHub по размеру и Git blob SHA1. **12/12 опубликованных результатов** совпали с `PERSISTENCE_MANIFEST.json` по размеру и SHA256; всего **626 093 bytes**. Все шесть PNG совпали с receipts в native JSON. `act_native` и `act_result` в worker дословно равны отдельному native JSON. Первичный JSON и capability receipt согласованы по SHA256. Нет результатов, оставленных только в Actions artifact, или исключённых sensitive-файлов.

## Подтверждённое поведение

Все **12 worker steps PASS**, native status — `PASS_NATIVE_ACT_TO_P59_SYNTHETIC_ONLY`. SQL до/после неизменен: `total=3`, `guests=2`, `users=1`, `seen_today=1`, `seen_customer=1`, `seen_other=0`, московский день `2026-12-06`. Один штатный запрос интерфейса `GET /admin2/api/dash?action=today` вернул HTTP 200 и те же значения; тело 1 202 bytes, SHA256 `a5c45ade63a700ad4f685c60ea0beee830f640a1c975af20290078d343c562cd`.

| Ключ | Заголовок П59 | Значение | Подпись |
|---|---|---:|---|
| `online` | Сейчас на сайте | 3 | гостей 2 · вошедших 1 |
| `guests` | Гостей без регистрации | 2 | за последние 5 минут |
| `users_in_today` | Зашли в кабинет | 1 | зарегистрированные, сегодня |

Три наблюдения `requestAnimationFrame` подтвердили готовую геометрию за **37,6 ms**. Переходов геометрии 0, `failure_fields=[]`. В шести capture receipts все `changed_fields=[]`, label/value/caption/rect равны эталонной DOM-проекции; transient changes, viewport changes и mutations не обнаружены. Исходный строгий допуск **abs(delta) < 0,25 CSS px** сохранён. Каждый PNG — реальный CDP clip 175×133 внутри плитки с inset 2px, `captureBeyondViewport=false`; полная страница и синтетическая перерисовка не сохранялись.

Восемь метрик (`ads_today`, `ads_moder`, `orders_today`, `ads_by_hour`, `clicks`, `avg_time_sec`, `suspicious`, `problems`) остаются `unavailable`, числовые заглушки не появились.

## Снимки и повторяемость

Просмотрены четыре уникальных оригинала: online-before, обе guests и users_in_today-before. Два оставшихся файла побайтно идентичны просмотренным соответствующим before. Видны только ожидаемые заголовки, значения, подписи и оформление плиток; учётных данных, адресов, OTP и персональных данных нет. Все runtime privacy guards safe.

**Пара guests имеет небольшое реальное различие пикселей:** 10 из 23 275 пикселей, 22 RGB-канала, максимальная разница 1/255; alpha не изменён. Координаты: `(4,0)`, `(174,0)`, `(4,1)`, `(174,1)`, `(0,4)`, `(0,5)`, `(174,130)`, `(174,131)`, `(173,132)`, `(174,132)`. Различия относятся к периферии clip и находятся в IDAT; это не только разница метаданных или упаковки. Причина по этим артефактам не установлена. Пары online и users_in_today идентичны побайтно и по декодированным пикселям.

Полная пиксельная идентичность всех снимков **не заявляется**. Она не входила в исходный критерий SQL/API/DOM/rect и не заменяет его. Этот факт сохранён в `PNG-PAIR-VERIFICATION.json` вместе с точными координатами, каналами и PNG chunk hashes.

| Файл | Bytes | SHA256 |
|---|---:|---|
| `ACT-P59-guests-before.png` | 4978 | `41f8db692f4e602ce5690c6d4c8396433658af22f3f22f045b42bee534fa14af` |
| `ACT-P59-guests-after.png` | 4978 | `9af977300d2a3b4ebf77e6df988c1313074c365ea21208712bdd93d35ccb2d5d` |
| `ACT-P59-online-before.png` | 4477 | `1b2881852359332c4107271a3b058d74d89b2dd39c434a1b32ea4ea8b022f236` |
| `ACT-P59-online-after.png` | 4477 | `1b2881852359332c4107271a3b058d74d89b2dd39c434a1b32ea4ea8b022f236` |
| `ACT-P59-users_in_today-before.png` | 4676 | `0ba622374dc5f90035c1a76b7f68d30676dc0d952f5749504b01ac21daad070c` |
| `ACT-P59-users_in_today-after.png` | 4676 | `0ba622374dc5f90035c1a76b7f68d30676dc0d952f5749504b01ac21daad070c` |

## Сохранение ограничений

Candidate delta = 0. Все 142 файла runtime-дерева точны: **141 файл candidate + 1 неизменённая синтетическая media fixture**. Проверены 22 package members, после run они неизменны. Hashes staff policy, roles и feature policy до/после равны. Политика нового устройства остаётся `BLOCKED_UNCHANGED`; owner/device-policy acceptance не заявлена.

Установок, обращений Timeweb, внешних писем, реальных платежей и production data — 0. OTP принимался локальным FIFO receiver, без сетевого listener/relay; raw OTP не экспортирован. SQL probe writes, ручные source writes, session injection, прямые native function calls, probe fetch, UA overrides, fixed sleeps и очистка application cache отсутствуют. Commerce counts равны 0; полный заказ, concurrency, favicon, прежние helper variants и QA74-10 module suite не повторялись.

К teardown приложение завершило наблюдаемые запросы; pending customer/staff requests, PHP inflight и gateway errors — 0. Private tree/staging удалены, браузеры/процессы остановлены, OTP RAM очищена; namespace remnants — 0. Timeweb: **HOLD_UNCHANGED**.

## Границы заключения

Старый QA74-11 run **47589083488** при result commit `32b96349b3347dbe5dbddfa05fefaa7f9a1af3ce` сохраняет **BLOCKED / ACT_METRIC_CHANGED_DURING_CAPTURE**. Новый PASS — отдельное наблюдение; причину старого BLOCKED он не доказывает и старый результат не переписывает.

ADSRC-01 и GROWTH-01 в QA74-12 не запускались. Их прежние разрывы исходных цепочек и открытые входы сохраняются. Этот review не даёт приёмку всем метрикам, production, полной визуальной поверхности, новой политике устройства или полной цепочке заказа.

Полная машинная сверка: `POSTRUN-REVIEW.json`; remote readback: `POSTRUN-REMOTE-READBACK.json`; preexec strictness/privacy review: `PREEXEC-REVIEW.json`.
