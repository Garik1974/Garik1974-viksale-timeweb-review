# QA74-7 · Направление 6 — связанный заказ, итог 003

**PASS выбранной сквозной цепочки: один native COD-заказ подтверждён в П55, П59 и SQL на одном неизменном кандидате.** Заказ **VS-261205-19058**, id **1**, статус **new**, оплата **on_receipt**. Выполнены 16 из 16 выбранных браузерных шагов. Полная комплектность приложения и допуск Timeweb этим результатом не закрываются.

## Закреплённое исполнение

| Параметр | Значение |
|---|---|
| Native application candidate | `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9` |
| Байты после выполнения | Все 141 файла совпали: 140 native и отдельно закреплённое synthetic media |
| Input commit | `8616adbafd9755bf0dbcf413636b2577f2330235` |
| Execution commit | `c60a20099bef46688df190f5f56f2f4d3a3b6f37` |
| Result commit | `9c1135d5dbb6211358ec243a162a8fc953e042ef` |
| Actions | [47571565958](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47571565958) |
| Первичка | [QA747-EXECUTOR-RESULT.json](../evidence/003/QA747-EXECUTOR-RESULT.json), 170296 байт |
| SHA-256 первички | `e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9` |
| Исполняемый browser helper | `9c1a60c95a2dd2135a556bf9d9554c7745f8555bbe71316533d66afd8359ce97` |
| Attachment | `3a73dec592dbf19d7112071230dad4113298e901796e6e67958424804c69116a` |
| Время МСК | **06.12.2026 00:31:01,124–00:34:40,216** |

Author browser SHA `5c7ee36f79a0a28fe8f03511aacc30ade9a4edb6e76ef717bad7d1b878b308f2` отличается от исполняемого только явным test-only backlog 128 у собственного CONNECT proxy. Все исполненные input pins и остальные test-only изменения перечислены в [INPUT-RECEIPT.json](../runs/003/INPUT-RECEIPT.json). Native application не менялось между 001, 002 и 003; browser scope и transport менялись явно и не выдаются за байтово одинаковое окружение.

Среда: свежая Windows VM 10.0.26100 и собственный WSL1; Windows Python 3.12.10, Chrome 158.0.8127.89, Playwright 1.65.3. PHP 8.3.6 CLI и CGI-FCGI, MySQL 8.0.46-0ubuntu0.24.04.5. PHP lint 47 файлов — PASS; pure dispatcher probe 14 случаев — PASS. Эта среда не является доказательством web-PHP конфигурации Timeweb.

## Цепочка одного заказа

| Native этап | Итог 003 | Фактическое подтверждение |
|---|---|---|
| Клиентская форма, локальный код, сессия | PASS | Native send/check 200; `/market/`, собственный me.auth=true; пустой новый browser context, без seeded session |
| Витрина после входа | PASS | VSL/VSS/root/main присутствуют; native home heading и feed grid; одна карточка, ноль skeleton-карточек |
| Добавление товара | PASS | Штатный toCart; SKU 32055, количество 1; ответ cart-set 200 и завершённый native feedback detail |
| Расчёт и оформление корзины | PASS | Quote 200; одна группа, qty1, total1599; `[data-co]` и одна видимая order-кнопка |
| Заказ с оплатой при получении | PASS | Native checkout 200; id1, VS-261205-19058; online payment не требуется |
| Подтверждение П55 | PASS | Native heading «Заказ оформлен», checkout-info 200, тот же номер |
| Список заказов П55 | PASS | Native orders 200; видимая карточка с тем же номером и статусом new |
| Пароль и собственный OTP сотрудника | PASS в явной тестовой политике | Раздельный новый browser context; native password→code→protected `/admin2/`; роль moderator и active pass |
| Раздел «Заказы» П59 | PASS | Native root и заголовок; реальный список после своего входа |
| Открытие того же заказа П59 | PASS | Native dash-shop order 200; тот же номер; new; «при получении» в карточке |
| SQL после цепочки | PASS | Тот же id/номер/status/pay; один order, одна item, один checkout, один зарезервированный товар |

16/16 — счётчик отдельных helper-шагов (формы, почтовые предусловия и проверки кодов считаются отдельно). Таблица группирует их для чтения. Точные timestamps, все шаги и три независимые проекции заказа находятся в [RESULT-003.json](RESULT-003.json).

Public quote: `n=1`, `items_full=1599`, `disc=0`, `promo=0`, `delivery=0`, `total=1599` рублей; корректный формат quote_id, служебных underscore-полей нет, COD доступен, stage=2. Сумма не подставлялась тестом: использован штатный native POST через приложение и finite dispatcher. Оформление выполнила штатная order-кнопка; скрытого API создания заказа нет.

В первичке нет browser script errors и gateway errors. SQLSTATE/vendor error labels отсутствуют. Все native bytes совпали после работы. Browser HTTP содержит 175 наблюдений без усечения; readiness trace также полон. Gateway rows усечены и не считаются полным HTTP журналом.

## Что изменило продолжение

