# QA74-8/001 — независимая сверка остановки до native форм

**Достоверность артефактов — PASS. Браузерная регрессия — BLOCKED во всех4 отдельных сценариях.** Семь опубликованных JSON (включая persistence metadata) перепрочитаны независимо; их bytes/SHA совпали с локальными. Metadata newline был нормализован root обратно к точным remote bytes; первички не изменены.

Run `47576317467`, execution `abbae8a394e5214379e843270056e7b28ebdfcb7`, result `576cd93a7474a6eead44bfaa57a7c73bbf6ac096`. Coordinator SHA-256 `64f6faa8c9aabc766e718cd0decf4a4e93efa3469bcfca3a8865fc254bb7ccb2`.

В каждом case прошли существующие CGI extensions/effective закрытый FIFO preflight и запуск Chrome/ChromeDriver158.0.8127.88. Первый native документ /login, /market/ или /admin2/login.php не загрузился. Успешных CONNECT0, отклонённых CONNECT0, gateway requests0. Это счётчики приложения/прокси, а не пакетная трассировка отсутствия любого TCP-пакета. Native формы, логины и пользовательские сценарии не были достигнуты.

В summary был выполнен только разрешённый асимметричный follow fixture — один PASS; последующая гостевая навигация остановилась до guard-check. Ни этот PASS, ни CGI preflight не являются PASS сводки или проверки ролей.

Все141 source pins после case совпали; baseline получил прежнее дерево, остальные3 — новое62e6393…. Четыре database fingerprints различаются. Orders/items/checkouts/reserved_units0 во всех4; native fatal/unknown includes/gateway errors0. Для каждого получена фактическая cleanup-квитанция: browser parent остановлен, owned process group отсутствует, native private tree и staging удалены.

001 не сохранял native network error enum. Объяснение о не исключённом literal127.0.0.1 из catch-all host resolver является обоснованной гипотезой: [Chromium HostMappingRules](https://chromium.googlesource.com/chromium/src/+/master/net/base/host_mapping_rules.cc) применяет pattern/exclusions к строке host, а [документация proxy](https://chromium.googlesource.com/playground/chromium-org-site/+/refs/heads/main/developers/design-documents/network-stack/socks-proxy.md) требует исключать сам proxy из catch-all resolver. Это current primary source, не точная привязка code к бинарной сборке158. Причина001 не объявляется окончательно доказанной без различающегося наблюдения следующего узкого запуска.

Допускается только отдельно проверенный transport delta и повтор4 незавершённых коротких сценариев. Заказ003 сохраняется историческим; новый заказ не создаётся. Полный допуск BLOCKED, исходная device policy BLOCKED, Timeweb HOLD. Reviewer ничего не запускал и не менял.
