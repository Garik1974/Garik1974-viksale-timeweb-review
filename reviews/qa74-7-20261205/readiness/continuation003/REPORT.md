# QA74-7 · Продолжение 003 на прежнем кандидате

**Выполнена необходимая цепочка одного COD-заказа: 16/16 выбранных шагов PASS.** Native заказ VS-261205-19058, id1, new/on_receipt, совпал в П55, П59 и SQL. Frozen browser и первичные результаты 001/002 сохранены. Повтор прежних QA-наборов, Today, нагрузочных или конкурентных сценариев сюда не включён.

## Scope

16 ожидаемых шагов: два штатных входа в новые раздельные пустые browser contexts как обязательная предпосылка; готовность витрины; native добавление SKU 32055; quote; оплата при получении; native подтверждение; native заказ П55; раздел заказов П59; один номер и статус в обоих интерфейсах. Если клиентская цепочка остановится, независимый вход и экран сотрудника всё равно выполняются.

Native candidate SHA-256 остаётся `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9`. Native JavaScript, расчёт, права, маршруты и фикстура этим helper не меняются. Имя тестового origin остаётся `qa746-shop.example.test`; только собственный замкнутый транспорт и локальный приёмник.

## Изменения наблюдения

После ответа cart-set harness дожидается native feedback карточки: видимой ссылки в buy-блоке, количества 1 и исчезновения toCart. Этот source-supported барьер завершает асинхронный paintProd перед переходом в корзину; [диагноз](../../e2e/NATIVE-CART-RACE.md) отдельно сохраняет предел быстрого перехода в native приложении.

Public quote сохраняется сразу после проверки контракта, прежде чем ожидать кнопку order. Безопасный pageerror-классификатор 002 дополнен фиксированной категорией `NULL_PROPERTY_SET`; сырые сообщения, стеки, DOM-текст, контакты и токены не экспортируются.

Для П55 desktop/mobile screenshot требуется готовый native home heading и отрисованный grid из ответа home без skeleton-карточек. Для П59 capture и rendering разделены: отсутствие core vars или одного из 18 известных stylesheet с читаемыми правилами даёт rendering BLOCKED, при этом безопасный PNG всё равно сохраняется. Произвольного сна, инъекций DOM/CSS или изменения темы нет. Зелёная тема и соответствие отсутствующему visual reference не объявляются доказанными.

## Проверка подготовки

`py_compile` и AST-проверка 16 ожидаемых шагов — PASS. Исходные SHA browser 001/002 совпали. Подготовка helper сама по себе не считалась PASS заказа. Runtime результат общего исполнителя приведён ниже; test-only transport дополнения отдельно закреплены в INPUT-RECEIPT.

## Исправления по независимой проверке до запуска

Проверка URL учитывает штатный 301: после goto сохраняется фактический canonical URL, проверяются собственный origin и native grammar/id товара. После native feedback URL сравнивается с этим сохранённым адресом, а не с исходным `/market/p/32055/`. Для П59 string `wait_for_function` исключён: read-only `page.evaluate` опрашивает stylesheet состояние с монотонным пределом 8 секунд и шагом до 100 мс. Ошибка evaluation получает явную безопасную категорию, не скрывается; CSP не меняется.


## Исполнение

Actions [47571565958](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47571565958), execution `c60a20099bef46688df190f5f56f2f4d3a3b6f37`; input `8616adbafd9755bf0dbcf413636b2577f2330235`; result commit `9c1135d5dbb6211358ec243a162a8fc953e042ef`. Первичка SHA-256 `e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9`, время **06.12.2026 00:31:01,124–00:34:40,216 МСК**. Все 141 native+fixture pins совпали после работы; JS errors0, gateway errors0, cleanup PASS.

Author файл в этой папке: SHA `5c7ee36f79a0a28fe8f03511aacc30ade9a4edb6e76ef717bad7d1b878b308f2`, 59028 bytes. Исполняемая копия: SHA `9c1a60c95a2dd2135a556bf9d9554c7745f8555bbe71316533d66afd8359ce97`, 59057 bytes; единственное добавление в browser — `Tunnel.request_queue_size = 128`. Environment получил отдельный test-only transport delta; [INPUT-RECEIPT](../../runs/003/INPUT-RECEIPT.json) фиксирует все байты.

[RESULT-003](../../e2e/RESULT-003.json) и [отчёт](../../e2e/REPORT.md) содержат полный выбранный контракт, два native входа, numeric quote и три представления одного заказа. Все175 HTTP не объявляются успешными: известные auth resources и новый [P55 summary404](../../quote/SUMMARY-ROUTE-GAP.json) остаются открытыми. Fast-navigation native race, исходный owner-device challenge, принятая зелёная тема и Timeweb допуск не закрываются успешным COD сценарием.


Предел screenshot-поля `rendering_status`: helper проверяет видимый root и CSS readiness, не окончание загрузки таблицы или mobile transition. П59 desktop PNG сохраняет «Загружаем…»; mobile частично перекрыт sidebar. Полная visual/mobile приёмка остаётся BLOCKED по [appearance diagnosis](../../appearance/RUNTIME-003-DIAGNOSIS.json). Native order comparison выполнен после этих кадров и доказан API+DOM/SQL. В исходной owner/device ветке owner OTP заменяет собственный OTP сотрудника; текущая explicit own-OTP политика не считается её прохождением.
