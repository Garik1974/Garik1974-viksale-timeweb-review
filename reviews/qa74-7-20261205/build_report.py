"""Final QA747 evidence report. Every run retains its own environment and facts."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib
R=Path(__file__).resolve().parent
def read(p):return json.loads((R/p).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):(R/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def status(b):return 'PASS' if b else 'BLOCKED'
def msk(s):return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=3))).strftime('%d.%m.%Y %H:%M:%S МСК') if s else 'не зафиксировано'
REPO='https://github.com/Garik1974/Garik1974-viksale-timeweb-review'
C=read('candidate/CANDIDATE-PINS.json')
names={'CUSTOMER_NATIVE_LOGIN_FORM':'Клиент: штатная форма','CUSTOMER_CLOSED_MAIL_PRECONDITION':'Клиент: закрытая доставка до отправки',
 'CUSTOMER_NATIVE_CODE_SEND':'Клиент: запрос кода','CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION':'Клиент: код, сессия и собственный me',
 'P55_NATIVE_STOREFRONT_AFTER_LOGIN':'П55: витрина после входа','P55_NATIVE_PRODUCT_ADD_TO_CART':'П55: товар и добавление в корзину',
 'P55_NATIVE_CART_AND_QUOTE':'П55: корзина, расчёт и элементы оформления','P55_NATIVE_COD_CHECKOUT':'П55: заказ при получении',
 'P55_NATIVE_CHECKOUT_CONFIRMATION':'П55: подтверждение заказа','P55_NATIVE_ORDER_VISIBLE':'П55: номер и статус в покупках',
 'STAFF_NATIVE_LOGIN_FORM':'Сотрудник: штатная форма','STAFF_CLOSED_MAIL_PRECONDITION':'Сотрудник: закрытая доставка до отправки',
 'STAFF_NATIVE_PASSWORD_AND_CODE_SEND':'Сотрудник: пароль и собственный код','STAFF_NATIVE_CODE_CHECK_AND_SESSION':'Сотрудник: код и защищённая сессия',
 'P59_NATIVE_SHOP_SCREEN':'П59: штатный раздел заказов','P55_P59_SAME_ORDER_NUMBER_AND_STATUS':'П55/П59: один номер и статус',
 'P59_NATIVE_GENERAL_SUMMARY':'П59: штатная сводка с доступностью источников'}
runs=[]
for run in ('001','002','003'):
    ep=f'evidence/{run}/QA747-EXECUTOR-RESULT.json'
    if not (R/ep).exists():continue
    E=read(ep);P=read('submission/EXECUTION-PUBLICATION.json' if run=='001' else f'runs/{run}/EXECUTION-PUBLICATION.json')
    A=read(f'evidence/{run}/ACTIONS-RECEIPT.json');B=E['browser'];N=E['native']
    same=(B.get('candidate_sha256')==N.get('sources',{}).get('candidate_tree_sha256')==C['candidate_tree_sha256']
          and N.get('source_after_run',{}).get('all_exact') is True and E.get('workflow_commit')==P['execution_commit'])
    rows=[]
    for i,x in enumerate(B['steps']):
        rows.append({'run':run,'id':x['step'],'title':names.get(x['step'],x['step']),'status':x['status'],
         'attempted':x.get('attempted',True),'finished_at_utc':x.get('finished_at_utc'),'finished_at_moscow':msk(x.get('finished_at_utc')),
         'facts':x.get('facts',{}),'observed_quote_http':x.get('observed_quote_http'),
         'observed_public_quote_contract':x.get('observed_public_quote_contract'),'reason':x.get('reason'),
         'exception_class':x.get('exception_class'),'minimum_next_step':x.get('minimum_next_step'),
         'primary_url':A['primary_url'],'evidence':ep,'json_pointer':f'/browser/steps/{i}',
         'execution_commit':P['execution_commit'],'candidate_tree_sha256':C['candidate_tree_sha256']})
    runs.append({'id':run,'E':E,'B':B,'N':N,'P':P,'A':A,'same':same,'rows':rows,'by':{x['step']:x for x in B['steps']},
     'input_receipt':'submission/INPUT-RECEIPT.json' if run=='001' else f'runs/{run}/INPUT-RECEIPT.json',
     'publication':'submission/EXECUTION-PUBLICATION.json' if run=='001' else f'runs/{run}/EXECUTION-PUBLICATION.json'})
assert runs and runs[0]['id']=='001'
main=next((x for x in runs if x['id']=='003'),runs[0]);E,B,N,P,A=(main[k] for k in ('E','B','N','P','A'))
by=main['by'];run=main['id'];same_all=all(x['same'] for x in runs)
def ok(*keys):return all(by.get(k,{}).get('status')=='PASS' for k in keys)
order=B.get('order') or {};db=N.get('database_postconditions',{});orders=db.get('orders',[]);counts=db.get('counts',{})
linked=bool(ok('CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION','STAFF_NATIVE_CODE_CHECK_AND_SESSION','P55_NATIVE_CART_AND_QUOTE',
 'P55_NATIVE_COD_CHECKOUT','P55_NATIVE_CHECKOUT_CONFIRMATION','P55_NATIVE_ORDER_VISIBLE','P55_P59_SAME_ORDER_NUMBER_AND_STATUS')
 and main['same'] and B.get('status')=='PASS' and N.get('status')=='PASS' and len(orders)==1
 and order.get('number')==orders[0].get('number') and order.get('status')==orders[0].get('status')=='new'
 and orders[0].get('pay')=='on_receipt' and counts=={'orders':1,'items':1,'checkouts':1,'reserved_units':1})
quote_run=None;quote={}
for x in reversed(runs):
    q=x['by'].get('P55_NATIVE_CART_AND_QUOTE',{});facts=q.get('facts',{}).get('public_quote_contract') or q.get('observed_public_quote_contract')
    if facts and (q.get('observed_quote_http')==200 or q.get('facts',{}).get('quote_http')==200):quote_run=x;quote=facts;break
summary_run=runs[0];summary_row=summary_run['by'].get('P59_NATIVE_GENERAL_SUMMARY',{});summary=summary_row.get('facts',{})
review=read('independent/FINAL-REVIEW.json') if (R/'independent/FINAL-REVIEW.json').exists() else {}
review_ok=review.get('status')=='PASS'
directions=[
 {'id':1,'title':'Расчёт П55','author':'quote','status':status(bool(quote) and N.get('route_probe',{}).get('status')=='PASS'),'scope':'Родной quote подключён в dispatcher; числовой контракт измерен. Прежняя остановка 404 устранена.','evidence':['quote/REPORT.md','quote/QUOTE-CONTRACT.json',f"evidence/{quote_run['id'] if quote_run else '001'}/QA747-EXECUTOR-RESULT.json"]},
 {'id':2,'title':'Родная панель П59','author':'panel','status':status(ok('P59_NATIVE_SHOP_SCREEN') and summary_row.get('status')=='PASS' and same_all),'scope':'Родные admin-dash/Legacy восстановлены. Orders и Today проверены с указанными первичками; полнота метрик отдельно открыта.','evidence':['panel/SOURCE-PINS.json','panel/COMPATIBILITY.json','evidence/001/QA747-EXECUTOR-RESULT.json',f'evidence/{run}/QA747-EXECUTOR-RESULT.json']},
 {'id':3,'title':'П55 после входа','author':'quote','status':status(ok('CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION','P55_NATIVE_STOREFRONT_AFTER_LOGIN')),'scope':'Штатная сессия, собственный me и инициализация VSL/VSS/root в чистом Chrome на закреплённой ревизии.','evidence':['readiness/RESULT-001.json',f'evidence/{run}/QA747-EXECUTOR-RESULT.json']},
 {'id':4,'title':'Оформление П55/П59','author':'panel','status':'BLOCKED','scope':'Исходные логотипы восстановлены; desktop/mobile и CSS измерены по прогонам. Два auth-ресурса, принятая зелёная тема и эталон отсутствуют.','evidence':['appearance/REPORT.md','appearance/MISSING-INPUTS.json','appearance/RUNTIME-RESOURCES.json']},
 {'id':5,'title':'Исходная политика нового устройства П59','author':'device','status':'BLOCKED','scope':'Native contract и отдельный draft подготовлены. Исполняемая исходная migration scope=device в проверенном комплекте не найдена; draft не включён в runtime.','evidence':['device/REPORT.md','device/FINDINGS.json','device/MAIL-PREFLIGHT-CONTRACT.json']},
 {'id':6,'title':'Сквозной заказ','author':'quote','status':status(linked),'scope':'Два native входа в раздельных сессиях, COD, П55/П59/SQL один номер/status/qty — только внутри одного указанного запуска. Быстрая навигация остаётся отдельным открытым дефектом.','evidence':['e2e/REPORT.md','STEP-MATRIX.json',f'evidence/{run}/QA747-EXECUTOR-RESULT.json']},
 {'id':7,'title':'Условия хостинга','author':'device','status':'PASS','scope':'Подготовлен один список шести прежних квитанций с критериями. Целевых условий закрыто 0/6, Timeweb HOLD.','evidence':['hosting/REQUIRED-TIMEWEB-RECEIPTS.json','independent/DEVICE-HOSTING-CROSS-REVIEW.json']},
 {'id':8,'title':'Независимая сверка','author':'device; cross-review panel','status':status(review_ok),'scope':'Сверка происхождения, хешей, среды, первичек, матриц и ограничений; PASS review не означает полный допуск кандидата.','evidence':['independent/FINAL-REVIEW.json','independent/DEVICE-HOSTING-CROSS-REVIEW.json']}
]
runmeta=[]
for x in runs:
    ee,bb,nn,pp,aa=(x[k] for k in ('E','B','N','P','A'))
    runmeta.append({'run':x['id'],'run_id':pp['run_id'],'execution_commit':pp['execution_commit'],'input_commit':pp['input_commit'],
     'results_commit':aa['results_commit'],'primary_url':aa['primary_url'],'evidence':f"evidence/{x['id']}/QA747-EXECUTOR-RESULT.json",
     'primary_sha256':sha((R/f"evidence/{x['id']}/QA747-EXECUTOR-RESULT.json").read_bytes()),
     'input_receipt':x['input_receipt'],'publication':x['publication'],'attachment_sha256':ee['attachment_sha256'],
     'status':ee['status'],'step_counts':bb['step_counts'],'scope':bb.get('run_scope','Native COD acceptance attempt'),
     'started_at_utc':ee['started_at_utc'],'finished_at_utc':ee['finished_at_utc'],'started_at_moscow':msk(ee['started_at_utc']),
     'finished_at_moscow':msk(ee['finished_at_utc']),'same_candidate_verified':x['same'],'candidate_tree_sha256':C['candidate_tree_sha256'],
     'environment':ee['environment'],'windows_version':ee.get('windows_version'),'chrome_version':bb.get('chrome_version'),
     'playwright_version':bb.get('playwright_version'),'native_environment':nn.get('environment'),
     'gateway_error_count':len(nn.get('gateway',{}).get('errors',[])),'native_source_after_run':nn.get('source_after_run'),
     'wsl_cleanup_ok':ee.get('wsl_cleanup_ok'),'chrome_job_cleanup_ok':ee.get('chrome_job_cleanup_ok'),'native_cleanup':nn.get('cleanup')})
dump('STEP-MATRIX.json',{'schema':'viksale.qa747.step-matrix/v2','candidate_tree_sha256':C['candidate_tree_sha256'],
 'main_order_run':run,'main_order_status':status(linked),'same_candidate_all_runs':same_all,'main_rows':main['rows'],
 'runs':[{'run':x['id'],'same_candidate':x['same'],'rows':x['rows']} for x in runs],
 'native_today_source_run':'001','cross_run_orders_combined':False,'Timeweb':'HOLD_UNCHANGED'})
dump('DIRECTION-MATRIX.json',{'schema':'viksale.qa747.direction-matrix/v2','candidate_tree_sha256':C['candidate_tree_sha256'],'rows':directions,'Timeweb':'HOLD_UNCHANGED'})
dump('CHECKLIST-QA74-7.json',{'schema':'viksale.qa747.checklist/v2','evidence_finished_at_utc':E['finished_at_utc'],
 'eight_directions':directions,'same_candidate_all_runs':same_all,'linked_order':status(linked),'linked_order_run':run,
 'native_fast_navigation_race':'BLOCKED_OPEN','default_device_policy':'BLOCKED','visual_acceptance':'BLOCKED',
 'target_gates_closed':0,'target_gates_required':6,'Timeweb':'HOLD','production_changes':False,'full_candidate_admission':'BLOCKED'})
dump('SOURCE-AND-INPUT-INDEX.json',{'schema':'viksale.qa747.source-and-input-index/v2',
 'baseline_results_commit':'19d21143d6f97b720732bd04b94f79b848591639','baseline_application_commit':'091b28cd09cf3536104310331c02996f45da9808',
 'candidate_commit':'d73ce56fdaad3289db40def536579aef23e077d8','candidate_tree_sha256':C['candidate_tree_sha256'],
 'candidate_manifest':'candidate/CANDIDATE-PINS.json','native_source_lineage':'panel/SOURCE-PINS.json','quote_source':'quote/SOURCE-PINS.json',
 'appearance_source':'appearance/SOURCE-PINS.json','synthetic_photo':'appearance/FIXTURE-PINS.json','runs':runmeta,
 'native_device_fixture':'draft only; never included or executed','mail_adapter_sha256':sha((R/'environment/native-observer.php').read_bytes()),
 'mail_receiver_sha256':sha((R/'environment/mail_receiver.py').read_bytes()),'Timeweb':'HOLD_UNCHANGED'})
dump('appearance/RUNTIME-RESOURCES.json',{'schema':'viksale.qa747.runtime-resources/v2','candidate_tree_sha256':C['candidate_tree_sha256'],
 'runs':[{'run':x['id'],'changed_static_assets':x['N'].get('gateway',{}).get('changed_static_assets',[]),'visual_checks':x['B'].get('visual_checks',[]),
 'screenshots':x['E'].get('screenshots',[]),'source':f"evidence/{x['id']}/QA747-EXECUTOR-RESULT.json"} for x in runs],
 'capture_pass_is_not_appearance_acceptance':True,'full_visual_acceptance':'BLOCKED'})
first_stop=next((x for x in main['rows'] if x['status']!='PASS' and x['attempted']),None)
nextrows=[{'id':'P55_FAST_NAVIGATION_RACE','status':'BLOCKED','required':'Корректное штатное поведение при быстрой навигации после toCart; исходный JS не изменён.',
 'source':'readiness/continuation003/REPORT.md','minimum_repeat':'Адресная гонка cart-set → поздний paintProd против перехода в корзину, с разрешённым source fix и новым pin; без повторения остальных наборов.'},
 {'id':'P55_ACCOUNT_SUMMARY_ROUTE','status':'BLOCKED','required':'Штатный GET /api/v7/shop/summary вернул404 в003; зафиксировать и подключить совместимый native контракт отдельным изменением с новым pin. Измеренный кандидат003 после проверки не менялся.','source':'quote/SUMMARY-ROUTE-GAP.json'},
 {'id':'P55_P59_ACCEPTED_APPEARANCE','status':'BLOCKED','required':'original-shell.css, theme-button.js, согласованный исходник зелёной темы и закреплённый desktop/mobile эталон.','source':'appearance/MISSING-INPUTS.json'},
 {'id':'P59_ORIGINAL_DEVICE_POLICY','status':'BLOCKED','required':'Родная executable migration scope=device и отдельная закрытая owner-code fixture/preflight, совместимые с exact guard.','source':'device/FINDINGS.json'},
 {'id':'P59_FULL_SUMMARY_SOURCES','status':'BLOCKED','required':'Родные источники/схемы для unavailable метрик; null не заменять фиктивными нулями.','source':'panel/REPORT.md'},
 {'id':'TIMEWEB_SIX_RECEIPTS','status':'BLOCKED','required':'Шесть прежних target receipts с критериями TW-01…TW-06. Только согласованное чтение.','source':'hosting/REQUIRED-TIMEWEB-RECEIPTS.json'}]
if first_stop:nextrows.insert(0,{'id':'MAIN_ORDER_FIRST_STOP','status':'BLOCKED','step':first_stop['id'],'reason':first_stop['reason'],
 'required':first_stop['minimum_next_step'],'source':first_stop['evidence'],'json_pointer':first_stop['json_pointer']})
dump('NEXT-STEPS.json',{'schema':'viksale.qa747.next-steps/v2','candidate_tree_sha256':C['candidate_tree_sha256'],
 'preserve_confirmed_runs':True,'full_prior_suites_to_repeat':[],'rows':nextrows,'Timeweb':'HOLD_UNCHANGED'})
env=N.get('environment',{})
report=f'''# QA74-7 · Закреплённый кандидат Магазина П55/П59

**Сквозной заказ: {status(linked)} (прогон {run}). Полный допуск кандидата: BLOCKED. Timeweb: HOLD без изменения.**

Восстановлены согласованные родные зависимости и подключён существовавший обработчик расчёта. Все наблюдения ниже привязаны к одному дереву приложения; каждый запуск использует отдельную свежую синтетическую БД и собственные чистые сессии. Заказ и его статус не собираются из разных прогонов. Исходная политика нового устройства, принятая зелёная тема и быстрая навигация П55 остаются открытыми.

## Среда, время и закрепление

- Candidate commit: **`d73ce56fdaad3289db40def536579aef23e077d8`**. Дерево приложения SHA-256: **`{C['candidate_tree_sha256']}`**, {C['file_count']} файлов. Отдельная синтетическая WebP добавляет один runtime pin.
- Основной запуск заказа: [Actions {P['run_id']}]({REPO}/actions/runs/{P['run_id']}), точный checkout **`{P['execution_commit']}`**. Входы: **`{P['input_commit']}`**.
- Время основного запуска: **{msk(E['started_at_utc'])} — {msk(E['finished_at_utc'])}**. Task ID сохраняет дату начала работ 05.12; фактическое время после полуночи подписано 06.12 МСК.
- Windows `{E.get('windows_version')}`, Chrome **{B.get('chrome_version')}**, Playwright **{B.get('playwright_version')}**; PHP **{N.get('mail_preflight',{}).get('php')}**, web SAPI **{N.get('mail_preflight',{}).get('sapi')}**, MySQL **{env.get('mysql')}**. Полные capabilities — [в первичке](evidence/{run}/QA747-EXECUTOR-RESULT.json), `/native/environment` и `/native/mail_preflight`.
- Свежие Windows VM и owned WSL1, loopback HTTPS/БД, два пустых browser context. Production-данные и подготовленные сессии отсутствуют. Application/source pins после каждого запуска: **{status(same_all)}**.

[Индекс источников, всех сред и входов](SOURCE-AND-INPUT-INDEX.json), [закрепление кандидата](candidate/CANDIDATE-PINS.json), [матрица всех шагов](STEP-MATRIX.json). База приложения — `091b28cd09cf3536104310331c02996f45da9808`; результаты QA74-6 — `19d21143d6f97b720732bd04b94f79b848591639`.

## Восемь направлений и исполнители

До трёх субагентов одновременно, работа в три волны и раздельных каталогах. Координатор отвечает за сборку среды, публикацию и сведение первичек. [Распределение файлов и стендов](ASSIGNMENTS.json).

| № | Направление / исполнитель | Итог | Доказанная область и граница |
|---|---|---|---|
'''
for d in directions:report+=f"| {d['id']} | {d['title']} · `{d['author']}` | **{d['status']}** | {d['scope']} |\n"
report+='''
[Матрица направлений](DIRECTION-MATRIX.json) и [запись чек-листа](CHECKLIST-QA74-7.json) содержат ссылки на доказательства. Основной reviewer device не писал кандидат и runtime; panel отдельно проверил чужие device/hosting, а собственное оформление не выдаёт за независимую проверку.

## Что изменено в кандидате

| Файл | Изменение | SHA-256 |
|---|---|---|
'''
for c in C['changes']:report+=f"| `{c['path']}` | {'узкая интеграция маршрутов' if c['operation']=='replace' else 'точные родные байты'} | `{c['sha256']}` |\n"
report+='''
`VsPublicBrowse.php`: добавлены POST `quote`, GET `checkout-info` и прямые GET/HEAD страницы корзины/подтверждения. Расчёт, checkout и бизнес-правила уже присутствовали в закреплённом исходнике; они не переписаны. Method/CSRF/body bound/auth/ownership/idempotency сохранены. Отдельного Origin equality guard в native quote нет; его наличие не заявляется. [Контракт](quote/QUOTE-CONTRACT.json), [patch](quote/QA747-P55-ROUTING.patch).

`admin-dash.php`, `VsDashLegacy.php` и два PNG восстановлены без изменения байтов из `COPY-VikSale@00d76fdd0c078e675ad673cdfffe02339e819c48`. Основание — закреплённая цепочка QA65 → QA33 → original source; пять общих зависимостей совпали с full136. Версия Доски не использована. [Происхождение](panel/SOURCE-PINS.json), [совместимость](panel/COMPATIBILITY.json), [ресурсы](appearance/SOURCE-PINS.json).

WebP для URL commerce seed — отдельная геометрическая тестовая фикстура. Она не является оригинальным изображением товара или эталоном дизайна. [Pin и генератор](appearance/FIXTURE-PINS.json).

## Прогоны: история сохранена

| Прогон | МСК: начало — конец | Функциональные шаги | Checkout commit / назначение |
|---|---|---|---|
'''
for m in runmeta:report+=f"| [{m['run']}]({m['primary_url']}) | {m['started_at_moscow']} — {m['finished_at_moscow']} | {m['step_counts']['PASS']} PASS / {m['step_counts']['BLOCKED']} BLOCKED | `{m['execution_commit']}` · {m['scope']} |\n"
report+='''
**001:** оба штатных входа, инициализация П55, quote HTTP 200 и родные Orders/Today П59 подтверждены. UI корзины остановился на отсутствии кнопки заказа. Numeric projection ещё не сохранялась; её не реконструируют. Checkout не выполнялся, все четыре счётчика заказа — 0. Снимки П59 показывают неприменившееся базовое оформление, П55 desktop — ещё пустой main. Capture PASS не является визуальной приёмкой. [Независимая сверка 001](independent/PRIMARY-001-REVIEW.json).

**002:** короткая диагностика только до корзины П55 и стилей Orders П59, с необходимыми новыми native входами. Checkout, Today и screenshots намеренно исключены. Сохранены числовой quote и TypeError `vs-shop.min.js:210:226`, caller `209:15`; контейнер `[data-co]` отсутствует. П59: 18/18 stylesheet в ответе/DOM и 18 читаемых CSSOM; core 333 правила, shop 217, оба HTTP 200 / text/css с точными SHA. У пяти базовых CSS П55 — ERR_PROXY_CONNECTION_FAILED; пять generic gateway errors сохраняются как отдельное ограничение, их общая причина не объявлена доказанной. [Сверка 002](independent/DIAGNOSTIC-002-RESULT-REVIEW.json), [разбор CSS](appearance/RUNTIME-002-DIAGNOSIS.json).

**003:** продолжение одного заказа с наблюдаемым завершением native добавления товара и повтором проблемных captures. Уже доказанная Today не повторяется. Исходный кандидат, БД-контракт, роли, mail receiver и политика входа сохранены. Прежние подтверждённые QA71, 170 HTTP, Chrome A/B и конкурентный набор QA743 целиком не повторялись.

## Основная цепочка одного заказа

Для каждой строки [STEP-MATRIX](STEP-MATRIX.json) хранит run, immutable source URL и JSON pointer. Флаг attempted взят из первички; отсутствие заказа в 001 не означает скрытую попытку checkout.

| Шаг | Итог | Время МСК / остановка |
|---|---|---|
'''
for row in main['rows']:report+=f"| {row['title']} | **{row['status']}** | {row['finished_at_moscow']}"+(f" · `{row['reason']}`" if row['reason'] else '')+(' · не выполнялся' if not row['attempted'] else '')+' |\n'
report+=f'''
Числовой quote, источник **{quote_run['id'] if quote_run else 'не получен'}**: `{json.dumps(quote,ensure_ascii=False,separators=(',',':'))}`.

Заказ браузера: `{json.dumps(order,ensure_ascii=False,separators=(',',':'))}`. SQL-проекция в той же БД: `{json.dumps(orders,ensure_ascii=False,separators=(',',':'))}`. Счётчики: `{json.dumps(counts,separators=(',',':'))}`.

Сквозной **{status(linked)}** требует обычного UI checkout, подтверждения, карточки покупок П55, карточки П59, одного номера/status и ровно одной строки/позиции/checkout/зарезервированной единицы в той же свежей БД. Оплата — `on_receipt`; платёжный provider и реальный платёж не вызываются. Первый фактический stop основного запуска: **{first_stop['id'] if first_stop else 'не зафиксирован в необходимых шагах'}**. [Первичка](evidence/{run}/QA747-EXECUTOR-RESULT.json), [Actions receipt](evidence/{run}/ACTIONS-RECEIPT.json), [контракт приёмки](e2e/ACCEPTANCE-CONTRACT.json).

В 003 JavaScript errors: **0**, gateway errors: **0**, native pins: **141/141 точны**; Chrome/WSL и приватные данные очищены. При этом полный browser trace содержит 175 ответов и три HTTP404: два известных auth-ресурса и дополнительный `GET /api/v7/shop/summary`. Последний не помешал карточкам заказа, но остаётся открытым маршрутом кабинета. Его не скрывают за 16 PASS выбранной цепочки. Gateway сохраняет100/175 строк с явным флагом усечения; browser HTTP и lifecycle не усечены. [Контракт и пробел summary](quote/SUMMARY-ROUTE-GAP.json).

### Сводка П59

Родная Today подтверждена отдельно в **001**, на том же приложении. Safe facts: `{json.dumps(summary,ensure_ascii=False,separators=(',',':'))}`. Доступно `reg_today=2`; десять источников возвращают `unavailable`/`null`. Они не заменены фиктивными нулями. `orders_today` читает оплаченные `vs_orders`; COD этого сценария проверяется отдельно в `vs_biz_orders`. Успешный контракт сводки не доказывает полноту всех разделов или показателей полной панели.

## Почему менялась тестовая обвязка

Инициализация теперь наблюдается через request/requestfinished/requestfailed, DOMContentLoaded, readyState и VSL/VSS/root. Старое событие response само по себе не доказывает получение тела ресурса. Контролируемый idle TCP/TLS повтор подтвердил блокировку accept-loop прежнего сервера; handshake перенесён в bounded worker. Это не ретроспективное доказательство причины QA74-6/002. [Минимальный TLS повтор](readiness/TLS-ACCEPT-REPRO.json).

После cart-set native `setQty` ещё ждёт refreshCart → GET cart-count → paintStep; затем `ACT.toCart` вызывает paintProd без проверки текущего маршрута. Ранний переход в корзину допускает перерисовку карточки поверх её контейнера. Этот механизм подтверждён исходником и согласуется с остановкой 002; сам момент удаления контейнера в 002 не записан, поэтому причинная последовательность остаётся source-supported объяснением. В 003 сценарий ждёт видимую native detail-ссылку на корзину, количество «1 шт» и исчезновение toCart, после чего нажимает штатную ссылку. Бизнес-JS не меняется. **Гонка быстрой навигации остаётся открытой**; успешная последовательность с завершённым UI не является исправлением этого дефекта. [Source trace и барьер](readiness/continuation003/REPORT.md).

Существующий `Idempotency-Key` штатного UI передаётся в CGI без генерации нового ключа. Для карточки П59 устранена неоднозначность двух native заголовков. До запуска независимая проверка исправила переполнение evidence frame, затем canonical-redirect проверку и CSP-совместимое ожидание стилей. Непригодные заморозки не запускались. [Предварительные проверки](independent/PRE-EXECUTION-REVIEW.json), [замечания 003](independent/PREEXEC-003-FINDINGS.json).

В 003 явная очередь приёма собственного proxy/gateway увеличена до 128, добавлены ограниченные категории gateway errors. Контролируемый Linux тест при намеренной паузе accept дал 6/40 соединений для default queue5 и 40/40 для queue128. Это проверка ёмкости очереди, **не доказательство причины прежних отказов** и не замена Windows/WSL наблюдению. [Повтор](transport/CONNECT-BACKLOG-REPRO.json), [окончательные входы](runs/003/INPUT-RECEIPT.json).

## Входы, роли и почта

Adapter/FIFO/preflight и fixture policy совпадают с принятой QA74-6/002. До отправлений web-CGI подтверждает закрытый synthetic allowlist и отказ вне назначения до транспорта, отключённые внешние mail/socket/curl/process функции, URL fopen/include и sendmail. Приёмник — private FIFO. Адреса, OTP, пароль, cookies и session values не экспортируются. Host-wide kernel firewall не заявлен.

П59 использует **явно закреплённую policy sec_dev_code=0, setup_mode=0, moderator, активный пропуск, пароль и собственный обязательный OTP**. Это ограниченный результат данной policy, без обхода входа и расширения прав. Исходная owner-device policy остаётся BLOCKED: native код пишет scope=device, а найденный ENUM не допускает это значение. Исполняемая исходная migration в проверенных архивах и exact lineage не найдена; отсутствие не объявляется глобальным. Проект фикстуры и owner-code preflight не интегрирован и не выполнялся.

Штатный код Владельцу **заменяет** собственный login OTP сотрудника в этой ветке; это другой native caller. Login alert не принимается за код. Родной условный SQL-рецепт `users.email_verified_at DATETIME NULL` найден в П47 как закомментированный ALTER; он поддерживает контракт прежней синтетической фикстуры, но не выдан за полную исполняемую migration. [Разбор](device/REPORT.md), [независимая проверка](independent/DEVICE-HOSTING-CROSS-REVIEW.json).

## Оформление и мобильный экран

Опись подтверждает 12/12 прямых CSS/JS П55 и 47/47 П59. Два восстановленных логотипа и synthetic WebP измерены по MIME/байтам/SHA. [Опись](appearance/RESOURCE-MATRIX.json), [ресурсы всех запусков](appearance/RUNTIME-RESOURCES.json).

Снимки доступны для desktop 1280×900 и mobile 390×844, с измерением root/overflow/CSS variables. Контактные поля/тексты и footer маскируются; розовые прямоугольники — privacy masks, DOM и тема не перекрашиваются. В 001 capture завершился, но оформление П59 явно некорректно; в 002 CSSOM П59 загрузился, новых PNG не было.

В 003 П55 desktop содержит заголовок, завершённую ленту и карточку тестового товара. П59 применяет 18/18 CSS, но его desktop кадр ещё показывает «Загружаем…»; последующая проверка карточки заказа выполнена отдельно после снимков. На mobile П59 видна полоса sidebar около112px поверх части содержимого. Возможный переход после resize не объявляется доказанной причиной без измерения; overflow0 не равен полноценной мобильной приёмке. `rendering_status=PASS` здесь ограничен CSS/readiness. [Снимки и визуальные пределы003](appearance/RUNTIME-003-DIAGNOSIS.json).

**Полная визуальная приёмка BLOCKED:** отсутствуют `assets/auth-original/original-shell.css`, `assets/auth-original/theme-button.js`, согласованный исходник принятой зелёной темы и закреплённый визуальный эталон. Родные акценты найденного CSS сиреневые; зелёный статус не является зелёной темой. [Точные источники и пробелы](appearance/MISSING-INPUTS.json).

## Условия Timeweb и следующие входы

**Timeweb HOLD; 0/6 обязательных целевых условий закрыто.** Новых live-проб, установок, production-изменений, внешних писем и платежей в QA74-7 нет. Настройка в панели не приравнена к фактическому web worker.

Единственный список — [REQUIRED-TIMEWEB-RECEIPTS](hosting/REQUIRED-TIMEWEB-RECEIPTS.json): TW-01 effective web-PHP/worker; TW-02 Board loader/principal/rights; TW-03 Shop source/factory/target binding; TW-04 полный scoped реестр consumers; TW-05 закрытый целевой mail route и external deny; TW-06 before/backup/after/rollback. Для каждого указаны необходимые поля, источник, охват, критерий и минимальное согласованное чтение. В поддержку ничего не отправлено. [Независимая сверка шести условий](independent/DEVICE-HOSTING-CROSS-REVIEW.json).

[NEXT-STEPS](NEXT-STEPS.json) сохраняет первый актуальный stop, быструю навигацию, недостающие visual/device inputs, источники метрик и шесть hosting receipts. [Итоговая независимая сверка](independent/FINAL-REVIEW.json), [запись журнала](BUILD-JOURNAL-ENTRY.md), [опись артефактов](ARTIFACT-MANIFEST.json).
'''
(R/'QA74-7-REPORT.md').write_text(report)
journal=f'''\n\n## QA74-7 · {msk(E['finished_at_utc'])} · закреплённый Магазин П55/П59

Сквозной заказ **{status(linked)}** в одном запуске {run}; полный допуск **BLOCKED**, Timeweb **HOLD**. Candidate tree `{C['candidate_tree_sha256']}`: 140 файлов и отдельная synthetic media fixture. Execution `{P['execution_commit']}`, Actions {P['run_id']}. [Отчёт](../qa74-7-20261205/QA74-7-REPORT.md), [матрица всех прогонов](../qa74-7-20261205/STEP-MATRIX.json), [источники](../qa74-7-20261205/SOURCE-AND-INPUT-INDEX.json).

- Подключены родные quote/checkout-info и cart/done в dispatcher; восстановлены два PHP П59 и два логотипа из exact source lineage. Board-вариант не подставлялся; бизнес-правила и auth guards сохранены.
- 001: 12 PASS/5 BLOCKED, quote200, оба входа/витрина/родная сводка; заказ не создан. 002: 11 PASS/1 BLOCKED, измеренный quote1599, точная JS-позиция и CSSOM18/18 П59; checkout вне области диагностики.
- 003 продолжает необходимую цепочку после наблюдаемого native завершения добавления, без повторного Today. Прежние первички сохранены; application candidate не менялся между прогонами.
- Order reference `{order.get('number','NOT_CREATED')}`, safe counts `{counts}`. Один номер не собирается из разных БД/прогонов. Фикстура staff policy прежняя явная sec_dev_code=0; default owner-device остаётся BLOCKED.
- Быстрая навигация П55 остаётся открытым native race; ожидание завершения UI не является исправлением JS. Пределы TLS/backlog повторов указаны; причина старых остановок задним числом не заявляется.
- Оформление/зелёная тема, исходная device migration и дополнительный GET /api/v7/shop/summary404 открыты. Mobile П59 показывает частичное перекрытие sidebar; capture/CSS PASS не заменяет визуальную приёмку. Независимая сверка выполнена по первичкам и source pins; 6 hosting условий неизменны, 0 закрыты.
- Production/Timeweb изменений, внешней почты и платежей нет; секреты не экспортированы. [Чек-лист](../qa74-7-20261205/CHECKLIST-QA74-7.json), [следующие входы](../qa74-7-20261205/NEXT-STEPS.json).
'''
(R/'BUILD-JOURNAL-ENTRY.md').write_text(journal)
before=(R/'publication/JOURNAL-BEFORE.md').read_bytes();assert b'## QA74-7 ' not in before
after=before+journal.encode();(R/'publication/BUILD-JOURNAL-QA72.md').write_bytes(after)
dump('JOURNAL-APPEND-RECEIPT.json',{'schema':'viksale.qa747.journal-append/v2','target':'reviews/qa72-main32-20261205/BUILD-JOURNAL-QA72.md',
 'prefix_bytes':len(before),'prefix_sha256':sha(before),'appended_bytes':len(journal.encode()),'appended_sha256':sha(journal.encode()),
 'combined_bytes':len(after),'combined_sha256':sha(after),'prefix_preserved_byte_exact':True,'duplicate_stage_entry':False})
print(json.dumps({'main_order_run':run,'linked_order':status(linked),'same_candidate_all_runs':same_all,'runs':len(runs),'main_steps':len(main['rows']),
 'report_bytes':len(report.encode()),'independent_final':status(review_ok)}))