В 001/002 harness после cart-set сразу открывал корзину. Native setQty ещё ожидал cart-count, затем ACT.toCart выполнял paintProd без проверки текущего маршрута. В 002 точная остановка — `box.innerHTML=...`, `/js/vs-shop.min.js:210:226`, когда data-co уже отсутствовал. При этом numeric quote был корректен. [NATIVE-CART-RACE.md](NATIVE-CART-RACE.md) сохраняет первичные наблюдения и source-supported причинную гипотезу.

003 перед переходом ждёт видимые результаты окончания native detail: ссылка «Перейти в корзину», `1 шт` в stepper и исчезнувшая toCart. Проверка URL учитывает штатный canonical redirect `/market/p/32055/` → `/market/p/qa32-32055/`. Native JS не исправлялся. Тестовый транспорт получил отдельно проверенные worker TLS handshake, передачу реального native Idempotency-Key и backlog 128; данные/ключи не инъецировались. Допуски по методам, UID и CSRF приложения сохранены.

Этот результат показывает работоспособность цепочки после завершения native UI-операции. Он не доказывает исправление гонки при быстром переходе и не устанавливает задним числом единственную причину старой остановки QA74-6. Дополнительного полного прогона для такого утверждения не выполнялось.

## Сохранённые запуски

| Запуск | Scope и время МСК | Сохранённый результат |
|---|---|---|
| 001 | Полная первая цепочка; 05.12 23:59:36,651 → 06.12 00:04:28,026 | 12 PASS / 5 BLOCKED; quote200, затем отсутствие order controls, заказов0; [RESULT-001.json](RESULT-001.json) |
| 002 | Только две сессии, quote/cart diagnostic и staff orders/styles; 06.12 00:15:17,965–00:18:45,686 | 11 PASS / 1 BLOCKED; numeric quote PASS, точный TypeError, без checkout; [RESULT-002.json](RESULT-002.json) |
| 003 | Необходимое продолжение до заказа; 06.12 00:31:01,124–00:34:40,216 | 16 PASS / 0 BLOCKED выбранной цепочки; одна запись сопоставлена в трёх представлениях |

Первички 001/002 не изменены и не повышены до PASS. Today был прочитан в 001 с native unavailable/null для отсутствующих источников; в 003 он не повторялся и не включён в текущие 16 шагов.

## Открытые ограничения

**Не все сетевые запросы успешны.** В полном browser trace 003 остались 404 на `/assets/auth-original/original-shell.css`, `/assets/auth-original/theme-button.js` и `GET /api/v7/shop/summary`. Первые два — известные пробелы auth оформления. Для третьего совместимый native handler присутствует, но finite dispatcher не включает маршрут; [SUMMARY-ROUTE-GAP.json](../quote/SUMMARY-ROUTE-GAP.json) содержит caller, SHA, контракт и узкий следующий шаг. Ошибка summary не помешала независимому чтению orders; полнота кабинета остаётся открытой. Измеренный кандидат после 003 не меняется.

П59 проверен при явной политике **native password + собственный login OTP**, moderator, active pass. Исходная owner/device challenge этим не закрыта: в её родной ветке код владельца заменяет собственный login OTP сотрудника; [device/REPORT.md](../device/REPORT.md) сохраняет отдельный результат. Native security code не изменён, права не расширены.

Desktop 1280×900 и mobile 390×844 снимки получены; измеренное горизонтальное переполнение документа равно 0. Для П55 дождались native home/feed: одна карточка, ноль skeleton; мобильный верхний crop не показывает всю карточку. Для П59 подтверждены core CSS и 18/18 stylesheets, но desktop PNG ещё показывает «Загружаем…», а mobile частично перекрыт полосой sidebar примерно 112 px. CSS readiness и нулевой overflow не доказывают завершение загрузки данных или установившийся мобильный layout. Сопоставление заказа выполнено позже в том же запуске через native API+DOM и SQL, а не по этим PNG. [RUNTIME-003-DIAGNOSIS.json](../appearance/RUNTIME-003-DIAGNOSIS.json) сохраняет эти пределы; полной визуальной/мобильной приёмки нет. **Принятая зелёная тема не подтверждена**: native accent `#A99FFF` и purple CTA остаются исходными. Visual reference и прочие asset gaps — в [appearance/REPORT.md](../appearance/REPORT.md). DOM/CSS для снимков не подменялись.

Проверен один synthetic товар и один COD заказ. Другие доставки, online payments, внешние провайдеры, смены статусов, отмены/возвраты, конкуренция и полный кабинет не проверялись повторно. **Timeweb HOLD сохраняется.**

## Локальная доставка и завершение среды

Оба native OTP доставлены только в закрытый FIFO-приёмник: auth_code1 и login_code1, protocol errors0, OTP только в RAM. Запросы вне списка получателей и purpose отклонялись до транспорта. Внешней почты0, реальных платежей0, Timeweb requests0; боевые данные и унаследованные credentials не использовались. Это доказательство закрытого PHP/browser маршрута, без заявления о host-wide kernel firewall.

Cleanup PASS: browser job завершён, собственные процессы остановлены, private tree/staging удалены, OTP RAM очищена, owned WSL удалён. Сохранены только разрешённые bounded отчёты и masked screenshots.
