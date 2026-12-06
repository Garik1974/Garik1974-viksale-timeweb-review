# QA74-22 — независимая сверка фактического BLOCKED

**Сверка PASS; фактический итог ADSRC — BLOCKED (`INSTALLED_COMPONENT_UNTRUSTED`). Повтор не выполнялся.**

Проверено **06.12.2026 13:34:00 МСК** в обычном Чате: только закрытые первичные JSON, журнал завершённого Actions job и неизменный исходник. Результат прочитан на `6eabfed015fbd2bfc9bb6cae13fc425edff36e33`.

## Подтверждённое исполнение

- Run **47638566450**, **attempt1**; отдельная ветка `qa74-22-adsrc-20261206-001`.
- Activation **`7c3a112f07ef2053a140a1910f075498dda404a8`**; окно Actions **13:27:48–13:28:06 МСК**.
- Actions `conclusion=failure` соответствует коду выхода2; предметный статус caller — **BLOCKED**, а не измеренный FAIL продукта.
- [Caller primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-CALLER.json): `entry_calls=1`, `entry_exit=2`, `runtime_launches=0`, `new_diagnostic_runs=0`, reason=`INSTALLED_COMPONENT_UNTRUSTED`.
- [Claim](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/ATTEMPT-CLAIM.json): `consumed_even_if_blocked=true`; единственная попытка израсходована.
- Фактические ImageOS=`ubuntu24`, ImageVersion=`20261129.29.1`, Linux/X64 **совпали** с ожидаемыми. Журнал job146047406008 отдельно показывает Ubuntu24.04.5 / image version20261129.29.1 и exit2.

По порядку неизменного entry и `runtime_launches=0` штатные стадии SQL/браузер/фото/draft/publish/источник/П59 **не достигнуты**. Это вывод о фазе остановки; успешная либо неуспешная публикация не измерялась.

## Что означает причина — и чего она не устанавливает

[Принятый entry.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/7e81ebe21901c57f88ad105d83c39564930d59bd/reviews/qa74-21-20261206/package/entry.py) сохранил SHA256 `269c06123ac9e329b77e46ec3fffd89e23299c20a576dd987f00600f05151322`. В `component_paths()` (строки99–117) есть14 компонентов. Для каждого разрешённого канонического target и всех его предков требуется одновременно: отсутствие симлинка в проверяемой канонической цепочке, uid0 и отсутствие group/world write (`mode & 022 == 0`).

Исходный alias установленной программы **может быть симлинком**: код сначала разрешает его через `resolve(strict=True)`. Сам факт ссылки `/usr/bin/...` не доказывает нарушение. Отсутствие executable имеет другой label — `EXISTING_COMPONENT_MISSING`.

Причина не содержит имени компонента, пути предка или конкретного нарушенного условия. Поэтому нельзя достоверно назвать Chrome, ChromeDriver, `/opt`, Python либо другой путь виноватым. Цикл измерения версий стоит после `component_paths()` и не был достигнут; совпадение Image* не является доказательством всех отдельных component metadata.

## Очистка и AV

[Bootstrap primary](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-BOOTSTRAP.json) подтверждает `owned_checkout_removed=true`, `cleanup_confirmed=true`, `caller_exit=2`. Caller подтверждает восстановление исходного отключённого запроса и отсутствие созданного runtime. Эти поля не расширены до утверждения об удалении не создававшейся БД или профилей.

[AV receipt](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/antivirus/AV-RECEIPT.json) имеет статус CLEAN; её SHA256 `6bc14be103b28977ea3ad241ae205e5d8ae2831e9430bf3326273dc51811df19` точно совпал с использованным caller. Это **не AV failure**. Область квитанции — фиксированные исходники и члены архивов; сканирование всех установленных runtime binaries не заявлено. Старый BLOCKED_AV в подготовительном отчёте остаётся исторической стадией и не является причиной этого прогона.

## Минимальный следующий вход

Нужна **только read-only квитанция метаданных14 компонентов на том же идентификаторе образа**, без новой попытки ADSRC:

| Компоненты | Входные пути |
|---|---|
| PHP CLI / CGI | `/usr/bin/php8.3`, `/usr/bin/php-cgi8.3` |
| MySQL | `/usr/bin/mysql`, `/usr/sbin/mysqld` |
| OpenSSL | `/usr/bin/openssl` |
| Chrome / driver | `/usr/bin/google-chrome`, `/usr/bin/chromedriver` |
| Python / sudo / unshare | `/usr/bin/python3`, `/usr/bin/sudo`, `/usr/bin/unshare` |
| Xvfb / wrapper / xauth | `/usr/bin/Xvfb`, `/usr/bin/xvfb-run`, `/usr/bin/xauth` |
| ip | фактический результат `shutil.which('ip', path=ENV['PATH'])`; фиксированный путь в квитанции прогона не записан |

Для каждого alias, resolved target и **каждого canonical ancestor**: фактический путь, тип, symlink/readlink, UID/GID, mode, device/inode; для executable — существование и исполнимость. Отдельно нужны результаты каждого условия guard и bounded error при неполном чтении. Без ancestor rows только сведения о самом бинарнике недостаточны.

Квитанция должна фиксировать фактические Image* и время наблюдения. Файловая система завершённого ephemeral runner не восстанавливается по предположению; недоступность нужного образа или охвата отмечается BLOCKED. Получение этой новой квитанции здесь **не выполнялось**.

Никаких chmod/chown, переносов бинарников, изменений guard/кода, установок, SQL, CGI/browser диагностики, нового dispatch или повторной публикации. **Timeweb HOLD.**
