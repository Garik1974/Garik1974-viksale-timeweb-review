# QA74-8/003 — итог узкого повтора П59

**PASS: 4/4 шага узкого сценария, без gateway и PHP ошибок.** Native Orders загружен до пустого состояния; desktop и responsive mobile сняты после завершения анимаций и стабилизации геометрии. Это приёмка указанного сценария, а не зелёной темы, точного визуального эталона или полного набора метрик.

## Среда и происхождение

| Поле | Закреплённое значение |
|---|---|
| Исполнение | `0c88e0b929276375ef79cabc36ffdfdc88fce84e` |
| Результат | `4ebf5cf5a66b35fcd1b5b60aab60883a215a827b` |
| Workflow run | `47577647072` |
| Время МСК | 06.12.2026 01:34:30–01:34:46 |
| Дерево приложения, то же что в 002 | `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3` |
| Probe SHA-256 | `d03efc0da722ef0b5c452b99be91ec6df41dacbb19d982fdb2344a8bb1d7fe24` |
| Bundle SHA-256 | `1dbe6958bae02c346c01fc55640a801005e927c509c93972162c328d0ed67255` |
| Chrome / ChromeDriver | `158.0.8127.88` / `158.0.8127.88` |
| Автоматизация | W3C WebDriver через Python standard library |
| Установки / Timeweb / внешняя почта / платежи | 0 / 0 / 0 / 0 |

Root выполнил сценарий на существующих компонентах disposable isolated GitHub VM. Chrome sandbox в этой VM отключён; это не доказательство host sandbox. Автор данного документа проверил сохранённую первичку и маскированные изображения, сам runtime не запускал.

Основная [первичка](../evidence/003/p59/QA748-SCENARIO.json) — 129 506 байт, SHA-256 `34e106576e00fc90c235ddf80c78631d5c24d39c0e40b7909850b1815aed98f1`. Отдельная [appearance квитанция](../evidence/003/p59/P59-SETTLED-APPEARANCE.json) — 53 231 байт, SHA-256 `ac8608cf04561b00d186990d32aac4953f96d9d68e66a642420ed7625ff92abd`. Оба JSON и обе PNG совпали с persistence manifest.

## Проверки и результат

| Шаг | Статус | Наблюдение |
|---|---|---|
| Штатная форма сотрудника | PASS | Чистый профиль, native форма, роль moderator |
| Пароль, собственный OTP, серверная сессия | PASS | Локальная доставка; прежняя явная тестовая политика; готовая сессия не подставлялась |
| Native Orders desktop/mobile | PASS | Loaded empty state, 18 CSS, fonts ready, завершение анимации, четыре стабильных кадра |
| Короткое native Today чтение | PASS | HTTP200; один `ok`, десять `unavailable`, числовые недоступные скаляры `null` |

Navigation receipt — `REUSE_EXACT_NATIVE_ORDERS_DOCUMENT`. Зафиксирован один GET `/admin2/`; дополнительного GET и очистки resource timeline нет. Все проверки готовности сохранены. Gateway: **66 запросов, errors=[]**. PHP fatal: 0. Browser JS errors: 0. WebDriver command errors: 0. Все 141 исходный файл сохранили точные байты; cleanup завершён.

## Готовое состояние экрана

В fresh базе заказов 0. Оба viewport показывают штатное пустое состояние (`row_count=0`, `empty_state=true`) без loader/error box. Это не проверка заполненных строк или нового сквозного заказа.

| Измерение | Desktop | Responsive mobile |
|---|---:|---:|
| Actual viewport | 1280×900 | 390×844 |
| CSS с завершённым response и читаемым CSSOM | 18/18 | 18/18 |
| Перекрытие sidebar/content | 0 px | 0 px |
| Document overflow X | 0 px | 0 px |
| Внутренний table overflow X | 22 px | 635 px |
| Стабильных кадров | 4 | 4 |
| Геометрия/readiness после screenshot | прежние | прежние |

Mobile имеет настоящие `transitionend` и finished promise; после 288.1 ms измерений sidebar находится в `left=-326.4/right=-6.4`, полностью вне viewport. Стандартная таблица имеет min-width 980 px и свой внутренний horizontal scroll. Viewport управляется desktop Chrome/mouse, физический телефон не проверялся.

Оба кадра просмотрены. [Desktop PNG](../evidence/003/p59/P59-settled-desktop.png), SHA-256 `80e125a48c5c58f7f496c976738530c7a14c1edfcfbf022f211d883be3231f76`; [mobile PNG](../evidence/003/p59/P59-settled-mobile.png), SHA-256 `12e4788255cf4663021a60b11973cfe4df27750e2fafedcdeb55b49ff240e431`. Розовые прямоугольники `#FF00FF` — privacy masks сохранённых изображений. Native palette сиреневая: `--acc:#A99FFF`, `--bg:#17172B`, CTA `#6C5CBC → #5D4DB2`.

## Сохранённые границы

Зелёная тема, принятый точный visual reference, два auth-ресурса и наблюдённые favicon gaps остаются открытыми. Today сохраняет десять недоступных native sources; их schema/producer/collector binding не создан. Исходная политика нового устройства не принята этим own-OTP сценарием.

Исторический 002 сохраняет общий BLOCKED и исходный `response-write / UNCLASSIFIED`. В 003 лишняя навигация устранена, а bounded transport diagnostics уточнены; ошибок не наблюдено. Это не позволяет восстановить точный незафиксированный TLS exception 002. Данные прежнего прогона не переписаны. Приложение/CSS этим направлением не изменено; дополнительных запусков не требуется.
