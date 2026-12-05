"""Independent read-only review of the completed narrow diagnostic002."""
import json,hashlib,re
from datetime import datetime,timezone,timedelta
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def size(v):return len(json.dumps(v,ensure_ascii=True,separators=(',',':')).encode())
raw=(R/'evidence/002/QA747-EXECUTOR-RESULT.json').read_bytes();E=json.loads(raw);B=E['browser'];N=E['native']
I=read(R/'runs/002/INPUT-RECEIPT.json');pre=read(O/'PRE-DIAGNOSTIC-002-REVIEW.json');remote=read(O/'DIAGNOSTIC-002-REMOTE-READBACK.json')
assert sha(raw)==remote['result']['sha256']=='6a307cc24ab19fb9368eace22a6424980919b7852f64931857825aa91ebd422e'
assert len(raw)==remote['result']['bytes']==153774 and gitsha(raw)==remote['result']['git_blob']
assert remote['workflow']['id']==47570067021 and remote['workflow']['status']=='completed'
assert remote['workflow']['head_sha']==E['workflow_commit']=='eac5f5b64fbbc2a81fbf3b7a16ec37a416ffe1cb'
assert remote['execution_inbox']['sha256']==I['inbox_sha256']==pre['inbox_sha256']
for x in remote['execution_inputs']:
    b=(R/'runs/002'/Path(x['path']).name).read_bytes()
    assert len(b)==x['bytes'] and gitsha(b)==x['git_blob'] and sha(b)==I['input_files'][Path(x['path']).name]['sha256']
assert E['attachment_sha256']==pre['attachment']['sha256']==I['input_files']['qa747-attachment.zip']['sha256']
assert B['candidate_sha256']==N['sources']['candidate_tree_sha256']==pre['candidate_tree_sha256']
assert N['source_after_run']=={'files':141,'all_exact':True,'compared_to':'QA747_NATIVE_CANDIDATE_PLUS_EXPLICIT_SYNTHETIC_MEDIA'}
assert N['native_http']['all_source_pins_match'] and N['native_http']['unknown_includes']==N['native_http']['fatal_requests']==0
assert N['native_http']['requests']==len(N['native_http']['traces'])==35 and not N['native_http']['traces_truncated']
assert E['diagnostic_only'] and E['candidate_unchanged_from_qa747_001'] and E['screenshots']==[] and B['visual_checks']==[]
assert not B['cod_checkout_executed'] and not B['same_order_acceptance_executed'] and B['order'] is None
assert E['status']==B['status']=='BLOCKED' and N['status']=='PASS' and E['browser_exit_code']==2 and E['native_exit_code']==0
steps={s['step']:s for s in B['steps']}
assert list(steps)==pre['diagnostic_steps'] and len(steps)==12 and B['step_counts']=={'PASS':11,'BLOCKED':1}
assert [k for k,s in steps.items() if s['status']=='BLOCKED']==['P55_NATIVE_CART_AND_QUOTE']
q=steps['P55_NATIVE_CART_AND_QUOTE'];facts=q['observed_public_quote_contract']
assert q['observed_quote_http']==200 and q['exception_class']=='TimeoutError'
assert facts=={'groups':1,'selected_synthetic_pid':32055,'selected_quantity':1,
 'totals':{'n':1,'items_full':1599,'disc':0,'promo':0,'delivery':0,'total':1599},
 'quote_id_shape_valid':True,'private_service_fields_absent':True,'cod_available':True,'stage':2}
