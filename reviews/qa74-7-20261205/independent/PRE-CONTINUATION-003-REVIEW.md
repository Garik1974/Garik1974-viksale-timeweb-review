# QA74-7 — независимая проверка продолжения003

**PASS для точного закреплённого входа после удалённой сверки.** Проверка 2026-12-06T00:29:08.212408+03:00 МСК. Приложение, браузер и БД reviewer не запускал.

| Объект | Проверенное значение |
|---|---|
| Полное родное дерево | `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9` |
| Attachment | 128593 байт; `3a73dec592dbf19d7112071230dad4113298e901796e6e67958424804c69116a` |
| Browser | `9c1a60c95a2dd2135a556bf9d9554c7745f8555bbe71316533d66afd8359ce97` |
| Runner | `808b1a6d6a39b8b01871901f1785590dee0a7ff7f57a547d7bc6d9bf177daadc` |
| Inbox | `bb7530461e25bf521e05f7c259b6126f730218092651b64ac140b4d87be9ca97` |

В ZIP19 entries; относительно002 меняются только manifest, browser и environment. Остальные16 членов идентичны; родной кандидат140файлов, отдельная фикстура, auth, moderator/явная политика, SQL, allowlist/preflight/FIFO и guarded dispatcher неизменны. Builder и конечные файлы сверены; Python AST и embedded snippets валидны.

## Область и условия

Предусмотрено16 шагов: обычные входы как условия единственной незавершённой COD-цепочки, расчёт, оформление при получении, подтверждение/видимость заказа и один номер/статус вП59. Today, Доска и concurrency suites не повторяются. Targeted screenshots повторяют проблемную область после native content/style readiness.

Product barrier только наблюдает завершённый native UI: ссылка в корзину в controls товара, количество1шт и исчезновение toCart. Приложение, callback, session, DOM и API не подменены. Однако ранняя быстрая навигация всё ещё может попадать в прежнюю native race. Успех003 докажет цепочку при дождённом native completion; он не закроет дефект быстрой навигации.

## Замечания, устранённые до запуска

Первоначальная inert заморозка `880fcb988b0e13a976dc5e03f1f351dfca8f84d095c527a04998645c1eff61a2` опубликована в `f1d313388921b3db9c075404c1963728a6b85844`, но не отправлялась в inbox и не исполнялась. Reviewer заблокировал её из-за exact equality с pre-redirect product URL, несовместимой с native301, уже доказанным001/002.

Теперь фактический конечный URL после goto проверяется по собственному origin, родной product grammar/id, допустимой variant query и отсутствию userinfo/fragment; после add completion сравнивается именно с ним. AST-only тесты приняли оба родных вида URL и отвергли чужой origin/id/credentials/variant.

Второе замечание касалось строкового wait_for_function наП59 с enforced CSP. Observer заменён на read-only page.evaluate с монотонным8с deadline, интервалом до100мс и явной безопасной error category. CSP не изменён и не обходится. AST-only проверки подтвердили успешное завершение через3polls и безопасную обработку synthetic CSP-error без raw message/контакта.

## Транспорт, privacy и квитанции

Queue128 добавлена только двум собственным loopback listeners. Новые назначения, TCP relay, права PHP или внешняя доставка не добавлены. Gateway error details ограничены12 строками с path без query, фиксированным operation, whitelist exception class и безопасным reason label; raw exception/headers/body не выходят. Native502 теперь отражается в error receipt.

Контролируемый backlog тест наLinux показал6из40 против40из40 соединений при намеренно остановленном accept. Это доказательство ёмкости в эксперименте; причина ошибок001/002 по нему задним числом не устанавливается.

Browser frame stress с сохранёнными CSSOM/error diagnostics и captures: **127027 → 59368 байт с newline**, ниже65536; payload ограничен60000. Критические разделы и новая диагностическая информация сохранены, усечение транспортных строк явно отмечено. Ранее проверенный native limiter остаётся.

Capture success, native rendering и design/theme acceptance разделены: `approved_green_theme_verified=false`, reference match не заявлен. Прежние001/002 и известная fast-navigation race сохраняются. Оригинальная политика нового устройства и Timeweb остаютсяBLOCKED/HOLD.

Машинная квитанция: `PRE-CONTINUATION-003-REVIEW.json`; история исправлений: `PREEXEC-003-FINDINGS.json`; воспроизведение: `review_continuation_003.py`.
