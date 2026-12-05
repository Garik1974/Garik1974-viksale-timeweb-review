# QA74-5 — Магазин: выбор реализации и границы доказательства

**Итог направления: BLOCKED. HOLD сохраняется.** Рекомендован закреплённый компонент **P55/P59** как функциональная основа отдельной тестовой установки. Его штатная HTTP-цепочка заказа и связь с админкой подтверждены в QA74-3; выбранная площадка и права БД этим результатом не подтверждаются. Это проект для решения владельца, установка не выполнялась.

Сверка: **2026-12-05T22:37:17.494120+03:00** (Москва). Среда этой работы — локальные неизменённые архивы и опубликованные первичные материалы. Новых HTTP-запросов к Timeweb, подключений к БД, запусков песочниц, браузера, PHP/SQL/JS, писем и платежей — **0**. [Машинные факты](FACTS.json), [проект реализации](IMPLEMENTATION-RECOMMENDATION.json).

## 1. Три контекста

| Контекст | Фактическое наблюдение и время | Результат и ближайший шаг |
|---|---|---|
| `viksale-review-cc131013.tw1.ru`, `/shop/` и `/market/` | QA74 source metadata от 05.12, 19:30:25 МСК: catch-all → reference entry → ExactReferenceReader → manifest.shop → статический HTML. Код P55 этим маршрутом не установлен. | **PASS** для карты статической витрины. Использовать как отдельный reference-контекст; транзакционный PASS сюда не переносить. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-TARGET-SHOP-ROUTE-V2.json). |
| `viksale-shop-review-cc131013.tw1.ru` | Отдельный vhost подтверждён actual href строки Sites 05.12, 22:12:35 МСК. Native source имеет `public_html/shop/index.php`, собственный `Db.php`, `config/db.local.php`, отдельные templates/assets. | **PASS** для panel/source-различения, **BLOCKED** для effective web binding и собственных прав. Не считать этот пакет принятым P55/P59. [Sites](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/SITES-READONLY.json), [источник](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-NATIVE-SHOP-SOURCE-REFERENCE.json). |
| Закреплённый компонент P55/P59 | Одноразовый QA743, 05.12, 21:51:21–21:51:52 МСК: 8/8 стадий, штатные index/API/admin, одна транзакционная сущность заказа и согласованный P59. | **PASS только для принятой native API-цепочки в песочнице**. Выбран для проекта; требуются явная target-карта, права и отдельный UI-комплект. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/shop/002/QA743-SHOP-RESULT.json). |

## 2. Рекомендация по внешнему виду и функциональности

Предлагается сохранить **согласованный комплект P55: templates/market.php + общий shell + CSS/JS магазина + assets админки P59**, а для следующего решения владельца привязать его к уже существующему отдельному тестовому Shop-vhost. Целевой root обозначается только как `SEPARATE_NATIVE_SHOP_TEST_ROOT`; document root — `public_html`, новый предлагаемый entry — `public_html/index.php`. Это **предлагаемая**, а не наблюдавшаяся на Timeweb привязка. Текущее содержимое этого корня — другой native Shop, поэтому потребуется полноценный before/rollback manifest.

Точные CSS-байты P55 показывают sticky header, панель каталога с левой колонкой 300 px, карточки в 2/3/4 колонках по ширине, домашнюю сетку в 5 колонок от 1200 px, адаптивную товарную страницу и галерею. Общий style задаёт фирменные фиолетовые CTA, theme boot содержит режимы dark/light; P59 использует общий набор переменных поверхностей, текста и акцента. Это аргумент за сохранение штатного визуального комплекта. [Новая безопасная source-проекция](APPEARANCE-SOURCE-OBSERVATION.json), [полный исходный манифест](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/QA742-P55-FULL-SOURCE-INPUT.json).