assert any(t['path']=='/api/v7/shop/quote' and t['status']==200 and t['customer_authenticated'] for t in N['native_http']['traces'])
assert not any(x['path'] in ('/api/v7/shop/checkout','/api/v7/shop/checkout-info') for x in B['http_observations'])
assert not any(x['actor']=='staff' and x['path']=='/admin2/api/dash' and x['action']=='today' for x in B['http_observations'])
assert N['database_postconditions']['counts']=={'orders':0,'items':0,'checkouts':0,'reserved_units':0}
assert N['database_postconditions']['orders']==[]
dom={x['actor']:x for x in B['native_dom_diagnostics']};customer=dom['customer']['facts'];staff=dom['staff']['facts']
assert not customer['cart_container_present'] and not customer['cart_markup_present'] and customer['order_button_count']==customer['visible_order_buttons']==0
assert all(customer['VSL_functions'].values())
errors=B['script_error_diagnostics'];assert len(errors)==1 and errors[0]['name']=='TypeError'
assert errors[0]['category']=='UNCLASSIFIED' and errors[0]['frames']==[{'path':'/js/vs-shop.min.js','line':210,'column':226},{'path':'/js/vs-shop.min.js','line':209,'column':15}]
assert errors[0]['phase']=='P55_NATIVE_CART_AND_QUOTE'
failed=[x for x in B['readiness_lifecycle'] if x['event']=='requestfailed' and x.get('failure_category')=='net::ERR_PROXY_CONNECTION_FAILED']
failed_paths=[x['path'] for x in failed]
assert len(failed)==5 and failed_paths==['/assets/home-a.min.css','/assets/vs-ui.min.css','/assets/vs-unified-style.min.css','/assets/vs-lk-core.min.css','/assets/css/vs-site38.min.css']
assert {x['path'] for x in customer['stylesheets'] if x['error']=='SecurityError'}==set(failed_paths)
staff_sheets=[x for x in staff['stylesheets'] if x['path']]
assert len(staff_sheets)==18 and all(x['rules']>0 and x['error'] is None and not x['disabled'] for x in staff_sheets)
doc=B['protected_document_stylesheets'];assert doc['http']==200 and not doc['raw_html_exported']
assert len(doc['expected_stylesheets'])==18 and all(x['literal_path_occurrences']==x['link_tag_occurrences']==1 for x in doc['expected_stylesheets'])
assert set(x['path'] for x in doc['expected_stylesheets'])==set(x['path'] for x in staff_sheets)
assert B['console_error_categories']==[]
css=[x for x in N['gateway']['changed_static_assets'] if x['path'].endswith('.css')]
assert len(css)==2 and all(x['status']==200 and x['static']['content_type']=='text/css' for x in css)
assert N['gateway']['errors']==['BOUNDED_GATEWAY_FAILURE']*5
assert N['gateway']['requests']==163 and len(N['gateway']['rows'])==100 and N['gateway']['rows_truncated']
assert not B['http_observations_truncated'] and not B['readiness_lifecycle_truncated']
assert N['evidence_retention']['gateway_rows_removed']==N['evidence_retention']['native_trace_rows_removed']==0
assert N['fixture']['staff_role']=='moderator' and not N['fixture']['additional_owner_device_challenge'] and not N['fixture']['setup_mode']
assert N['mail_preflight']['status']=='PASS' and N['mail_receiver']['accepted_by_purpose']=={'auth_code':1,'login_code':1}
assert N['mail_receiver']['protocol_errors']==0 and not N['mail_receiver']['relay'] and not N['mail_receiver']['forwarding']
assert E['wsl_cleanup_ok'] and E['chrome_job_cleanup_ok'] and N['cleanup']['completed']
assert all(E[k]==0 for k in ('timeweb_requests','external_mail_sent','real_payments'))
assert not E['production_data_used'] and not E['seeded_sessions'] and not E['provider_questions_sent']
assert B['closed_browser_transport']['forwarded_nonloopback']==0
forbidden={'code','otp','password','staffPassword','customerLogin','staffLogin','cookie','cookies','session_id','session_data','session_token','authorization','csrf','headers','request_body','response_body','stack','message'}
def privacy(v):
    if isinstance(v,dict):
        for k,x in v.items():assert k not in forbidden,k;privacy(x)
    elif isinstance(v,list):
        for x in v:privacy(x)
    elif isinstance(v,str):assert not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',v)
