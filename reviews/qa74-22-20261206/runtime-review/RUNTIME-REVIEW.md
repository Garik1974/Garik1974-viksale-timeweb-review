# QA74-22 — направление 3: происхождение и контракт среды

**PASS — статическая совместимость закреплённых первичных квитанций и принятого пакета. Фактический новый runner QA74-22: NOT OBSERVED; исполнение: BLOCKED_AV.**

Проверено **06.12.2026 12:43:21 МСК**. Среда: обычный Чат, только закрытый GitHub и чтение/хеширование в памяти. Исполнитель `/root/qa22_runtime`. Запусков Python, CGI, браузера, SQL, shell, локальной песочницы и Timeweb —0. Принятые диагностики не повторялись.

База `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b`; пакет `7e81ebe21901c57f88ad105d83c39564930d59bd`; независимая приёмка `306853ce38cafbdbe42bf1355637f7e191c701b5`. Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`, COPY `00d76fdd0c078e675ad673cdfffe02339e819c48`. SHA256 манифеста `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202`.

## Первичные наблюдения и их предел

| Наблюдение | Что подтверждено | Время МСК |
|---|---|---|
| [CGI47625804628](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/529fb291db956c50b9224a376fd049ed77b1b5e1/reviews/qa74-20-20261206/integration/primary/CGI-CAPABILITY.json) | PHP8.3.6 / cgi-fcgi, GD2.3.3, decode PNG32×32/99B → resample → WebP q82/76B, header-readback; отдельная сеть loopback, очистка PASS | 11:02:36.074088–11:02:36.671641 |
| [Browser47621420411](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-BROWSER.json) | Один запуск сессии, собственная пустая страница/DOM, Chrome и driver158.0.8127.88, короткие TMPDIR32/profile40B, очистка PASS | worker10:09:22.544200–10:09:25.941375 |
| [Browser capability/версии](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/278f19f41588522ce85da10ac56d43cb6b7b3c88/persistent-results/47621420411/QA7419-NO-INSTALL-CAPABILITIES.json) | Установленные Python3.12.3, OpenSSL3.0.13, Chrome/driver и метаданные Ubuntu24 | начало10:09:21.776940 |

Обе принятые среды сообщают ImageOS=`ubuntu24`, ImageVersion=`20261129.29.1`, RUNNER_OS=`Linux`, RUNNER_ARCH=`X64`. Это идентификаторы прошлых runner; они не доказывают, что новая VM уже создана или будет той же. `runs-on: ubuntu-24.04` выбирает семейство, но сам по себе не доказывает точную ImageVersion.

CGI-диагностика использовала uid1001; browser и будущий внутренний ADSRC runtime —uid0. Эти личности не смешиваются. Browser primary содержит4 отклонённые внешние попытки,0 forwarded_nonloopback; отсутствие доставки не выдаётся за отсутствие попыток. Полный внешний browser coordinator имеет отдельное окно10:09:22.327000–10:09:26.015255.

CGI primary **не подтверждает WebP decode**, HTTP multipart, публикацию или П59. SHA WebP76B `ad8a1a54a41ee8f1b87659db8e3c362ffe94170e07be24c19a5fec4f982a7513` относится к диагностической фикстуре. Это не новое требование побайтной идентичности любого будущего HTTP-upload. Продукт и SQL в диагностике не загружались.

## Точные runtime pins

| Компонент | Закреплённое требование |
|---|---|
| CGI | `/usr/bin/php-cgi8.3`, SHA256 `01ab71dd9167c05d9dd7ae807f5be944bc8627592d712956b4d2be61d25844a7` |
| GD | `/usr/lib/php/20230831/gd.so`, SHA256 `914b602acbdf73b123f86f6e30abb1c8815c56651efd8c9c1a13a93d1e82b050` |
| Profile | SHA256 `b2bc7681d4a80f5de4cd130792f13ddb331c849c06a248b2abc34ba11066e7a7` |
| Gate | SHA256 `ab553aa2d07b76fec112ec381d80fd6dfacd5d44fa0a48e322d573829944d31d` |
| WebDriver | 18998B, SHA256 `4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d`;50s сохранены |
| Браузер | Chrome/driver158.0.8127.88; headful, native webdriver=true, без UA override; прежние флаги |
| Временные пути | PHP `/tmp/qa743-shop-qa7417-owned-<8>/runtime`; browser `/tmp/q21-<8>/r/w-<8>/b`; TMPDIR≤32B/profile≤40B |

Семь базовых модулей `pdo/mysqlnd/pdo_mysql/mbstring/ctype/fileinfo/iconv` сопоставлены с CGI primary и gate по точным SHA256. Полные пути, размеры, владельцы и hashes находятся в EXPECTED-PREFLIGHT.json. CGI идёт с `-n`, без host ini; прежние disable_functions/allow_url/sendmail ограничения сохраняются. Upload2MiB/post8MiB/max20. В entry дополнительно закреплены полные строки PHP CLI/CGI build, MySQL/mysqld8.0.46 и OpenSSL; их новое измерение здесь не выполнялось.

Хеши установленных бинарников Chrome/driver в принятых квитанциях **не измерялись** и остаются null. Версия и SHA исходника webdriver не подменяют SHA бинарника браузера. Полный digest OS-image и всех его shared libraries также не объявляется измеренным.

## Проверка фаз без исполнения

1. Будущий caller сначала должен иметь подтверждённую антивирусную квитанцию exact final files и статически принятые scripts. Сейчас такой допуск не подтверждён.
2. `entry.py` сверяет пакет/манифест, фактические Image* и Python3.12.3, наличие/владельцев компонентов и точные строки версий **до выделения runtime**. Исходный parked request блокирует ещё раньше.
3. В coordinator передаются фактические значения образа; он сравнивает их с manifest и передаёт в worker. Недостающие значения не заменяются константами.
4. `photo_support.validate_gate` стоит **до NativeRuntime и SQL**. Она только читает и хеширует CGI, GD, семь модулей, profile/gate и владельцев. CGI-процесс и PNG→WebP probe повторно не запускает.
5. Отдельный `bind_photo` сравнивает фактически созданные CGI-флаги `-n`, extensions/security и собственные upload/temp после подготовки DB, но **до HTTP**. Эту фазу нельзя описывать как уже выполненную до SQL.
6. Реальная конверсия единственного PNG должна происходить только штатным продуктовым multipart-маршрутом будущего разрешённого ADSRC.

Все13 перечисленных статических проверок source_checks совпали. Совпадающие QA74-21 критерии засчитаны по неизменным hashes: [runtime contract](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/runtime-review/RUNTIME-CONTRACT.json), [final alignment](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/integration/RUNTIME-FINAL-ALIGNMENT.json), [independent acceptance](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/306853ce38cafbdbe42bf1355637f7e191c701b5/reviews/qa74-21-20261206/safety-review/ACCEPTANCE.json). Ранний QA21 runtime pending закрыт конечной alignment/приёмкой; новая интерпретация runtime PASS не добавлена.

## Требования к ещё собираемому caller

На момент этой фиксации новый caller ещё не предоставлен отдельным автором как конечный commit. Его свойства **не объявлены проверенными по SHA**. Автору и root переданы условия:

- Read actual ImageOS/ImageVersion/RUNNER_OS/RUNNER_ARCH from runner before clearing env; never inject expected constants.
- Use installed Ubuntu24 components only; runner label ubuntu-24.04 is not proof of ImageVersion20261129.29.1.
- Pass a nonroot caller and canonical own checkout whose entire ancestor chain is not group/world writable; no chmod of shared ancestors.
- Preserve installed Python3.12.3, full exact version lines and all package/manifest/profile/gate hashes.
- Pass actual validated image values outer caller→entry→network namespace→worker, preserving values without fallback.
- Do not replay accepted empty-page browser diagnostic or PNG→WebP capability probe; future accepted gate is read/hash-only.
- Perform no entry/workload execution until installed-antivirus receipt is bound to the exact final caller/workflow and complete input inventory.
- Any image/version/hash/owner/capability mismatch yields one bounded BLOCKED receipt; no install, component download, retry or substitute image.

После фиксации caller root и проверяющие изоляции/очистки (направления5/11) сопоставят exact новые bytes с этим списком; эта отложенная проверка не подменена PASS. В частности, caller не должен заполнять ImageOS/ImageVersion ожидаемыми константами; весь checkout ancestor chain должен оставаться собственным/каноническим и без group/world write. Размещение под обычным `/tmp` не проходит неизменный entry guard; изменять shared-предков для обхода запрещено.

## Итог и минимальный следующий шаг

**Статический контракт PASS. Текущая доступность нового runner — NOT OBSERVED, это не дефект пакета. Исполнение — BLOCKED_AV из-за отсутствующей подтверждённой антивирусной квитанции.** Это не утверждение, что антивирус не установлен: нет подтверждённого сканирования exact final inputs в доступных доказательствах. Нельзя заменить его hash/static/secret-pattern проверкой.

Минимальный шаг: закрыть exact caller review и получить чистую квитанцию установленного локального антивируса на окончательную опись. Затем только root может выполнить единственную уже разрешённую попытку. В её начале несовпадение образа, компонента, хеша, владельца или изоляции даёт bounded BLOCKED; установки, подмена образа/компонентов, дополнительный download и повтор запрещены.

**Timeweb HOLD. ACT и GROWTH вне исполнения.**
