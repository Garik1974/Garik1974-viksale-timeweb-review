# QA74-6 — фактические результаты окружения 002

Сверено **05.12.2026 23:29 МСК**, только чтением сохранённых доказательств и закреплённых исходников. Дополнительных прогонов не было; frozen inputs не изменены.

**Первичка:** [QA746-EXECUTOR-RESULT.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d6a2fb1996e5cbd5fbde71b1944361478b8d28d7/persistent-results/47564856531/tasks/qa746-shop-login-browser-20261205-002/artifacts/QA746-EXECUTOR-RESULT.json), SHA-256 `2ee2051c759be65faf434a06a9a10a98878fc4c74cc2192769b189496748db07`; [Actions 47564856531](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47564856531). Запуск: **05.12.2026 23:21:19–23:25:10 МСК**. Functional result и workflow остаются **BLOCKED / failure**, поскольку связанные сценарии не завершены.

Среда: новая Windows VM **10.0.26100** → owned fresh WSL1, PHP **8.3.6**, web SAPI **cgi-fcgi**, MySQL **8.0.46-0ubuntu0.24.04.5**, Chrome **158.0.8127.89**, Playwright **1.65.3**. Timeweb не использован.

| Условие | Фактическое наблюдение 002 | Результат и граница |
|---|---|---|
| Закрытая почта до обоих входов | CGI preflight обеих purpose в 23:24:16 МСК; адрес вне allowlist, адрес другой purpose и внешний домен отвергнуты; FIFO type/owner/perms и отключённые внешние transport capabilities подтверждены | **PASS**, только sandbox LOCAL_FIFO_RECEIVER |
| Доставка native кодов | Receiver `auth_code=1`, `login_code=1`, protocol errors 0; plaintext кодов и писем в отчёте нет | **PASS**, customer и ordinary-staff цепочки |
| Вход сотрудника | Password POST 200 → настоящий код → code POST 200 → защищённый `/admin2/` HTTP 200 и server observer `staff_authenticated=true`; затем native `/admin2/?s=shop_orders`, заголовок заказов и `dash-shop?action=orders` HTTP 200 | **PASS** для явного synthetic профиля `sec_dev_code=0`, `setup_mode=0`, moderator, active pass, password + собственный OTP. Default new-device профиль 001 не покрывается |
| Полнота фоновых API каркаса P59 | Три GET `/admin2/api/dash` завершились HTTP 500, `fatal_type=1` | **BLOCKED**; причина missing require установлена ниже. PASS входа/экрана заказов не означает готовность всего каркаса |
| Клиентская готовность после входа | Native check HTTP 200, native `/market/` HTTP 200, в обоих server trace `customer_authenticated=true`; затем ожидание браузером native `shop/me` истекло | **BLOCKED** для шага readiness 002. Native OTP не объявляется ошибочным; принятый PASS полной цепочки клиента 001 сохраняется в своей среде |
| Связанный заказ П55/П59 | Заказ отсутствует; fresh DB: orders/items/checkouts/reserved = 0/0/0/0 | **BLOCKED**. В 001 также подтверждён отсутствующий native quote route; синтетическая заготовка заказа его не заменяет |
| Исходники и очистка | Все 136 файлов после прогона совпали с pins; процессы остановлены, private tree и staging удалены, OTP RAM очищена | **PASS**, только owned sandbox |

## Точная недостающая зависимость `/admin2/api/dash`

Закреплённый `index.php` (SHA-256 `3c5bf4e7507b0663473fa7c6bbae3f634740cfdd5cb884b19dcda9e8c4f0b21a`) задаёт прямой маршрут `/admin2/api/dash` → `/api/v7/admin-dash.php` и выполняет `require` без проверки наличия. В full136 **нет `api/v7/admin-dash.php`**. Есть отдельный `admin-dash-shop.php`, который и обслужил список заказов. Missing require объясняет фактический PHP fatal до загрузки handler; общий JSON exception handler этого отсутствующего handler не выполняется.