privacy(B);privacy(N)
when=datetime.now(timezone.utc)
msk=lambda s:datetime.fromisoformat(s).astimezone(timezone(timedelta(hours=3))).isoformat()
rows=[
 {'id':'EXACT_PUBLISHED_INPUT_RESULT','status':'PASS','finding':'Result, workflow head, exact execution input blobs and inbox independently read back; same candidate and141 runtime pins exact.'},
 {'id':'NARROW_DIAGNOSTIC_SCOPE','status':'PASS','finding':'12steps11PASS/1BLOCKED. No checkout, same-order, Today or screenshots executed. Native logins used only as prerequisites.'},
 {'id':'QUOTE_BACKEND_CONTRACT','status':'PASS','finding':'POST quote200; one32055 item×1;1599 subtotal and total,zero discount/promo/delivery;stage2;CODavailable;public-field contract valid.'},
 {'id':'CART_UI','status':'BLOCKED','finding':'No cart container/markup/order button at stop; customer TypeError at pinned vs-shop.min.js210:226 and209:15. Raw message/category beyond UNCLASSIFIED not available.'},
 {'id':'P59_CSS_LOAD_002','status':'PASS','finding':'18native CSS references in protected document and18readable CSSOM sheets; two pinned dashboard CSS bodies200 text/css. Does not prove green-theme visual acceptance or retroactively repair001screenshots.'},
 {'id':'P55_STYLES_TRANSPORT','status':'BLOCKED','finding':'Five base stylesheets ERR_PROXY_CONNECTION_FAILED, their CSSOM reads SecurityError. Five generic gateway failures recorded; exact common cause not measured.'},
 {'id':'COD_AND_SAME_ORDER','status':'BLOCKED','finding':'Intentionally outside diagnostic scope; orders/items/checkouts/reserve0. No success can be inferred from quote.'},
 {'id':'LOCAL_MAIL_SOURCE_CLEANUP','status':'PASS','finding':'One native customer/staff FIFO code each,no external forwarding;141exact sources;owned runtime cleanup confirmed.'},
 {'id':'ORIGINAL_DEVICE_AND_TIMEWEB','status':'BLOCKED','finding':'Default owner device policy not covered; same explicit staff policy. TimewebHOLD,no hosting requests.'},
]
result={'schema':'viksale.qa747.independent-diagnostic002-result-review/v1','status':'PASS_REVIEW_WITH_ACCEPTANCE_BLOCKED',
 'reviewer':'/root/device','checked_at_utc':when.isoformat(),'checked_at_moscow':when.astimezone(timezone(timedelta(hours=3))).isoformat(),
 'run_id':47570067021,'result_commit':remote['result_commit'],'execution_commit':E['workflow_commit'],'workflow_conclusion':remote['workflow']['conclusion'],
 'result':remote['result'],'candidate_tree_sha256':B['candidate_sha256'],'attachment_sha256':E['attachment_sha256'],
 'period_moscow':{'started':msk(E['started_at_utc']),'finished':msk(E['finished_at_utc'])},
 'rows':rows,'step_counts':B['step_counts'],'measured_quote':facts,'script_error':errors[0],
 'cart_dom_flags':{k:customer[k] for k in ('cart_container_present','cart_markup_present','order_button_count','visible_order_buttons','cart_group_count','summary_markup_present')},
 'P59_stylesheets':staff_sheets,'P55_stylesheet_transport_failures':failed,'generic_gateway_failures':N['gateway']['errors'],
 'observation_limits':{'gateway_rows_retained':100,'gateway_requests':163,'gateway_rows_truncated':True,
   'native_traces_retained':35,'native_traces_truncated':False,'browser_http_truncated':False,'lifecycle_truncated':False,
   'native_payload_bytes':size(N),'browser_payload_bytes':size(B),'script_error_raw_message_not_recorded':True,
   'CSSOM_success_not_visual_acceptance':True,'no_new_images':True},
 'source_inference':{'status':'INFERENCE_ONLY','finding':'The pinned source at210:226 is near box.innerHTML; together with missing container this supports a DOM/render failure hypothesis. Raw TypeError wording and exact causal interleaving were not captured.'},
 'scope_preserved':True,'privacy_projection_check':'PASS','final_matrix_review':'PENDING_ROOT_ARTIFACTS','original_device_policy':'BLOCKED','Timeweb':'HOLD_UNCHANGED'}
