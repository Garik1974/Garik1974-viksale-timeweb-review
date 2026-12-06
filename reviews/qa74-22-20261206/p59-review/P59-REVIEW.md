# QA74-22 / направление 10 — SQL → API → DOM П59

**PASS — статическая сверка выбранной цепи. Фактический ADSRC не исполнен.**

Проверка: **06.12.2026 13:13:21 МСК**; начало чтения 13:09:20 МСК. Среда: private GitHub connector, чтение полных blobs и хеширование в памяти. Проверены **18 полных входов**, все размеры, SHA-256 и Git blob совпали. Запись ограничена `reviews/qa74-22-20261206/p59-review/`, refs и исходники не менялись.

## Закрепление

| Вход | Ревизия или SHA-256 |
|---|---|
| Кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| COPY | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Принятый пакет | `7e81ebe21901c57f88ad105d83c39564930d59bd` |
| Независимая приёмка | `306853ce38cafbdbe42bf1355637f7e191c701b5` |
| Закрытая база | `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b` |
| MANIFEST | `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202` |
| Caller v3 | `61346436d844a32c8375da3a960635206acd89de` |
| CALLER-FILES | `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e` |

## Подтверждённая связь с публикацией

SQL получает **фактический A из publish.id**, D из draft.id и P из photo.id. Числа D и A могут совпасть; это разные сущности, а не требование неравенства. После штатного commit существующий [lk-addad.php](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/baseline/sources/api/v7/lk-addad.php) вызывает `vsdAdSource(A,uid)` только для нового, не редактируемого и не дублированного объявления. Обвязка не вызывает этот обработчик напрямую и не подставляет source event.

[Активный probe](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/overlay/qa20/browser_probe.py) проверяет нулевые ads/draft/ext/source/publication-consent до сценария, одну фото-строку после multipart и одну строку каждого публикационного набора после publish. SELECT связывает ads.id, source.ad_id, draft.listing_id, ext.listing_id по A; photo.listing_id сверяется по тому же A. UID=32002, network hash имеет **8 байт**, объявление остаётся moderation/hidden=1.

**API и DOM не показывают A.** Связь агрегатов с A подтверждается единственной source-строкой в проверенной пустой одноразовой схеме, точным SQL join и последующей неизменностью counts/groups/correlation. Отдельный ad_id в JSON или тексте страницы не выдумывается.

## Ожидаемые значения

| Уровень | Точное ожидание |
|---|---|
| SQL до | ads/drafts/ext/source/publication-consent/source_today=0; photos=0 |
| SQL после | каждый указанный счётчик=1; source.ad_id=A, user_id=32002, OCTET_LENGTH(net_h)=8 |
| API | ровно один штатный GET `/admin2/api/dash?action=today`, HTTP200 JSON, `data_status.suspicious=ok` |
| API sus_uid | одна строка `kind=uid,uid=32002,n=1,name=Покупатель Т.` |
| API sus_ip | одна строка `kind=net,net=<первые4lowercase hex>…,n=1,accounts=1` |
| DOM | карточка «Много объявлений с одной сети или одного аккаунта», ровно две строки |
| Строка UID | «один аккаунт» / «ID 32002 · Покупатель Т.» / «1 объявл.» |
| Строка сети | «одна сеть» / «Сеть <4hex>… · аккаунтов: 1» / «1 объявл.» |

Маски формирует штатный [VsDash](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-10-20261206/metrics/src/lib/dash/VsDash.php); отображение подтверждено прямым чтением [оригинального UI COPY](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/admin2/assets/vs-dash.min.js) с SHA `c9382ff4980ac7e5cd8d06a637bb8fe7a4c3411a8372da4cc7d6b79016961d23`. Это реальные источники выбранного пути, без нового metrics handler.

`sus_min` не принят равным5. [Bootstrap COPY](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/bootstrap.php) возвращает boolean из feature(); отсутствие строки даёт false. Null-coalescing в vsdFlag сохраняет false, затем (int) даёт0. Native SQL и проверочный SELECT используют HAVING n>=0. Настройки не изменяются.

Московский d0 в UTC совпадает в probe и native vsdDay. У источников сохранено штатное `created_at>=d0` без d1; same-day и окно server_unix/ad_created/source_created исключают подмену ожидаемого события в этом одном fixture. Общая приёмка полуночи/будущих дат не заявляется.

## Снимки и приватность

Ключ `source-card`, label/value/caption и x/y/width/height сохраняются до и после. Семантика сравнивается точно; геометрическая разница обязана быть **строго <0.25 CSS px**. Готовность требует три стабильных кадра, готовые fonts/document и отсутствие геометрических анимаций, максимум8с. Условия QA21/QA20 сохранены.

MutationObserver и повторные чтения ловят transient changes; отчёт содержит конкретные changed_fields, исходные и конечные обезличенные значения. Скриншот ограничен внутренней областью карточки с inset2px в существующем viewport. Проверяются PNG envelope и размеры. Чужой контент, перекрытия, изменение viewport или неподтверждённая privacy приводят к BLOCKED; небезопасный PNG не сохраняется. Безопасные диагностические изображения при отказе не переводят результат в PASS.

Основные имена: `ADSRC-source-card-before.png` и `ADSRC-source-card-after.png`; на отказе готовности возможны `ADSRC-source-card-readiness-before.png` и `ADSRC-source-card-readiness-after.png`. Каждый сохранённый PNG получает размер и SHA. Контакты, raw IP, полный HMAC, cookies/OTP/CSRF не экспортируются; API body сохраняется как hash/bytes и разрешённая проекция групп.

## Остальные обязательные условия и границы

Все12 пунктов P59-01…P59-12 имеют STATIC PASS в P59-REVIEW.json. Schema preflight и verify явно проверяют через information_schema отсутствие vs_dash_cache/online/seen_day; это обеспечивает штатный uncached fallback без очистки кэша обвязкой. Текущая БД ещё не наблюдалась.

Штатное автообновление Today сохранено: data-refresh/default20с с диапазоном15–30с. Probe требует ровно один Today GET до финального чтения. Если второй штатный poll успеет произойти, будет **BLOCKED** по фактическому условию; таймер не отключаем и условие не ослабляем.

FAIL означает измеренное смысловое расхождение SQL/API/DOM, source counts или native response. BLOCKED означает непройденный инфраструктурный/безопасный capture gate либо неполное доказательство. Внешняя ошибка очистки может сделать общий результат BLOCKED, сохранив внутреннюю причину. Одной зелёной строки GitHub Actions для PASS недостаточно.

`ads_today`, `ads_moder`, прочие карточки/полный экран П59, UI полной формы, HTTP GET фото и approval модерации данным case не принимаются. Предыдущие CGI/browser/ACT не повторялись. Полная архивная сверка зачтена направлению2, здесь повторной распаковки не было; UI/Bootstrap и исполняемые выбранные handlers прочитаны напрямую по указанным хешам.

Фактические run_id/A/D/P, SQL/API/DOM, PNG и cleanup отсутствуют: **runtime NOT_OBSERVED, cleanup NOT_APPLICABLE, execution0**. BASE AV зачтён root по квитанции владельца; сырой журнал я не открывал. NEW caller AV ожидается. Следующий шаг принадлежит root после отдельной проверки новых файлов контролирующим Codex и завершения прочих gates: единственный уже разрешённый ADSRC, без повторов. **Timeweb HOLD.**
