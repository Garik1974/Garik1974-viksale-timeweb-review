# QA74-22 — направление 8: черновик → штатная публикация

**PASS — статическая сверка выбранного маршрута. Runtime NOT_OBSERVED; новый сквозной прогон не выполнялся.**

Среда: закрытый GitHub connector, чтение и хеширование в памяти. Время сверки: **2026-12-06T13:11:28.000+03:00**. Репозиторий исполнения private подтверждён чтением метаданных. Проверено **25 полных входов**, все применимые SHA-256, размеры и Git blob совпали. Восемь исходников COPY прочитаны по ревизии и совпали с принятым пакетом.

## Ревизии

| Вход | Закрепление |
|---|---|
| Кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767` |
| COPY-VikSale | `00d76fdd0c078e675ad673cdfffe02339e819c48` |
| Пакет / независимая приёмка | `7e81ebe21901c57f88ad105d83c39564930d59bd` / `306853ce38cafbdbe42bf1355637f7e191c701b5` |
| Закрытая база | `d934e304c0d1443e8f12bfe553c3606ac7bd3d9b` |
| MANIFEST SHA-256 | `df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202` |
| Caller / CALLER-FILES SHA-256 | `61346436d844a32c8375da3a960635206acd89de` / `78efb548e49f16f34b45af0a5fda3aa801e147aba30ad1aece1b42df605b468e` |

## Идентификаторы и один сценарий

**P** берётся из ответа штатного multipart; **D** — из ответа сохранения черновика; **A** — из ответа публикации. Числа могут совпасть, потому что это разные таблицы. Обвязка не предполагает `D != A` и не подставляет заранее выбранный ID.

Один продавец32002 в той же браузерной сессии делает POST photo, POST draft с фактическим P и POST publish с фактическим D. Сотрудник32003 появляется только затем как отдельный просмотрщик П59. Попытка POST записывается до async browser call; повтор того же маршрута запрещён. CGI trace и наблюдения браузера в конце требуют ровно три успешных изменения в исходном порядке.

| Фаза | Фото | Черновик | ads / ext / source / publication-consent |
|---|---|---|---|
| До запросов | 0 | 0 | все0 |
| После фото | один P, владелец32002, listing_id NULL | 0 | все0 |
| После draft | тот же P, listing_id NULL | один D, listing_id NULL, JSON photos=[P] | все0 |
| После publish | тот же P и файл, listing_id=A | тот же D, listing_id=A, state=submitted, edited=false | ровно1 каждого; все связи по A |

Успех публикации означает **moderation**, hidden1, edited=false, отсутствующее поле duplicate, term_starts=after_approval, consent_version=2026-10-10. published_at/expires_at/first_published_at остаются NULL. Это принятие на модерацию, не проверка одобрения и публичного показа.

## Контракт записи и защиты

`vsfDraftSave` и `vspPublish` используют `vsfAtomic`: транзакция, блокировки владельца/черновика/фото, commit либо rollback на Throwable. Сохраняются штатные session, HTTPS Origin, CSRF, активность пользователя, verified email, категория, данные формы, согласие и принадлежность фото. Новая публикация заполняет ads и ext, условно переводит фото из listing_id NULL в A и привязывает D к A; конфликты проверяются по affected rows. Location UPDATE включает id и user_id; существующая связь geo_cities/cities/country проверяется внутри транзакции. Вымышленный маршрут использует goods/area, null координаты и не сохраняет адрес.

В исходном `lk-addad.php` уже есть post-commit вызов `vsdAdSource(A,uid)`: только новая публикация без duplicate/edited, при штатном dash.enabled. Дублировать обработчик не требуется. `VsDash.php` сам делает INSERT IGNORE с восьмибайтовым HMAC сети. Проба выполняет только SELECT и не вызывает writer напрямую.

## Реальная граница ошибки и отката

Ошибка **внутри** vspPublish откатывает транзакционные записи. Ранее принятые P и D относятся к отдельным HTTP-транзакциям и остаются до очистки собственной среды.

Источник регистрируется **после commit**. Ошибка этого хука перехватывается штатным кодом, поэтому HTTP200 публикации ещё не доказывает источник. Если объявление уже есть, а source0, завершившаяся SQL-сверка даёт **FAIL**. Обвязка не публикует повторно и не исправляет результат подставным событием. HTTP/transport/precondition uncertainty даёт **BLOCKED**. Неясная очистка также не превращается в PASS.

SQL-корреляция связывает ads.id=A, source.ad_id=A, draft.id=D/listing_id=A, ext.listing_id=A и отдельно photo.id=P/listing_id=A; сравнивает владельца32002, legal/status/location, время native запроса, один московский день, исходные и конечные счётчики. API и DOM П59 показывают агрегаты, не A непосредственно: связь с A устанавливается этой SQL-цепью и единственным событием в изолированной схеме.

## Уточнение исторического описания

`CURRENT-SCENARIO-CONTRACT.limits.native_draft_max_photos=10` — неточное название. `vsfPhotoList` структурно принимает до100 записей; publish затем применяет `vsAddMaxPhotos` (в выбранной неизменной ветви предел10). Для одного P расхождения исполнения нет. Принятый манифест и код не изменены, ограничения не ослаблены.

## Первичные источники

- [Нативный обработчик](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/api/v7/lk-addad.php), [draft/ownership/transaction](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingForm.php), [publish](https://github.com/Garik1974/COPY-VikSale/blob/00d76fdd0c078e675ad673cdfffe02339e819c48/lib/listings/VsListingPublish.php).
- [Исполняемый probe](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/overlay/qa20/browser_probe.py) и [photo correlation](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-21-20261206/package/overlay/qa20/photo_support.py).
- [Существующий VsDash writer](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/d934e304c0d1443e8f12bfe553c3606ac7bd3d9b/reviews/qa74-10-20261206/metrics/src/lib/dash/VsDash.php). Полные пути/размеры/SHA256/Git blobs всех входов сохранены в INPUT-PINS.json.

## Итог и следующий шаг

12 статических пунктов PUB — PASS; новых блокеров выбранного маршрута не найдено. Фактических P/D/A, SQL, HTTP, PNG→WebP и очистки этот отчёт не утверждает. Базовый AV355 зачтён по квитанции владельца; сырой журнал мной не прочитан. Новая AV-квитанция caller ещё требуется, и только root исполняет одну разрешённую попытку после остальных проверок.

Запись ограничена `publish-review/`. Рефы, приложение, принятый пакет, исходный отключённый request и workflow не менялись. Исполнений/SQL/CGI/browser/установок/внешней доставки —0. **Timeweb HOLD; ACT и GROWTH вне запуска.**
