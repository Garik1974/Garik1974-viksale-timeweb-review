"""Write the completed independent source/harness gate; does not execute it."""
from datetime import datetime, timezone
import hashlib,json
from pathlib import Path
from zoneinfo import ZoneInfo
R=Path(__file__).resolve().parents[1]
I=R/'independent'
mechanical=json.loads((I/'REGRESSION-MECHANICAL-REVIEW.json').read_bytes())
assert mechanical['status']=='PASS'
def pin(path):
    b=path.read_bytes();return {'path':str(path.relative_to(R)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
now=datetime.now(timezone.utc)
report={
 'schema':'viksale.qa748.regression-preexecution-independent-review/v1',
 'status':'PASS','decision':'PASS_FOR_EXACT_FOUR_CASE_ISOLATED_NO_INSTALL_REGRESSION_AFTER_REMOTE_INPUT_READBACK',
 'reviewer':'/root/device','candidate_authors':['/root/quote'],'runtime_author':'/root',
 'appearance_probe_author':'/root/panel','reviewer_is_not_author_of_candidate_runtime_or_browser_probes':True,
 'checked_at_utc':now.isoformat(),'checked_at_moscow':now.astimezone(ZoneInfo('Europe/Moscow')).isoformat(),
 'baseline_report_commit':'2bf5173aaf7e85de7754b29c79cacfb7645771a2',
 'freeze_files':mechanical['freeze_files'],'candidate':mechanical['candidate'],
 'mechanical_review':pin(I/'REGRESSION-MECHANICAL-REVIEW.json'),
 'helper_pins':[pin(R/'runtime/package'/n) for n in ('case_worker.py','webdriver.py','race_probe.py','appearance_probe.py')],
 'checks':[
  {'id':'G01_ARCHIVE_AND_CANDIDATE','status':'PASS','finding':'Every frozen file and ZIP payload byte matches the manifest. ZIP has 30 entries: 29 payload files plus MANIFEST.json. Both 140-file app trees reconstructed from immutable QA65 136 and declared overlays; exactly JS late repaint guard and finite GET summary binding differ from QA747. Other 138 files and synthetic WebP are exact.'},
  {'id':'G02_NATIVE_SOURCE_SEMANTICS','status':'PASS','finding':'toCart retains native cart-set/refreshCart/cart-count/toast but repaints only while its original button remains inside main. Existing vssA_summary uses currentUserId via vslUid, refuses missing customer identity, returns native counts. No handler, commerce calculation, auth, role or policy implementation edited.'},
  {'id':'G03_NO_INSTALL_ENTRY','status':'PASS','finding':'Separate qa748-requests workflow and standard-library entry/coordinator/client. Existing image PHP/CGI/MySQL/Chrome/ChromeDriver only; no apt/pip/npm/browser/dependency installation. Old Windows inbox workflow with installations is not called. Exact code and previous measured capability receipt are separate from actual app runtime acceptance.'},
  {'id':'G04_FOUR_SEPARATE_DATABASES','status':'PASS','finding':'Four sequential case workers reconstruct fresh private sources and fresh MySQL datadir/DB per case. Baseline race receives old candidate; other three receive identical new candidate. Each runtime creates only its own random schema/user, checks fixture policies, and removes its owned processes/private tree. No system database/service or Timeweb access.'},
  {'id':'G05_AUTH_MAIL_AND_POLICY','status':'PASS','finding':'Bootstrap AST, both accepted auth SQL attachments, PHP observer, purpose-bound FIFO receiver and effective web-CGI preflight match QA747003 bytes. No seeded sessions/devices. Ordinary customer OTP and moderator password plus own OTP through native forms. Original owner/device policy remains BLOCKED and is neither weakened nor deployed.'},
  {'id':'G06_IMMEDIATE_RACE_INPUT','status':'PASS','finding':'Same probe for before/after: one genuine W3C pointer command with six zero-pause ticks; no wait, fetch or injected .click between inputs. Requires two trusted clicks, exactly one post-click cart-set and one count beginning after its response, cart click before count completion, and source-bound native callback toast. Stale render flag is sticky and starts only after actual native cart shell. Seven pure models reject ambiguous/absent overlap, untrusted input, missing callback and incomplete cart.'},
  {'id':'G07_SHORT_BUSINESS_REGRESSION','status':'PASS','finding':'Both race cases read actual native quote and actual cart SQL for customer32002/product32055 qty1 total1599. Baseline PASS is explicitly expected defect reproduction, never app correctness. No order button click; every case requires orders/items/checkouts/reserved_units all zero. QA747003 order evidence hash remains exact and is not promoted to new candidate order PASS.'},
  {'id':'G08_SUMMARY_ACCESS_CHECKS','status':'PASS','finding':'Only separate summary DB receives exact 73-byte business follow INSERT(32002,32001), after fresh rows/IDs checks. Native account link must generate the primary GET and visible shops=1. Fresh guest and staff-only customer identity are refused, other UID query remains own shops=1 against other SQL0, POST refused405 with Allow GET; no-store required. Missing private directive is separately reported BLOCKED_NATIVE_HEADER_CONTRACT_GAP and not mislabeled as PASS.'},
  {'id':'G09_APPEARANCE_AND_METRICS','status':'PASS','finding':'Exact independently reviewed helper checks all18 CSS/CSSOM/resource completion, native orders response, no loaders/errors, fonts, completed finite animations and four stable frames; screenshot pre/post geometry includes overflow/table scroll. Actual responsive 1280x900/390x844 verified, no physical-phone claim. Existing Today read retains ok/unavailable semantics; no metric schema/data fabricated. Approved green theme/reference remain BLOCKED.'},
  {'id':'G10_CLOSED_TEST_TRANSPORT','status':'PASS','finding':'Browser private profile uses fixed CONNECT proxy for the synthetic test host to owned IPv4 loopback, with owned SPKI exception. PHP disables external delivery/socket/process functions and URL opens; secrets are generated locally and not inherited from GitHub child environment. Native receiver only accepts the prior purpose/caller/recipient contracts. No host-wide kernel firewall or Chrome sandbox claim is made.'},
  {'id':'G11_EVIDENCE_AND_PRIVACY','status':'PASS','finding':'Public evidence uses finite path/error/numeric/boolean projections and private-field/email rejection; no raw bodies, cookies, passwords, OTPs, HTML or addresses. Masked screenshot generation is RAM-only before writing; geometry/mask overflow fails closed. Scenario JSON capped1.5MB, coordinator100KB, private logs1MB. Old 65536 control frame is not used by the new direct-file case runner.'},
  {'id':'G12_CLEANUP_AND_TIMEOUTS','status':'PASS','finding':'Termination skips long final browser observations and SQL audit. Browser DELETE timeout3, owned group TERM/KILL and bounded absence probe; constructor cleanup failure is retained, no lost instance becomes clean. Pure model of retained group returns false. Case execution180+cleanup60+forced10 gives1000s total before dispatch1400/workflow1500. Cleanup acceptance still requires measured runtime receipts.'}
 ],
 'findings_fixed_before_dispatch':[
  {'id':'RACE_AMBIGUOUS_COMPLETION_TIMING','finding':'Initial probe could associate an arbitrary completed cart-count with the click and finish before the native callback.','resolution':'Unique source-ordered cart-set/count, callback toast marker, cart-shell-gated sticky stale observation.','final_probe_sha256':'48fe641e2f3362586d7d33343dee21dc5e5933bc94953a3566807c736fd1cb11'},
  {'id':'BROWSER_CLEANUP_TIMEOUT_AND_CHILD_GROUP','finding':'Original50s DELETE/long observations exceeded35s worker grace, and driver-parent exit alone did not prove Chrome children stopped.','resolution':'Bounded3s DELETE, termination skip,60s grace, unconditional final kill of deliberately owned group, absence probe, constructor cleanup receipt.'},
  {'id':'OUTER_TIMEOUT_BEFORE_ALL_CASE_FINALIZERS','finding':'Original4*(300+60+10)=1480s exceeded outer1400s.','resolution':'180s case ceiling gives1000s plus400s dispatch overhead allowance; publisher has separate workflow margin.'},
  {'id':'APPEARANCE_STABLE_OVERFLOW_AND_NATIVE_RESPONSE','resolution':'Completed orders request gates readiness; overflow/table scroll included in stable and pre/post screenshot comparison.','evidence':'APPEARANCE-COMPONENT-REVIEW.json'},
  {'id':'BROWSER_DIAGNOSTIC_SCOPE_AND_PRIVACY','resolution':'Errors bounded to fixed enums and query-free safe paths, document observer scope explicit, separate session JS-log projection, same performance clock for click/resource comparison.','evidence':'WEBDRIVER-PRELIMINARY-FINDINGS.json'}
 ],
 'required_after_publication_before_request':['Root reads back the exact workflow/dispatch/coordinator/archive blobs and verifies bytes/SHA against this freeze.','Only the new qa748 regression request is used; baseline archive pins and new candidate remain unchanged.'],
 'required_actual_runtime_evidence':['Each effective web-CGI/mail preflight PASS and native source pins exact before/after.','Four independent fresh DB fingerprints and no order/reservation writes.','Before/after actual trusted overlap receipts; absence of overlap is BLOCKED.','Native summary-role and settled P59 results reported by their actual steps.','Measured browser groups/native private trees removed; any missing cleanup receipt is BLOCKED.'],
 'not_proven_by_this_gate':['Actual browser outcome or visual acceptance.','New candidate complete order chain (deliberately not repeated).','Original device-policy compatibility/deployment.','Approved green theme/exact visual reference or populated missing P59 sources.','Timeweb deployment/admission.'],
 'full_admission':'BLOCKED','Timeweb':'HOLD_UNCHANGED',
 'reviewer_actions':mechanical['reviewer_actions']
}
(I/'REGRESSION-PREEXECUTION-REVIEW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
md='''# QA74-8 — независимый gate перед короткой регрессией

**PASS — для точной заморозки четырёх изолированных сценариев без установок. Полный допуск остаётся BLOCKED, Timeweb — HOLD.**

Reviewer `/root/device` не автор кандидата, runtime или браузерных probes. Проверено исходное выполнение, ещё не фактический результат браузера. До request root должен прочитать опубликованные входы обратно и сверить их с этой заморозкой.

## Закреплённый комплект

| Вход | Значение |
|---|---|
| Основа | QA74-7 `2bf5173aaf7e85de7754b29c79cacfb7645771a2` |
| Предыдущий tree SHA-256 | `8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9` |
| Новый tree SHA-256 | `62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3` |
| ZIP | 254684 bytes; SHA-256 `7d7d89bc56f42448f4f99307f44a641e5d3a67cf3876f1489a4f3d1f49037f4b` |
| ZIP entries | 29 файлов payload + `MANIFEST.json` = 30 |
| Изменение приложения | Только `js/vs-shop.min.js` и `lib/VsPublicBrowse.php`; остальные138 native файлов совпадают |

Оба дерева140 восстановлены независимо из закреплённого136-file архива и заявленных overlays. Все строки manifest, размеры/SHA каждого member и локальные payload bytes совпадают. Исторический QA747003 JSON сохраняет SHA `e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9`.

## Что проверено

JS diff добавляет только `if(main.contains(b))` перед поздним repaint товара; cart-set, счётчик и toast сохраняются. Dispatcher diff добавляет только существующий GET `summary`. Native расчёт, PHP обработчики, авторизация и роли остаются прежними.

Новая обвязка использует уже существующие PHP/CGI, MySQL, Chrome и ChromeDriver. В ней нет установки пакетов или браузера. Старый Windows inbox с pip/WSL подготовкой не вызывается. Четыре отдельных worker получают свежие private datadir/DB: baseline race, новый race, summary и П59. При BLOCKED обычного сценария координатор продолжает остальные.

Baseline и новый race выполняют один W3C pointer request с двумя настоящими кликами без паузы между ними. Успех требует измеренного пересечения с единственной native цепочкой cart-set→cart-count→callback. Спокойный переход без пересечения остаётся BLOCKED. До исправления ожидается воспроизведение дефекта, обозначенное `FAIL_EXPECTED_BASELINE`; PASS этого теста не означает исправность старого приложения. После исправления требуется сохранённая корзина, qty1, total1599, native quote и SQL readback. Новые заказы не создаются; во всех четырёх БД orders/items/checkouts/reserved_units должны быть0.

Сводка проверяется через native account link, затем узкими чтениями от гостя, клиента и отдельного staff-only профиля. Одна подписка(32002,32001) в отдельной summary БД даёт собственный shops1 против другого UID shops0 и позволяет проверять реальное сохранение UID. Это бизнес-фикстура, не изменение доступа. Auth SQL, bootstrap, почтовый observer, закрытый FIFO и preflight совпадают с003. Код owner/device не запускается и не объявляется исправленным.

Оформление снимается только после18 CSS, CSSOM, ответа native orders, шрифтов, конечных анимаций и стабильной геометрии. Изображения маскируются в памяти; raw PNG/HTML/контакты не публикуются. Размеры1280×900/390×844 — responsive Chrome, не физический телефон. Зелёная тема и точный визуальный эталон остаются открытыми.

## Замечания, устранённые до запуска

Независимая сверка потребовала точной связи race timing с add callback, а не произвольным счётчиком; это исправлено. Проверка очистки теперь останавливает всю созданную группу ChromeDriver/Chrome и отдельно проверяет её отсутствие. Неудачная инициализация браузера сохраняет собственную квитанцию cleanup. DELETE ограничен3с, при SIGTERM длинные финальные наблюдения/SQL пропускаются. Четыре case ceilings180+60+10 дают1000с перед dispatch1400с и workflow1500с, поэтому финализаторам оставлен запас.

Семь чистых моделей probe проверили успешное пересечение, сохранение sticky stale, отсутствие пересечения, второй неоднозначный count, отсутствующий callback, пустую корзину и неподлинный click. Две модели cleanup подтвердили: если группа остаётся, cleanup=false. Это модели контракта, не браузерные результаты. Python AST всех9 файлов читается; источник, БД и браузер reviewer не запускал.

## Предел вывода

Фактические CGI/mail preflight, четыре свежие БД, native входы, timing, layout, HTTP/SQL и cleanup ещё должны прийти из отдельного запуска. Если окно гонки не затронуто или cleanup не подтверждён, соответствующий результат BLOCKED. Отсутствующий native `private` header учитывается отдельно от обязательного `no-store`; handler/common не менялись. Исторический заказ003 не выдаётся за новый заказ на новом кандидате.

Полные pins,12 проверок, исправленные findings и обязательные runtime receipts: [REGRESSION-PREEXECUTION-REVIEW.json](REGRESSION-PREEXECUTION-REVIEW.json). Независимые вычисления и модели: [REGRESSION-MECHANICAL-REVIEW.json](REGRESSION-MECHANICAL-REVIEW.json).
'''
md+='\nПроверено '+now.astimezone(ZoneInfo('Europe/Moscow')).strftime('%d.%m.%Y %H:%M:%S МСК')+'.\n'
(I/'REGRESSION-PREEXECUTION-REVIEW.md').write_text(md)
for p in I.glob('*.json'):json.loads(p.read_bytes())
(I/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(I.iterdir()) if p.is_file() and p.name!='SHA256SUMS.txt'))
print(json.dumps({'status':report['status'],'review':pin(I/'REGRESSION-PREEXECUTION-REVIEW.json')}))
