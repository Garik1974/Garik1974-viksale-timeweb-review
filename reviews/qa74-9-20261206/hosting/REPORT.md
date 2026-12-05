# Timeweb: сверка существующих показаний QA74-9

**HOLD: 0 из 6 целевых условий закрыто.** Повторно прочитаны и сверены байты 32 закреплённых исторических квитанций; новых измерений Timeweb нет. Время наблюдения не заменено временем чтения GitHub.

| Условие | Что видно и когда, МСК | Чего не хватает | Статус |
|---|---|---|---|
| [TW-01](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/19d21143d6f97b720732bd04b94f79b848591639/reviews/qa74-5-20261205/live/SITE-PHP-SETTINGS-READONLY.json) | 05.12 22:37:38.748 / 22:38:14.483: оба сайта настроены на PHP 8.4 + ionCube, isolation=true. | Фактический web-PHP/SAPI/modules и связь каждого vhost с worker/root/identity. | BLOCKED |
| [TW-02](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/baseline/qa74/web-bindings/QA74-LIVE-BOARD-DB-METADATA.json) | 05.12 19:16:25.892: static/CLI own grants; известен wildcard; web binding не измерен. Панель БД 22:09:13.695 не связывает строки с выбранными сайтами. | Все роли, literal schema boundary, own/role/DEFINER effective scope. | BLOCKED |
| [TW-03](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/b6a0dd66855619a27188d5a808480c294fdaa397/reviews/qa74-1-20261205/environment/QA741-LIVE-NATIVE-SHOP-STATIC-DB-INPUT-002.json) | 05.12 20:10:41.886: source shapes native Shop; 20:16:18.671: static DB input; 22:12:35.145: отдельный Shop href в панели. | Назначение target для QA748, effective factory/schema/principal/rights и полная source/root closure. | BLOCKED |
| [TW-04](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/CRON_PANEL-READONLY.json) | 05.12 22:09:40.558: Crontab data rows=0 без authoritative empty state. 06.12 01:59:32–02:00:04: в repo 13 active workflows, пять nonterminal filters=0. | Полный scope Timeweb/system/DB-event/manual/external consumers и их runtime/DB/mail bindings. | BLOCKED |
| [TW-05](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/MAIL_PANEL-READONLY.json) | 05.12 22:11:25.209: в mail panel нет видимой метки closed receiver и customer/staff policy. | Source-bound closed target transport, precise synthetic allowlist и полный external deny до транспорта. | BLOCKED |
| [TW-06](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/6605b71b1f503947cce58b74ce118f7e4495f1ab/reviews/qa74-4-20261205/live/BACKUP_PANEL-READONLY.json) | 05.12 22:10:30.433: заголовок 26 копий; 22:10:54.749: выбранные даты/target scope не установлены. | Свежий полный before, покрытие существующей копии, final after и проверяемый обратный порядок/worker consistency. | BLOCKED |

Точные поля, критерии, время UTC/МСК и SHA-256 по каждой строке: [TW-EVIDENCE-MATRIX.json](TW-EVIDENCE-MATRIX.json). Полная квитанция чтения: [REMOTE-READBACK.json](REMOTE-READBACK.json).

В текущей сессии доступны лишь Work-действия Browser; Chat-only `list_tabs/get_tab_context` отсутствуют. Согласно пользовательскому требованию режим Чат сохранён; skill Browser разрешает в нём только эти read tools. Это ограничение текущего доступа, а не утверждение об отсутствии у Timeweb других штатных источников. См. [READ-ACCESS-LIMIT.json](READ-ACCESS-LIMIT.json).

Кандидат QA748 не объявлен установленным на Timeweb. Source/runtime доказательства QA747/8 сохраняют свою среду. Черновик запроса не отправлен: [PROVIDER-REQUEST-DRAFT.md](PROVIDER-REQUEST-DRAFT.md).
