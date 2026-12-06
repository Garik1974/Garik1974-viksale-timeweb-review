# QA74-12 — ACT-01: фиксация снимков закрыта

**Итог: PASS в изолированной синтетической среде.** Выполнен один штатный ACT-прогон; 12 из 12 шагов PASS. Подтверждено совпадение БД, API и DOM, сохранены шесть реальных обезличенных снимков трёх плиток. Первичный native-статус: `PASS_NATIVE_ACT_TO_P59_SYNTHETIC_ONLY`.

## Привязка прогона

| Поле | Подтверждённое значение |
|---|---|
| Run / attempt | [47595589351 / 1](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47595589351) |
| Время выполнения | 06.12.2026, 04:56:09.492876–04:56:32.516098 МСК; 01:56:09.492876–01:56:32.516098 UTC |
| Кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| SHA-256 дерева 141 native-файла | `b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71` |
| Коммит обвязки | `98bd928ea7fa2b67cf9e46b02998b86448074bfc` |
| Коммит исполнения | `3bb98914ff8271b7efd2b5c6df382d1adfb23034` |
| Коммит первичных результатов | `c3749d27758bce7a4e99c730b710dc6ee28d2b73` |
| Среда | GitHub Actions Ubuntu 24.04.5, image 20261129.29.1; PHP 8.3.6, MySQL 8.0.46, Python 3.12.3, Chrome/ChromeDriver 158.0.8127.88, Xvfb |
| Изоляция | Новый private MySQL datadir, отдельные синтетические данные, namespace только с lo и без внешних маршрутов |
| Установки / Timeweb / внешняя почта / реальные платежи | 0 / 0 / 0 / 0 |

## Что подтверждено

| Плитка | Ключ | БД = API = DOM |
|---|---|---:|
| Сейчас на сайте | online | 3 |
| Гостей без регистрации | guests | 2 |
| Зашли в кабинет | users_in_today | 1 |

В составе online также подтверждён один вошедший пользователь. До и после чтения SQL значения равны; исходные проверки SQL/API/DOM сохранены. Положительный вывод ограничен метриками online и users_in_today в этой фикстуре. Восемь других метрик остаются unavailable; прежний reg_today=ok не объявлен новым доказательством.

Фиксация дождалась трёх наблюдаемых стабильных кадров за 37,6 мс. Фиксированный sleep не использовался. Для каждой из шести фиксаций сохранены ключ, reference, состояния до/после, label/value/caption и полный rect. Все changed_fields пусты, mutation_count=0; исходный строгий допуск abs(delta)<0.25 CSS px сохранён, фактические изменения rect равны нулю.

Сохранены **6 PNG 175×133 — по два на каждую из трёх плиток**. Две пары, online и users_in_today, идентичны по байтам и пикселям. У пары guests различаются 10 из 23 275 пикселей: 22 RGB-канала на 1/255 по краям crop, alpha неизменен. Причина этой разницы не устанавливалась. Полное попиксельное равенство всех снимков не заявляется; оно не было исходным условием ACT. [Точная сверка PNG](independent-artifacts/PNG-PAIR-VERIFICATION.json).

Обвязка сохраняет точное изменившееся поле и безопасный PNG при повторении ошибки. Неожиданные строки скрываются; небезопасный или невалидный crop удерживается с явной причиной. Диагностический второй снимок не может превратить первую ошибку в PASS.

## Сохранность кандидата и предыдущего результата

Из 22 payload-файлов нового пакета изменён только browser_probe.py, остальные 21 совпадают побайтно. Workflow, dispatcher, coordinator, worker и publisher сохранены. SHA-256 пакета: `c62d15df2946817581a77565748d90e3437120a23bff70f533e674a4dfed8cf3`; обвязки: `29d3fbaacb5a4219d8a165818511764821fba7348472394cf6d5175ba5f32ff6`.