(O/'DIAGNOSTIC-002-RESULT-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
table='\n'.join('| '+r['id']+' | '+r['status']+' | '+r['finding']+' |' for r in rows)
md=f'''# QA74-7 — независимая сверка результата диагностики002

**Первичка002 подтверждена. Расчёт backend — PASS; UI корзины, сквозной заказ и визуальная приёмка остаются BLOCKED.** Время проверки: **{result['checked_at_moscow']} МСК**.

## Закрепление

- Run[47570067021](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47570067021), independently completed/failure,attempt1,head `{E['workflow_commit']}`.
- Result commit `{remote['result_commit']}`; SHA-256 `{sha(raw)}`,153774байт. [Закреплённая квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/{remote['result_commit']}/{remote['result']['path']}). GitHub содержимое совпало с локальным.
- Кандидат `{B['candidate_sha256']}`; attachment `{E['attachment_sha256']}`. Два input blob и inbox повторно проверены на execution commit; это тот же кандидат140native+1fixture, что в001.
- Период **{result['period_moscow']['started']} — {result['period_moscow']['finished']} МСК**. Runtime versions совпадают с001; задача диагностическая, не полный повтор.

## Матрица фактов

| Проверка | Статус | Область и предел |
|---|---|---|
{table}

## Новые доказательства расчёта и остановки

Теперь числовой результат сохранён отдельно до ожидания UI: одна группа, synthetic product32055×1, items_full1599,discount0,promo0,delivery0,total1599,stage2. Quote id имеет утверждённую форму; внутренние service fields отсутствуют; COD доступен. HTTP200 одновременно подтверждён native authenticated trace.

UI шага остался BLOCKED. На `/market/cart/` нет cart container,cart markup,summary или order button; известные функцииVSL существуют. Единственная клиентская TypeError записана во время шага корзины со stack location `/js/vs-shop.min.js:210:226` и`:209:15`. В закреплённом исходнике210:226 находится возле `box.innerHTML`; это поддерживает гипотезу отсутствующего контейнера/сбоя render, но не является записью исходного сообщения ошибки или доказательством точной гонки. Category в квитанции — UNCLASSIFIED.

Checkout,confirmation,Today,сверка номера и screenshots намеренно не выполнялись. Orders/items/checkouts/reserve0. СводкаП59 остаётся доказательством001;002 её не перепроверяет и не улучшает.

## CSS и транспорт: разные наблюдения двух прогонов

В защищённом документеП59 найдены18из18ожидаемых stylesheet link. Все18 внешних CSSOM sheets доступны,невыключены и имеют положительное число правил. `vs-dash.min.css` даёт333rules,shopCSS217rules; оба отдельно подтверждены шлюзом как200,text/css,с точными SHA. Это не восстанавливает задним числом оформление на некорректных кадрах001 и не доказывает принятую зелёную тему: новых изображений и theme-metrics в002 нет.

НаП55 пять базовых stylesheet загрузок завершились `net::ERR_PROXY_CONNECTION_FAILED`; для этих же путей CSSOM чтение вернулоSecurityError. В nativegateway записаны пятьgeneric `BOUNDED_GATEWAY_FAILURE`, без точной причины. Совпадение количества не доказывает общую причину; failurecategory — факт, дальнейшая транспортная гипотеза должна иметь отдельную квитанцию. Пустой список CSS/CSP consolecategories тоже не означает отсутствия всех transportошибок.

## Границы и безопасность

141runtime pin точен;35/35native traces сохранены,unknown includes0,fatalrequests0. BrowserHTTP/lifecycle неусечены. Gateway сохранён100из163 с явным флагом;filter separately сохраняет нужныеCSS/media. Payloadbrowser{size(B)}B,native{size(N)}B. Локальная delivery по одномуnativecode каждому,forwarded_nonloopback0,внешняяпочта/Timeweb/платежи0. ОчисткаChrome/WSL/private tree подтверждена. Новые поля прошли проверку на отсутствие запрещённых credential/session/body/message/stackполей и email.

Итоговая матрица/отчёт ещё ожидаются. Исходная политика нового устройства и Timeweb остаютсяBLOCKED/HOLD; положительный результат диагностики отдельных зависимостей их не закрывает.
'''
(O/'DIAGNOSTIC-002-RESULT-REVIEW.md').write_text(md)
files=sorted(p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in files))
print(json.dumps({'status':result['status'],'quote_backend':'PASS','cart_ui':'BLOCKED','step_counts':B['step_counts'],'native_payload_bytes':size(N),'browser_payload_bytes':size(B)}))