**Ограничение сравнения:** source inspection — PASS; совпадение отображения с текущей статической витриной и отдельным native Shop не принято. В проверенном локальном наборе нет скриншотов этих витрин. Для существующего native Shop доступны точные pins `home/header/layout/catalog/cart/checkout` и CSS из манифеста; их отрисованные страницы здесь не проверялись. Рекомендация основана на согласованности P55-источников и принятой связи с P59, а не на заявлении о превосходстве непроверенного интерфейса.

## 3. Штатные пути и доказанная связь с P59

| Путь | Назначение и доказательство |
|---|---|
| `POST /api/v7/shop/cart-set` | index → VsPublicBrowse → lk-pro-sitelink → shop.php; принят в QA743. |
| `POST /api/v7/shop/checkout` | Та же цепочка → vssCheckout; две независимые seeded-сессии одного синтетического покупателя, два реально перекрывавшихся CGI-процесса. |
| `GET /api/v7/shop/orders` | P55 возвращает SQL ID, номер и статус. |
| `GET /api/v7/admin/dash-shop?action=order&id=ORDER_NUMBER` | index → штатные staff/role guards → admin-dash-shop → VsDashShop. `id` означает **номер заказа**; сверка — P55.number = P59.id. |
| `/market/` | Штатный P55 storefront route по source-карте. Полный браузерный UI не принимался. |
| `/shop/<slug-or-slug-id>/` | Публичная витрина конкретного продавца; это не `/shop/` root. |
| `/account/purchases/` | Штатная страница покупок по исходникам, использующая P55. |

В принятом QA743: HTTP 200 и 409 `IN_PROGRESS` при одном ключе, один заказ, одна позиция, одна строка резерва на 2 единицы, статус `new` совпадает в P55/P59. Зафиксированное перекрытие CGI — 120.2105 ms. Оплата — `on_receipt`, provider отключён; внешняя доставка запрещена harness. PHP **8.3.6 CGI**, MySQL **8.0.46**. Исходные guards сохранены. [Результат](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/evidence/shop/002/QA743-SHOP-RESULT.json), [exact attachment](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/shop/input-002/COMPONENT-TO-WEBROOT.json).

Этот результат **не проверял вход по коду клиента/сотрудника P55/P59**: сессии и prerequisites были seeded. Принятая почта/вход Доски не становится доказательством для другого customer `lk-enter` / staff `admin-login` stack и `VsMailSystem`. Рабочий вывод передан направлениям PHP и координатору для почты/отката.

**P59 GET order пишет аудит** через `vsdLog(shop_order_view)`; этот адрес нельзя использовать как read-only пробу Timeweb. [Source-карта](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/commerce-map/QA742-COMMERCE-ROUTE-REPORT.md).

## 4. Что закреплено сейчас

Повторным чтением, без исполнения, проверены **136/136** файлов полного P55-компонента и совпадение **46/46** файлов принятого native webroot с ним. Ошибок hashes нет. [SOURCE-PINS.json](SOURCE-PINS.json) содержит каждый member, размер, SHA-256, immutable origin и предполагаемый относительный путь.

| Вход | SHA-256 | Источник |
|---|---|---|
| QA65 outer → `extras/p55-source-136.zip` | outer `41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0`; inner `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7` | [Разрешённый private origin](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip) |
| QA73 commerce application input 002 | `7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6` | QA742 commit `93449b4`, точная ссылка в SOURCE-PINS. |
| QA743 accepted Shop attachment 002 | `2bfd9108b1f56b49b5257bf784ec88c7bb2bb831a40b85184a186a5475399f68` | QA743 commit `e303f6c`; прежний test adapter исключён. |
| Safe frontend 11-file archive | `02314c0b7a190685267e2a0a94b0ae624314db4d48a54ec86b1ee69c37ab35bc` | [Манифест](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/QA742-P55-FRONTEND-INPUT.json); это 11 из 12 обязательных assets. |