Источник полного комплекта: [QA74-5 SOURCE-PINS](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/091b28cd09cf3536104310331c02996f45da9808/reviews/qa74-5-20261205/shop/SOURCE-PINS.json), [QA65 outer ZIP](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip), член `extras/p55-source-136.zip` SHA-256 `01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7`.

В разрешённом [QA73 native ZIP, закреплённом QA74-2](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/93449b4e27d460b40b1834c1d9051a5a61401bf5/reviews/qa74-2-20261205/candidate/inputs/qa73-native-account-input.zip) найден одноимённый член `app/public_html/api/v7/admin-dash.php`: **1524 байта**, SHA-256 `edbdca8278d6bf7f40ec6c6dad5bf2cc5ac3e144f8af5b648d0e8341c5db0417`. Его не подставляли: это вариант Доски, вызывающий `vsdGate($admin)` с одним аргументом, тогда как закреплённый P59 `VsDashAccess.php` требует также строковый scope. Кроме того, handler ищет команду через `users.role/is_active`, хотя в изолированном P59 сотрудники находятся в отдельной `admins`; для badges требуется отсутствующая в commerce fixture таблица `ads`. Поля `users.role/is_active` в commerce DDL существуют — проблема именно в соответствии модели сотрудников. Наличие файла в разрешённом архиве ещё не доказывает совместимость.

**Минимальный следующий шаг:** закрепить совместимый native P59 `api/v7/admin-dash.php` вместе с его зависимостями; сверить сигнатуры VsDashAccess и требуемую схему; затем проверить только изменённую ветку каркаса. Синтетическая заглушка или перенос несовместимого Board-handler не являются исправлением.

Пустые `safe_php_diagnostics.labels/sqlstates/vendor_numbers` в 002 означают, что узкий classifier не распознал сообщения. Он не классифицирует missing require. Наблюдавшиеся fatal/500 остаются в отчёте; отсутствие ошибок из пустого массива не следует.

## Клиентская readiness 002: установленная граница и гипотеза

Браузер остановился на ожидании `GET /api/v7/shop/me` через **25 секунд** после native code check. В 002 нет завершённого ответа `/js/vs-lk-core.min.js` в browser observations и нет такого запроса в gateway trace, при наличии `/js/vs-shop.min.js` HTTP 200. В 001 core и shop/me отвечали 200.

Исходник `vs-shop.min.js` сначала проверяет `window.VSL` и молча завершает работу, если его нет. `window.VSL` создаёт `js/vs-lk-core.min.js`, SHA-256 `d9429c3df11796991ba9006185144557c99ae9ef132a90fd59a2be06fca77848`. `templates/market.php` подключает core с `defer` **перед** shop; статический порядок зависимостей корректен. Shop SHA-256 `d10893b77bbbd8fd70d74b337add05e03c75f00e55d47226512df47f15bf5549`.

Неполная загрузка core и последующий ранний выход shop — **гипотеза, согласующаяся с фактами**, а не измеренная причина: моментные значения VSL/VSS/root и события `requestfailed` не сохранялись. Pageerror count 0 не доказывает успешную загрузку всех ресурсов.

**Минимальный следующий шаг:** при адресной проверке readiness сохранить только нормализованные события завершения/ошибки запроса core и булевы состояния VSL/VSS/root, а также безопасную категорию ошибки loopback transport. Не повторять весь набор ради случайного PASS и не заменять native bootstrap. Пройденную клиентскую цепочку 001 зачесть, raw BLOCKED readiness 002 оставить видимым.

**Итог:** обычный staff password + own OTP вход доказан в явном профиле sandbox. Связанный заказ и полная готовность приложения не доказаны. Timeweb **HOLD сохраняется**; установка, письма наружу, оплаты и обращения к действующим сайтам отсутствуют.
