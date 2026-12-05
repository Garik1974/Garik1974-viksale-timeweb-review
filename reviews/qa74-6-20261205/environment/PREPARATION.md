# QA74-6 — подготовка изолированного окружения

Срез подготовки: **05.12.2026 23:11 МСК**. Это описание закреплённой обвязки до исполнения. Результат фактической доставки, версии установленного PHP/MySQL и браузерные статусы следует брать из отдельного отчёта запуска. Подготовка сама по себе не подтверждает доставку или вход.

## Закреплённые источники

| Вход | Канонический источник | Контроль |
|---|---|---|
| P55/P59, полные 136 файлов | [QA74-5 SOURCE-PINS](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/091b28cd09cf3536104310331c02996f45da9808/reviews/qa74-5-20261205/shop/SOURCE-PINS.json); существующий [QA65 outer ZIP](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip), член `extras/p55-source-136.zip` | Outer SHA-256 `41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0`; inner `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7`; все 136 файлов перечислены в `FULL-SOURCE-PINS.json` |
| Принятые commerce DDL/fixture/runtime | [Закреплённый QA74-2 commerce ZIP](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-commerce-concurrency-input-002.zip) | SHA-256 `7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6`; из manifest берутся 27 SQL в исходном порядке; исходные 46 общих PHP/JS/CSS совпадают с full136 |
| Пять CREATE для native customer auth | [Закреплённый QA74-2 native ZIP](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-native-account-input.zip), член `ddl/schema.local.sql` | ZIP SHA-256 `b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1`; SQL SHA-256 `3b7684b52cf254142e6fa88dbcdaf92153e5af3ec4fda939e59246f364e9dc77`; точные блоки и хеши в `SQL-PROVENANCE.json` |
| Синтетическая fixture | `synthetic-fixture-supplement.sql` | SHA-256 `552d0e27e2795a93b94138c5212f17eed8ddb2097f5577a4d04bcc266b07fea1`; только одноразовая БД |

`SQL-PROVENANCE.json.source_path` — путь локальной извлечённой копии. Канонический источник этой копии — native ZIP и его член из таблицы выше. В новую исполняемую ZIP-обвязку исходные архивы и тела full136 не включаются. В частности, файл full136 с встроенными контактными данными повторно не публикуется.

## Ограничения fixture и маршрутов

Точная исходная migration для `users.email_verified_at` в разрешённых входах не найдена. Тестовая fixture явно добавляет `DATETIME NULL DEFAULT NULL`, поскольку закреплённый `VsPublicAuthAdapter.php` читает это поле, проверяет непустое значение для известного пользователя и при регистрации пишет UTC datetime. Это синтетическое дополнение схемы, а не утверждение о совместимости исходной migration или Timeweb. Совместимость целевой схемы остаётся **BLOCKED**.

Начальные каталоги сессий пусты. Обе учётные записи синтетические; пароль сотрудника, pepper и реквизиты одноразовой БД создаются в памяти/закрытых временных файлах и не входят в доказательства. Сотрудник — обычный moderator с native pass, без chief/setup обхода. SMS отключён fixture; owner/accountant адреса пусты. Настройки online payment отключены; заказ допускается только с оплатой при получении.

Товар имеет `vs_biz_products.id = listing_id = 32055`. Ни один из импортируемых SQL не создаёт строку variant/group для товара. Закреплённый `vssA_product()` заменяет id на main только при найденной variant mapping, поэтому адрес `/market/p/32055/?v=32055` соответствует fixture. Браузер должен пройти исходный UI; добавлять отсутствующие в native index `quote`, `checkout-info` или `cart-guest` запрещено. Отсутствие такого маршрута становится блокером сценария, не основанием для прямого вызова обработчика.

## Локальная почта до обоих браузерных сценариев

Тип транспорта — **LOCAL_FIFO_RECEIVER**, отдельная тестовая обвязка. Native вызовы `vseMailSend → vsMailSystem(kind=auth_code)` и `vsdCodeSend → vsdMailSystem → vsMailSystem(kind=login_code)` сохраняются. Перехват transport-функции осуществляется через native `function_exists` guard, приложение не меняется. Тип доставки не является SMTP-проверкой.

До выдачи READY выполняется CGI preflight для обеих purpose. Требуются одновременно:

1. PHP SAPI `cgi-fcgi`, фактическая версия и нужные модули; фиксируется реальная версия запуска, а не версия из CLI другого стенда.
2. `mail`, `mb_send_mail`, socket/stream socket, cURL и функции внешних процессов отсутствуют среди вызываемых функций; URL fopen/include выключены, sendmail path `/bin/false`. Эти же ограничения действуют в каждом запросе приложения.
3. Два точных синтетических получателя разделены по purpose. Внешний, неразрешённый и получатель другой purpose отвергаются до транспортной записи. Счётчики receiver до и после preflight равны нулю.
4. Для каждого CGI создаются две локальные FIFO 0600 в отдельном каталоге 0700. Python открывает их заранее. PHP проверяет точный путь, владельца, тип FIFO, права и inode; `open_basedir` ограничен частным каталогом runtime и обвязкой. Чтение/запись неблокирующие с ограничением времени и размера.
5. Receiver не содержит TCP/SMTP/DNS клиента, пересылки или durable spool. Содержимое проходит через буферы pipe/RAM; код хранится в RAM до единственного запроса браузера. Прочие отправители, включая неподтверждённый notification вызов, отвергаются native call-chain guard.

Ранний вариант с `php://fd` исключён до запуска: [официальный PHP 8.3.6 `php_fopen_wrapper.c`](https://github.com/php/php-src/blob/php-8.3.6/ext/standard/php_fopen_wrapper.c), blob `8926485025a3bbf49ba6e6a60ba3369b47717ef1`, допускает fd-wrapper только для CLI. FIFO не требует включать общий сетевой транспорт в web-CGI.

Граница доказательства — capabilities веб-PHP, закрытый receiver и браузерный loopback proxy. Утверждение о host-wide kernel firewall не делается. Непрохождение preflight запрещает запуск обеих почтовых веток.

## Выходы и публикация

`ATTACHMENT-FILES.json` содержит точный allowlist из девяти файлов новой environment-обвязки и их SHA-256. `private-source/` в него не входит. В доказательства выдаются только статусы, версии, хеши, имена native функций/файлов, количество писем по purpose и проекция синтетического заказа. Коды, пароль, содержимое писем, cookies, заголовки авторизации, значения конфигов и сырые сессии не экспортируются.

CLI: `python3 -I /opt/viksale-qa746/environment/linux_flow.py --package-root /opt/viksale-qa746 --commerce-archive /opt/viksale-qa746/archives/commerce.zip --qa65-archive /opt/viksale-qa746/archives/qa65.zip`.

Timeweb и действующие сайты этим окружением не используются. Допуск Timeweb остаётся **HOLD**. Локальная подготовка ограничилась чтением закреплённых архивов, созданием тестовой обвязки и AST-проверкой Python; исполняемый прогон передан основному агенту для согласованной одноразовой песочницы.
