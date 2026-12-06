# QA74-20 · независимая сверка единственного CGI-прогона

**PASS — установленный CGI выполнил PNG → GD → WebP, первичная квитанция и очистка подтверждены независимо. ADSRC-01 остаётся OPEN.** Новых запусков этот проверяющий не делал. Предыдущие статические отчёты и их даты сохранены; этот документ фиксирует последующее измерение.

## Среда, время и ревизии

| Поле | Подтверждённое значение |
|---|---|
| Публичная синтетическая среда | `Garik1974/github-actions-sandbox`; GitHub Actions Ubuntu24, image `20261129.29.1`, Linux/X64 |
| Единственный запуск | [47625804628, attempt1](https://github.com/Garik1974/github-actions-sandbox/actions/runs/47625804628) |
| Первичный журнал | [job146006861020](https://github.com/Garik1974/github-actions-sandbox/actions/runs/47625804628/job/146006861020) |
| Коммит выполнения | `9a8a2f2bf466e6d69a3ceac5c8a57ea279f1fff6` |
| Коммит подготовки | `64d1db747be08c4cfaed66b2b669e37ece5881c3` |
| Время измерения, МСК | **06.12.2026 11:02:36.074088–11:02:36.671641** |
| CGI непосредственно, МСК | 11:02:36.621869–11:02:36.637456; монотонная длительность **15.557ms** |
| Независимая сверка | **11:07:07.793167 МСК**; Chat/GitHub read-only и локальная проверка данных |
| Неизменный кандидат | `869d56919c50f5c4c6a6ab443ed977cff8d6d767`; в публичный тест не включался |
| Эталон исходников | COPY-VikSale `00d76fdd0c078e675ad673cdfffe02339e819c48`; в публичный тест не включался |

GitHub API независимо подтвердил completed/success, attempt1, один job и один run на execution commit. У execution commit один родитель — закреплённая подготовка — и ровно один добавленный файл `requests/cgi-capability-20261206-001.json`. Четыре публичных файла на этом SHA повторно прочитаны: полный текст и Git blob совпали с замороженными локальными входами. Request содержит ровно три утверждённых input SHA, maximum_attempts1/retries0.

## Целостность первичного результата

Проверяющий самостоятельно получил Actions job log и восстановил первичный JSON из **4/4** пронумерованных base64-частей. Размер **11719B**, SHA256:

`e006217acdcc34afb97b3c4881354134648e6a59fd80a514a327677ff659533b`

Хеш совпал с единственным маркером журнала и с копией интегратора побайтно. Независимая копия — `CGI-CAPABILITY-READBACK.json`; квитанции извлечения/входов/API — `LOG-RECEIPT-EXTRACTION.json`, `REMOTE-EXECUTION-INPUTS.json`, `RUN-METADATA-READBACK.json`. Полный перечень17 проверок — `POSTRUN-REVIEW.json`.

## Фактический результат

- Outer, worker и capability — **PASS**, phase COMPLETE; worker exit0, CGI exit0. Один изолированный check, один CGI invocation, без timeout и повторов.
- `/usr/bin/php-cgi8.3`: **PHP8.3.6**, SAPI **cgi-fcgi**, `-n`, host ini/scanned ini отсутствуют. Binary SHA256 `01ab71dd9167c05d9dd7ae807f5be944bc8627592d712956b4d2be61d25844a7`.
- **GD2.3.3**, PNG/WebP support и все10 нужных функций — true. Уже установленный `/usr/lib/php/20230831/gd.so`, SHA256 `914b602acbdf73b123f86f6e30abb1c8815c56651efd8c9c1a13a93d1e82b050`. Семь baseline-модулей и GD проверены по canonical path, root owner, mode, отсутствию симлинков, ELF64 и SHA; после выполнения их данные не изменились.
- Вымышленная PNG32×32 **99B**, SHA256 `9759a7561b89b9c64c10c419338887baaad02e3742ca14b4ee2427c6b7d4638f`, декодирована и обработана GD. Получена WebP32×32 **76B**, quality82, SHA256 `ad8a1a54a41ee8f1b87659db8e3c362ffe94170e07be24c19a5fec4f982a7513`. Подтверждены encode и header/file readback; отдельный WebP decode не выполнялся и не заявляется.
- Фактические CGI limits: **upload_max_filesize2MiB**, **post_max_size8MiB**, **max_file_uploads20**. Они не повышались. В прежнем gateway из исходника остаётся body limit64KiB, в продукте — image limit10MiB. Подготовленные99B PNG/263B multipart укладываются во все границы. Верхние пределы загрузки и настоящий HTTP multipart этим capability-check не проверялись.
- CGI запускался с uid/gid1001 после сброса дополнительных групп, в собственной network namespace. До и после — только `lo`, IPv4 routes0, внешних IPv6 routes0. Это доказательство границы диагностического процесса, а не утверждение об отсутствии сетевой работы самого GitHub Actions workflow.
- Worker stderr, CGI stderr и PHP error log — **0B**; raw logs не экспортировались. Input hashes после выполнения совпали.

## Очистка

Owned root `/tmp/gd-1m9ac29h` имел0700, совпавшие uid/dev/ino и canonical/no-symlink границы. Удалены **7 дочерних файлов и каталогов**, root отсутствует. Это число объектов файловой системы, не процессов.

CGI reaped=true; собственная process group имеет live_members_before=[] и live_members_after=[], wrapper_reaped=true. Worker cleanup, group cleanup и outer cleanup — PASS; принудительные сигналы для очистки не понадобились. Квитанция результата сохранена отдельно как доказательство; временное изображение и probe удалены.

Продукт, SQL и браузер не запускались; установки, скачивание зависимостей, внешняя доставка —0 в диагностическом процессе. Принятый browser PASS **47621420411** и ACT-01 не повторялись. Timeweb **HOLD**.

## Gate и следующий шаг

Все поля derived `integration/CGI-GATE.json` сверены с независимо восстановленной первичной квитанцией, включая семь baseline SHA, CGI/GD SHA, profile/disable hashes, image, limits, network и cleanup. Gate: **2444B**, SHA256 `ab553aa2d07b76fec112ec381d80fd6dfacd5d44fa0a48e322d573829944d31d`; статус **PASS**, область **CAPABILITY_ONLY_NOT_ADSRC_ACCEPTANCE**.

Минимальный следующий шаг интегратора: закрепить этот проверенный gate и общий profile в закрытом полном пакете ADSRC, перенести уже принятую короткую browser TMPDIR/profile-привязку и независимо сверить новый manifest/coordinator. Для будущего единственного сквозного ADSRC ещё нужны его собственные проверки новой синтетической схемы, ролей, legal/CSRF, нулевых событий и очистки. Повтор CGI или браузерной диагностики из данного результата не следует.

Исторический SHA CGI не известен; доказаны совпадающие image/path/version/profile и текущие измеренные hashes. Тождество физической VM не утверждается.