Кандидат сохранил все 141 native-файл; postcondition проверил 142 exact-файла, включая одну прежнюю синтетическую media-фикстуру. candidate_delta_files=0. Исторический флаг application_bytes_modified относится к сборке старого baseline из 136 файлов в закреплённый кандидат из 141; modified_relative_to_pinned_QA7410_candidate=false. Подробность разобрана по неизменным исходникам в независимой сверке.

Политики доступа, роли и feature fingerprints до/после равны и совпадают с QA74-11. Исходная проверка нового устройства владельца остаётся BLOCKED. Очистка БД, браузеров, private trees и namespace завершена; остаточных процессов и принудительных kill — 0.

[Старый QA74-11 — run 47589083488](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/32b96349b3347dbe5dbddfa05fefaa7f9a1af3ce/persistent-results/47589083488/QA7411-EXECUTION.json) сохранён как **BLOCKED / ACT_METRIC_CHANGED_DURING_CAPTURE**. Новый PASS не переписывает старое наблюдение и не устанавливает задним числом конкретное изменившееся поле.

## Открытые входы QA74-11

**ADSRC-01 — OPEN / BLOCKED.** Нужны принятый пакет публикации с конечным набором зависимостей и совместимая исходная схема для синтетической БД. В кандидате отсутствуют lib/listings/VsListingRuntime.php, api/v7/lk-addad.php, lib/listings/VsListingForm.php, lib/listings/VsListingPublish.php, api/v7/lk-addad-legacy-lib.php и api/v7/lk-location.php. Исходный post-commit вызов источника уже найден вне пакета кандидата; его повторная выдача не закрывает отсутствующую цепочку публикации.

**GROWTH-01 — OPEN / BLOCKED.** Сохранены входы: принятая связка template/meta/consent и POST /st, schema/feature/shared-private-spool receipts, полный набор cron-зависимостей и конфигурации, доказательство принятого исходными фильтрами браузерного события. Недостающие узлы: assets/js/vs-stat.min.js, public/st.php, lib/growth/Core.php, lib/growth/Stat.php, lib/growth/Social.php, lib/growth/Yandex.php, cron/_boot.php, cron/growth-stat.php. Требуются восемь исходных CREATE-блоков, флаги growth.stat/stat_collect/stat_time, общий закрытый spool и HMAC-контекст, след принятого события в spool и затем агрегатах. Фильтры не отключаются.

Обе цепочки в QA74-12 не запускались. Исходные required_inputs дословно перенесены в [машиночитаемый итог](QA7412-RESULT.json), рядом закреплена [копия исходного отчёта](QA7411-OPEN-INPUTS-SOURCE.json). **Timeweb — HOLD; обращений и записей нет.**

## Первичные артефакты и независимые сверки

- [QA7411-EXECUTION.json — общий исход и очистка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/QA7411-EXECUTION.json).
- [QA7411-ACT.json — штатный сценарий, БД/API/DOM и сохранность](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/act/QA7411-ACT.json).
- [ACT-NATIVE-RESULT.json — состояния до/после и capture diagnostics](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/act/ACT-NATIVE-RESULT.json).
- [Шесть оригинальных PNG и native-отчёты](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/tree/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/act).
- [PERSISTENCE_MANIFEST.json — 12 файлов, размеры и SHA-256](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/c3749d27758bce7a4e99c730b710dc6ee28d2b73/persistent-results/47595589351/PERSISTENCE_MANIFEST.json).
- [Независимая сверка кандидата, политик и одного запуска](independent-candidate/POSTRUN-VERIFICATION.md).
- [Независимая сверка итоговых артефактов и изображений](independent-artifacts/POSTRUN-REVIEW.md).
- [Сверка первичек координатором](ROOT-VERIFICATION.json).

Имена первичек QA7411 сохранены для совместимости прежней инфраструктуры. QA74-12 однозначно задаётся request, коммитом исполнения, run ID и task_id в native-отчёте.
