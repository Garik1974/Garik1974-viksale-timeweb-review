> Подготовительное исследование отдельного P55-компонента. Исторический QA72 native Shop entry относился к другому тестовому корню. Текущая source-ветка целевой площадки уточнена позднее: [окончательный отчёт](../web-bindings/QA74-WEB-BINDINGS-REPORT.md), [первичка V2](../web-bindings/QA74-LIVE-TARGET-SHOP-ROUTE-V2.json).

# QA74 — source-only карта bootstrap магазина

**Вывод: источник P55 подтверждён; его связь с действующим native `/shop/` остаётся BLOCKED.** Статическое подключение через `private/vs.env` возможно описать точно, но его нельзя выдавать за установленную web-PHP identity магазина.

## Закреплённые источники

- QA65 отдельный компонент P55/P59: 136 файлов, `active_shop_compatibility=UNCONFIRMED`. Его README прямо отделяет эту сборку от существовавшего дерева `shop/index.php`, `shop/lib`, `shop/templates`. Извлечённые без изменения первички: [README](QA65-P55-P59-README.md), [assembly receipt](QA65-P55-P59-NATIVE-PINNED-ASSEMBLY.json).
- P55 `public_html/bootstrap.php`: 11 381 байт, SHA256 `bd2e682af2a5d2f3923d5d9a2d6b72b39fadf4e50852eeb18b301ee5306b3ea3`. Байты одинаковы в QA65 component ZIP, QA72 manifest и QA73 isolated fixture. Это source pin, не новое измерение установленного файла Timeweb.
- QA72 live `public_html/shop/index.php`: 16 843 байта, SHA256 `c86248e3213d05a677b740669913911c77478013d09eedf8810871ec01ccf5db`, совпадал с QA63. Сохранена literal ссылка на `config/shop.php`; исходного текста этого entrypoint в проверенных локальных source-комплектах нет. Literal ссылка сама по себе не доказывает исполненный require.
- Свежий QA74 Stage A, 19:04:32 МСК: точный `config/shop.php` отсутствует; native DB binding и исполнение web-PHP этим чтением не установлены.
- Native Board/admin59 fixture содержит другой bootstrap: pin `www/bootstrap.php` = `1527010ffbff84c211bdcd395ba862bcfbaa5d2771f8fc60737c47be3b840aa0`; там `db()` делегирует `vsdLocalConnect()`. Совпадение имени файла между деревьями не означает одну фабрику.

Полный source pin map и пути первичек: [QA74-SHOP-BOOTSTRAP-SOURCE-MAP.json](QA74-SHOP-BOOTSTRAP-SOURCE-MAP.json).

## Точная цепочка P55 и разрешение env

`api/v7/shop.php` подключает `_shop_lib.php`; библиотека подключает `_lk_common.php` и `_biz_lib.php`. `_lk_common.php` выбирает bootstrap через `$_SERVER['DOCUMENT_ROOT']`, а `_biz_lib.php` выполняет запросы через глобальный `db()`. P55 bootstrap определяет `db()` лишь при отсутствии такой функции.

Env loader выбирает ровно один файл: truthy `getenv('VS_PRIVATE_DIR')` + `/vs.env`; иначе существующий `public_html/private/vs.env`; иначе `private/vs.env` относительно подтверждённого тестового корня. Для узкого наблюдателя допустимый candidate-набор состоит только из этих двух относительных путей. Произвольный override не расширяет границы чтения: путь за пределами корня, symlink/ownership mismatch или неустановленный дополнительный путь означает BLOCKED.

Парсер делает `trim` всей строки, пропускает пустую строку, строку с первым символом `#` и строку без `=`. Делит по первому `=`; отдельно key/value не trim, кавычки не снимает, переменные и inline-комментарии не интерпретирует. Импорт выполняется только при `getenv(key) === false`. Уже существующее пустое значение не перезаписывается; для изначально отсутствующего ключа первая дублирующая строка побеждает. Значение `VS_PRIVATE_DIR`, импортированное из выбранного файла, не меняет уже сделанный выбор этого файла.

Для host/port/name/user/password `db()` выбирает truthy `VS_DB_*`, затем truthy `DB_*`, затем source default; charset — truthy `VS_DB_CHARSET`, затем `utf8mb4`. Defaults host=`localhost`, port=`3306`, name/user/password пустые. Используется семантика PHP `?:`, поэтому пустая строка и строка `0` дают fallback. Это отличается от правила импорта «строго отсутствует».

## Граница безопасного использования

Файловая конфигурация не показывает значения и приоритет env реального web-PHP. Его `DOCUMENT_ROOT`, `VS_PRIVATE_DIR`, inherited `VS_DB_*`/`DB_*` и preexisting `db()` могут отличаться от SSH/CLI. Исполнять bootstrap ради metadata нельзя: он поднимает сессию, может читать feature flags и условно писать dashboard activity. Для source-only анализа он только читается.

Даже успешный direct PDO, созданный из статически разрешённого файла, следует обозначать `FILE_CONFIG_CANDIDATE` до подтверждения actual native web factory и её override precedence. Точный недостающий факт — свежая привязка маршрута/entrypoint `/shop/` к конкретной фабрике и фактическому web-PHP окружению. Минимальное продолжение — существующие read-only source/routing/environment metadata; новые настройки, установка или исполнение приложения этим анализом не подразумеваются.

В этой помощи выполнены только локальные чтения и сохранение source map. PHP, приложение, SQL, Timeweb и БД не исполнялись и не вызывались; значения конфигурации не читались и не выводились.
