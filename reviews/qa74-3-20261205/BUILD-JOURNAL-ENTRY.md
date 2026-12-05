
## QA74-3 — 2026-12-05, 21:49–21:52 МСК: штатные HTTP-цепочки

Основание QA74-2 `93449b4e27d460b40b1834c1d9051a5a61401bf5`. Два независимых одноразовых стенда; QA742 restore6/6, QA73 и QA741 mail9/9 зачтены в прежнем объёме, не повторялись. PHP8.3.6 CLI/CGI, MySQL8.0.46; никаких действий на Timeweb.

**Доска PASS:** run47555695879, result `00a7a29969770f79f796378f8d96bfeb583697c6`, 8/8 этапов и20 HTTP. Frozen QA741 callback подключён к native customer OTP и staff password→OTP. Ровно2 закрытые SMTP-доставки. Listing/draft/photo ID1: pending404/404→active200/200; ads/drafts/photos/moderation/review_photos после одобрения по1. Публичный WebP152B SHA256 `e924a2926b8b0201b5e899776bac66663f4bae08bbf93c02c0480b0e200e0f16`.

**Магазин PASS:** run47555865859, result `eeb38dd4ecae3ffc68d38b36be959b276d355ac4`, 8/8 этапов. Native index→П55/П59, независимые сессии и CGI PID12785/12786, overlap120.2105ms; MySQL connections49/50 с chain stock→uq_idem. Ответы200+409 IN_PROGRESS; 1checkout/заказ/позиция/event, 1reserve row на2ед. Номер `VS-261205-69904` и статус new совпали в SQL/П55/П59. on_receipt/pay.need=false; провайдер не исполнялся. Shop login/UI не заявлены.

Первый Shop run47555172610 сохранён BLOCKED доHTTP: ошибочный SQL-string gate для JSON false. В002 исправлен только gate; BOOLEAN/strict_false=true/legacy_equality=false подтверждены фактически. Источник missing JS сверён по разрешённым outer/inner/member hashes; контактные значения/сам JS не перепубликованы.

Обе прикладные cleanup и обе WSL cleanup успешны; primary Git bytes и pre-Git manifest сверены. Три executor CRLF→LF доказаны отдельно. OTP/письма/cookies/runtime-конфиги/рабочие таблицы не выгружались. Результат допущен только как sandbox HTTP proof; **установка Timeweb BLOCKED** до закрытия целевых webPHP/DB bindings+rights/background/closed-mail условий.

[Короткий отчёт](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/main/reviews/qa74-3-20261205/QA74-3-REPORT.md), [точные входы/результаты/gates](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/main/reviews/qa74-3-20261205/QA743-INPUTS-RESULTS-AND-GATES.json), [порядок воспроизведения](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/main/reviews/qa74-3-20261205/REPRODUCE.md).