`js/vs-suggest.min.js` доступен в разрешённом оригинальном member, SHA-256 `3915bfc555558b530cdc4e1f63fcc82642e809a9a62393cc9a36d3626db7bac4`; его контактные литералы не копировались. Для публичной тестовой витрины нужен явный безопасный вариант обращения с этим asset; синтетическая замена потребует собственного hash и принятия затронутого UI. Здесь замена не создавалась. [Прежняя проверенная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/e303f6cca0140c5903c2f95ac9d259ceca3c368d/reviews/qa74-3-20261205/candidate/shop/AUTHORIZED-FRONTEND-SOURCE.json).

## 5. Оставшиеся остановки и минимальные действия

| Условие | Статус / точная остановка | Минимальное действие и критерий |
|---|---|---|
| Target mapping | **BLOCKED:** выбор P55/P59 сейчас проект; фактический отдельный vhost содержит другой native Shop. | Зафиксировать owner-reviewed origin/root alias/entry/source bundle/политику root landing. `/market/` и seller `/shop/<slug>/` сохраняют штатную семантику. Никаких переключений сейчас. |
| Собственные права выбранной Shop-БД | **BLOCKED:** source/static сравнение, 05.12, 20:16:18 МСК, подтверждает отличия schema/principal от Доски; own grants и effective factory не наблюдались. `config/shop.php` не совпал с прежним эталонным pin, constructor alias не разрешён. | Из существующего разрешённого metadata-источника получить подтверждение тестового назначения выбранных schema/principal и обезличенную web→factory→identity карту. Затем только own-grant/roles/definer metadata подтверждённой тестовой учётки. Не подключаться к неизвестной схеме и не переносить Board wildcard. PASS требует явной ограниченной тестовой области. [Первичка](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json). |
| Полная UI-маршрутизация | **BLOCKED:** frontend вызывает `quote`, `checkout-info`, `cart-guest`, `/market/cart/`, `/market/done/<checkout_id>/`; finite router их не пропускает. | Подготовить отдельный узкий route-кандидат с методами/guards и hash; принять только затронутые UI-сценарии в согласованной синтетической песочнице. Blanket opening всех handlers не предлагается. Прежние 8/8 зачтены. |
| Web-PHP и закрытая доставка | **BLOCKED:** panel8.4/CLI8.4.28 не являются target CGI/worker доказательством; Shop OTP не был предметом 8/8. | Направления PHP/почты получают рабочий выбор; нужны точные target metadata и отдельная цепочка клиент/сотрудник до закрытого приёмника с запретом внешней отправки. |
| Полный before/after и откат | **BLOCKED:** исходные pins есть, финальный target after bundle с UI/route/privacy delta ещё не определён; before hashes и покрытие текущего native Shop не доказаны. | Направление применения/отката фиксирует текущие объекты, полное покрытие закрытой копией, хеши и критерии возврата. Не выдавать source archive за полный backup целевой среды. |
| Реальные письма/платежи | **N/A** для этой read-only работы. Это ограничение исполнения, не снятие обязательных условий готовности. | Оставить отключёнными. |

## 6. Передаваемый минимальный mapping freeze

[WORKING-DECISION.json](WORKING-DECISION.json) содержит ранний вывод для направлений 1/5/6; окончательный проект — [IMPLEMENTATION-RECOMMENDATION.json](IMPLEMENTATION-RECOMMENDATION.json). Требуются одновременно target alias, точные source members, finite URI/method map, собственная синтетическая схема, эффективные principal/rights, customer/staff session/mail binding, отключённые внешние интеграции и полный before/rollback.

**Новые доказательства этой ветки:** проверенные byte pins 136/136 и 46/46, безопасная source-проекция внешнего вида и точная рекомендация без смешения трёх реализаций. Они уточняют проект установки, но не закрывают target rights/runtime/mail/rollback. Итоговое решение остаётся **HOLD**. [Обязательные baseline gates](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/HOLD-REQUIRED-EVIDENCE.json).
