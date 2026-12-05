# QA74-6 — остановка 001 и отдельный профиль 002

Анализ завершён **05.12.2026 23:19 МСК**, без повторного исполнения приложения.

## Что подтверждено исполнением 001

Первичка: `qa74-6/evidence/001/QA746-EXECUTOR-RESULT.json`, SHA-256 `a9343f9fc5538cd16f7c6471c58403982aebe52ad4699881226528b665876fb1`; Actions run **47564008320**.

В fresh WSL1, PHP **8.3.6**, SAPI **cgi-fcgi**, MySQL **8.0.46-0ubuntu0.24.04.5** закрытая почтовая preflight прошла для обеих purpose. Браузер клиента получил настоящий native код через локальный receiver, завершил native check, открыл `/market/` с подтверждённым `shop/me.auth=true` и добавил синтетический товар 32055. Корзина остановилась на `POST /api/v7/shop/quote` HTTP **404**, `INDEX_ROUTE_NOT_FOUND`.

Независимый браузер сотрудника открыл штатную форму, затем `POST /admin2/api/login?action=password` завершился HTTP **500**. Native trace: `fatal_type=null`, сотрудник не авторизован, исходники совпадают с pins. Receiver: `auth_code=1`, `login_code=0`; события staff mail отсутствуют. Отсутствие PHP fatal не исключает исключение, обработанное штатным exception handler.

## Точный конфликт исходников и fixture

1. В `lib/dash/VsAdminGuard.php` default `sec_dev_code='1'`. Fixture 001 этот параметр не задаёт. Это отдельный штатный переключатель; уровень `recommended` его не отменяет.
2. У нового браузера отсутствует device cookie/доверенная запись. После пароля и проверки пропуска `admin-login.php` вызывает `vsagDeviceCodeNeeded()`.
3. До отправки почты `vsagDeviceCodeNeeded()` вызывает `vsagCodeStore(id, 'device', code)`.
4. Импортированный исходный `vs_dash_login_codes.scope` — `ENUM('admin','journal','accounting','login','confirm')`, без `device`.
5. `vsagCodeStore()` делает прямой PDO `execute()`. При строгом MySQL отклонение значения scope приводит к исключению; `_lk_common.php` превращает обработанное исключение в generic HTTP 500 `SERVER`.

Это **подтверждённое расхождение исходников/DDL и обоснованный вывод о причине 500**, но **не сохранённое измерение SQLSTATE ошибки 001**. Приватный PHP log был уничтожен вместе с runtime после успешной очистки. Утверждать, что SQLSTATE был измерен, нельзя.

Даже исправление scope само по себе не завершит default device chain: далее вызывается доставка нового устройства Владельцу, а owner recipient в 001 намеренно пустой. Эта цепочка отличается от отправки `login` кода на почту обычного сотрудника.

| Источник | SHA-256 |
|---|---|
| `api/v7/admin-login.php`, full136 | `95695ef6e8a4d90d06272e0ab812962d65b172a54ec68e398a9c5fb3673abb02` |
| `lib/dash/VsAdminGuard.php`, full136 | `117fa19e601dec6baa11cd6b8270ba008217dc2bf25d4d9b3dfa03ec5ad4cf6b` |
| `lib/dash/VsDashAccess.php`, full136 | `4ea9e43cf979426e64b31873b3dc0d35a45161e2c84b0982c2335e1543b11b18` |
| `api/v7/_lk_common.php`, full136 | `78ac37139fbe22f6cd71710d7811831b1bc0c39b1918e1783df9e1efecdb5b8e` |
| `inputs/ddl/qa58/vs_dash_login_codes.sql`, commerce ZIP | `14d6c99ccc37062223ac9b9ccb4953cacd379e9984769df87f1590cd102e021c` |

Канонические архивы и коммиты перечислены в [подготовке окружения](../environment/PREPARATION.md). Новая обвязка не публикует тела full136.

## Узкий профиль 002

В отдельной синтетической fixture выбран поддерживаемый native параметр **`sec_dev_code='0'`**. `VSAG_SWITCHES` разрешает значения `0` и `1`; native `vsagSwitchesSave` проверяет этот перечень, `vsagLevel()['dev_code']` читает параметр. Приложение и guard-функции остаются неизменными.

Это проверка конкретной штатной политики **пароль + собственный login OTP сотрудника**. Сохраняются `setup_mode=0`, обычная роль moderator, активный пропуск, уровень recommended, пустые исходные сессии, обязательный пароль и обязательный OTP. Никакие device/trust/session записи не создаются для обхода входа. Схема ENUM не меняется. Default new-device сценарий 001 сохраняет **BLOCKED** и не покрывается возможным PASS 002.

Для запуска подготовлена `environment-002/`; имена в ZIP остаются `environment/...`. Из девяти файлов изменены только:

- `synthetic-fixture-supplement.sql`: явный параметр и комментарий о границе результата; SHA-256 `4c6705b65990ab4649f0d8f624e46779fbe08fdcf3b3ca3f2f2b8da3d29e2f9b`.
- `linux_flow.py`: проверка фактических metadata synthetic БД, закреплённые safe native error labels и ограниченные диагностические категории/SQLSTATE/vendor number из приватного PHP log перед очисткой. Сырой log, сообщения, пути и значения SQL не экспортируются.

`ATTACHMENT-FILES.json` является точным перечнем и хешами текущей копии. Подготовка 002 не равна результату исполнения; measured PASS/BLOCKED следует брать из нового отчёта запуска.

## Следующие действия по оставшимся пробелам

**Для default device policy:** получить из разрешённого исходного комплекта точную migration/definition `vs_dash_login_codes.scope`, поддерживающую `device`; отдельно закрепить синтетическую конфигурацию закрытого owner receiver и допускающий именно native device chain тестовый transport. Перед такой доставкой снова доказать изоляцию. Сохранить только обезличенную классификацию исключения/SQLSTATE. Не выдавать переключение политики 002 за исправление этой ветки.

**Для заказа P55:** закрепить и отдельно согласовать исходное дополнение штатной маршрутизации `quote`; затем проверять изменённый кандидат. Текущая проверка не добавляет dispatch, не создаёт заказ напрямую и не подменяет UI.

**Для Timeweb:** никаких новых действий. HOLD остаётся, результаты обоих запусков ограничены одноразовыми песочницами.
