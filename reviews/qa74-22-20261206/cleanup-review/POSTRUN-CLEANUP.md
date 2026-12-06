# QA74-22 — независимая сверка остановки и очистки после попытки

**Итог ADSRC: BLOCKED — INSTALLED_COMPONENT_UNTRUSTED.** Сверка ранней остановки и очистки реально созданного внешнего checkout: **PASS в указанной области**. Полная функциональная очистка ADSRC **не применима**: native-ресурсы не создавались.

Проверено **06.12.2026 13:33:11 МСК** чтением закрытых первичных квитанций и точных исходников. Единственный [run 47638566450](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47638566450), attempt1, GitHub completed/failure. Исполняемый commit `7c3a112f07ef2053a140a1910f075498dda404a8`; result commit `6eabfed015fbd2bfc9bb6cae13fc425edff36e33`. Время caller **13:27:55.778504–13:27:59.113384 МСК**; метаданные завершённого Actions обновлены **13:28:06 МСК**.

## Фактические квитанции

- [QA7422-CALLER.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-CALLER.json): entry_calls=1, entry_exit=2, runtime_launches=0, new_diagnostic_runs=0, original_request_restored=true, runtime_cleanup_confirmed=true. SHA-256 `feaad853a8d28c1f2776d83455f3c1fd92d536c96dea408e64640754e7c42aa2`.
- [QA7422-BOOTSTRAP.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/run-47638566450-attempt-1/QA7422-BOOTSTRAP.json): caller_exit=2, cleanup_confirmed=true, owned_checkout_removed=true. SHA-256 `f9c5beeb662eb08dd88d022602bf27b522c4334de7de585e44bad958d103b915`.
- [ATTEMPT-CLAIM.json](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-22-20261206/execution/ATTEMPT-CLAIM.json): единственная попытка зарезервирована **13:27:56.759792 МСК**, consumed_even_if_blocked=true. Повтор запрещён.

Все шесть прочитанных первичных/исходных файлов пересчитаны: SHA-256 и Git blob совпали. Точные пути и хеши приведены в POSTRUN-CLEANUP.json.

## Почему native-очистка не требуется

В закреплённом [entry.py](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6eabfed015fbd2bfc9bb6cae13fc425edff36e33/reviews/qa74-21-20261206/package/entry.py) вызов component_paths() находится **до** команд проверки версий компонентов, создания future-results каталога и запуска sudo/unshare coordinator. Ошибка означает провал требования root-владения/режима canonical установленного пути или его предка. Конкретный путь и точное неуспешное подусловие ограниченный журнал не записывает; их нельзя угадывать.

Поскольку runtime_launches=0 и эта ветвь не дошла до Popen coordinator, network namespace, MySQL/SQL, CGI, Xvfb/Chrome, профили, multipart и фото **NOT_CREATED**. Ни публикация, ни источник, ни проверка SQL/API/DOM П59 не начинались. Совпадение ImageOS/ImageVersion не означает, что команды сверки всех версий компонентов успели выполниться.

| Реально созданный ресурс | Подтверждение |
|---|---|
| Процесс entry | subprocess.run завершился, entry_exit=2; bounded diagnostic сохранён caller. |
| Процесс caller | bootstrap получил caller_exit=2 после завершённого subprocess.run. |
| Временная копия отключённого запроса | original_request_restored=true после точного readback байтов. |
| Собственный control checkout | bootstrap проверил identity, выполнил fd-safe rmtree и записал owned_checkout_removed=true. |

## Отсутствие QA7421-ENTRY.json

Это **ожидаемо в ранней фазе**, а не утраченная квитанция runtime-очистки. В entry переменная out остаётся None до выделения output-каталога. Запись QA7421-ENTRY.json условна по наличию out, тогда как bounded stdout печатается и сохраняется caller. Поэтому primary_files=[] согласуется с точным порядком исходника. runtime_cleanup_confirmed=true здесь означает отсутствие внутреннего runtime, а не успешный полноценный teardown ADSRC.

Кандидат `869d56919c50f5c4c6a6ab443ed977cff8d6d767`, принятый пакет `7e81ebe21901c57f88ad105d83c39564930d59bd` и его манифест сохранены. Обе AV-квитанции ранее приняты; повторного сканирования не было. Проверяющий не запускал SQL, процессы, диагностики, установки и не менял refs. Следующий шаг — сохранить BLOCKED и использованный claim в итоговой сводке; повтор этой попытки не допускается. **Timeweb HOLD.**
