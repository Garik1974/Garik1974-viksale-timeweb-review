"""Independent evidence-only review of the completed QA747 primary run001."""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
O=Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
def sha(b): return hashlib.sha256(b).hexdigest()
def gitsha(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def compact(v): return len(json.dumps(v,ensure_ascii=True,separators=(',',':')).encode())
raw=(R/'evidence/001/QA747-EXECUTOR-RESULT.json').read_bytes()
E=json.loads(raw); B=E['browser']; N=E['native']
P=read(O/'BYTECHECKS.json'); remote=read(O/'PRIMARY-001-REMOTE-READBACK.json')
assert sha(raw)==remote['result']['sha256']=='799066f3711ffa7f2cc671a5beff4eedf328d9162606d663d89d3a20327cff74'
assert len(raw)==remote['result']['bytes']==134471 and gitsha(raw)==remote['result']['git_blob']
assert remote['workflow']['id']==47568510203 and remote['workflow']['status']=='completed'
assert remote['workflow']['head_sha']==E['workflow_commit']=='5265eec4a10b72ed0e9e6730f61223b432cbb109'
assert remote['execution_inbox']['sha256']==P['inbox_sha256']
byinput={r['path']:r for r in P['inputs']}
for row in remote['execution_inputs']:
    expected=byinput[row['path']]
    assert row['bytes']==expected['bytes'] and row['git_blob']==expected['git_blob_sha1']
assert E['attachment_sha256']==byinput['uploads/qa747-shop-browser-candidate-20261205-001/qa747-attachment.zip']['sha256']
assert B['candidate_sha256']==N['sources']['candidate_tree_sha256']==P['candidate_tree_sha256']
assert N['sources']['candidate_files']==140 and N['environment']['source_files']==141
assert N['source_after_run']=={'files':141,'all_exact':True,'compared_to':'QA747_NATIVE_CANDIDATE_PLUS_EXPLICIT_SYNTHETIC_MEDIA'}
assert N['native_http']['all_source_pins_match'] and N['native_http']['unknown_includes']==0 and N['native_http']['fatal_requests']==0
assert N['native_http']['requests']==len(N['native_http']['traces'])==35 and not N['native_http']['traces_truncated']
assert not B['http_observations_truncated'] and not B['readiness_lifecycle_truncated']
assert N['gateway']['requests']==158 and len(N['gateway']['rows'])==100 and N['gateway']['rows_truncated']
assert N['gateway']['errors']==[]
assert E['chrome_job_cleanup_ok'] and E['wsl_cleanup_ok'] and N['cleanup']['completed']
assert E['status']=='BLOCKED' and B['status']=='BLOCKED' and N['status']=='PASS'
assert E['native_exit_code']==0 and E['browser_exit_code']==2
for k in ('timeweb_requests','external_mail_sent','real_payments'):
    assert E[k]==0
assert not E['production_data_used'] and not E['seeded_sessions'] and not E['provider_questions_sent']
assert N['fixture']['staff_role']=='moderator' and not N['fixture']['setup_mode'] and not N['fixture']['additional_owner_device_challenge']
assert N['fixture']['staff_policy']=='EXPLICIT_NATIVE_PASSWORD_AND_OWN_LOGIN_OTP'
assert N['fixture']['initial_session_files']==0 and not N['fixture']['seeded_sessions']
assert N['mail_preflight']['status']=='PASS' and N['mail_preflight']['outbound_transport_calls']==0
assert N['mail_receiver']['accepted_by_purpose']=={'auth_code':1,'login_code':1}
assert N['mail_receiver']['rejected']==0 and N['mail_receiver']['protocol_errors']==0
assert N['mail_receiver']['address_family']=='NONE' and not N['mail_receiver']['relay'] and not N['mail_receiver']['forwarding']
assert B['separate_fresh_browser_contexts'] and B['closed_browser_transport']['forwarded_nonloopback']==0
assert B['closed_browser_transport']['denied_connects']==19

steps={s['step']:s for s in B['steps']}
assert len(steps)==17 and B['step_counts']=={'PASS':12,'BLOCKED':5}
assert sum(s['status']=='PASS' for s in steps.values())==12
for name in ('CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION','P55_NATIVE_STOREFRONT_AFTER_LOGIN','P55_NATIVE_PRODUCT_ADD_TO_CART',
             'STAFF_NATIVE_CODE_CHECK_AND_SESSION','P59_NATIVE_SHOP_SCREEN','P59_NATIVE_GENERAL_SUMMARY'):
    assert steps[name]['status']=='PASS'
quote=steps['P55_NATIVE_CART_AND_QUOTE']
assert quote['status']=='BLOCKED' and quote['observed_quote_http']==200 and quote['exception_class']=='TimeoutError'
assert 'facts' not in quote
assert any(t['path']=='/api/v7/shop/quote' and t['status']==200 and t['customer_authenticated'] for t in N['native_http']['traces'])
for name in ('P55_NATIVE_COD_CHECKOUT','P55_NATIVE_CHECKOUT_CONFIRMATION','P55_NATIVE_ORDER_VISIBLE'):
    assert steps[name]['status']=='BLOCKED' and not steps[name]['attempted']
assert B['order'] is None and N['database_postconditions']['orders']==[]
assert N['database_postconditions']['counts']=={'orders':0,'items':0,'checkouts':0,'reserved_units':0}
assert not any(x['path']=='/api/v7/shop/checkout' for x in B['http_observations'])
summary=steps['P59_NATIVE_GENERAL_SUMMARY']['facts']
assert summary['numeric_or_null_metrics']=={'reg_today':2,'ads_today':None,'ads_moder':None,'orders_today':None,'users_in_today':None}
assert sum(v=='unavailable' for v in summary['data_status'].values())==10
assert not summary['all_summary_sources_available']
assert B['browser_script_error_counts']=={'customer':1,'staff':0}
assert all(N['safe_php_diagnostics'][x]==[] for x in ('sqlstates','vendor_numbers','labels'))

screens=[]
directory={Path(x['path']).name:x for x in remote['artifact_directory']}
for x in E['screenshots']:
    p=R/'evidence/001'/x['path'];data=p.read_bytes()
    assert len(data)==x['bytes']==directory[x['path']]['bytes'] and sha(data)==x['sha256']
    assert gitsha(data)==directory[x['path']]['git_blob'] and data.startswith(b'\x89PNG\r\n\x1a\n')
    screens.append({'file':x['path'],'bytes':len(data),'sha256':sha(data),'git_blob':gitsha(data),'independently_viewed':True})
assert len(screens)==4
for x in N['gateway']['changed_static_assets']:
    assert x['status']==200 and x['dispatch']=='PINNED_STATIC'
assert len(N['gateway']['changed_static_assets'])==3
now=datetime.now(timezone.utc)
def msk(s): return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone(timedelta(hours=3))).isoformat()
rows=[
 {'id':'SAME_CANDIDATE_AND_INPUTS','status':'PASS','finding':'Published result, workflow head, exact execution input blobs, inbox and observed candidate/source pins agree with reviewed freeze.'},
 {'id':'CUSTOMER_NATIVE_LOGIN','status':'PASS','finding':'Native form/send/code/redirect/me authenticated; new context and no prepared session.'},
 {'id':'P55_AFTER_LOGIN','status':'PASS','finding':'Session, market root/main, VSL/VSS, script completions and native product/cart-set proven. Desktop screenshot was before home content rendered; complete desktop visual readiness not claimed.'},
 {'id':'QUOTE_NATIVE_ROUTE_HTTP','status':'PASS','finding':'Native browser POST /api/v7/shop/quote200 and authenticated native observer200. Original404 route stop is removed on this candidate.'},
 {'id':'QUOTE_UI_AND_NUMERIC_RECEIPT','status':'BLOCKED','finding':'P55_NATIVE_CART_AND_QUOTE ended TimeoutError; public_quote_contract was not persisted. Source order suggests contract assertions preceded order-button wait, but no separate numeric receipt is claimed.'},
 {'id':'STAFF_NATIVE_LOGIN_EXPLICIT_POLICY','status':'PASS','finding':'Ordinary password + own native OTP, guarded P59document, moderator and explicit QA746002 policy; default owner device branch not covered.'},
 {'id':'P59_ORDERS_AND_SUMMARY_READ','status':'PASS','finding':'Native orders heading/dash-shop orders200 and native today summary200. No order created;10 unavailable summary sources remain open.'},
 {'id':'P55_P59_COD_SAME_ORDER','status':'BLOCKED','finding':'Checkout not attempted; orders/items/checkouts/reserve all0, no order number exists to compare.'},
 {'id':'VISUAL_ACCEPTANCE','status':'BLOCKED','finding':'Four captures independently viewed. P59desktop/mobile visibly unstyled; green theme not accepted. P55desktop content not ready at capture; mobile content partly rendered.'},
 {'id':'NATIVE_DEFAULT_NEW_DEVICE_POLICY','status':'BLOCKED','finding':'No native migration for device scope recovered/integrated; primary run uses explicit prior staff policy only.'},
 {'id':'MAIL_SOURCE_AND_CLEANUP','status':'PASS','finding':'Customer/staff one native local FIFO OTP each; no external forwarding;141 runtime pins exact; owned browser/WSL/process/private tree cleanup confirmed.'},
 {'id':'TIMEWEB_ADMISSION','status':'BLOCKED','finding':'HOLD unchanged; no Timeweb requests or provider messages; six QA74-5 receipts remain open.'},
]
result={'schema':'viksale.qa747.independent-primary-result-review/v1','status':'PASS_REVIEW_WITH_ACCEPTANCE_BLOCKED',
 'reviewer':'/root/device','checked_at_utc':now.isoformat(),'checked_at_moscow':now.astimezone(timezone(timedelta(hours=3))).isoformat(),
 'run_id':47568510203,'workflow_conclusion':remote['workflow']['conclusion'],'execution_commit':E['workflow_commit'],
 'result_commit':remote['result_commit'],'result':remote['result'],'candidate_tree_sha256':B['candidate_sha256'],
 'attachment_sha256':E['attachment_sha256'],'primary_period_moscow':{'started':msk(E['started_at_utc']),'finished':msk(E['finished_at_utc'])},
 'environment':{'kind':E['environment'],'chrome':B['chrome_version'],'playwright':B['playwright_version'],'windows':E['windows_version'],
   'windows_python':E['windows_python_version'],'php':N['environment']['php_cli']['version'],'web_sapi':N['mail_preflight']['sapi'],'mysql':N['environment']['mysql']},
 'rows':rows,'step_counts':B['step_counts'],'step_matrix':B['steps'],'database_postconditions':N['database_postconditions'],
 'observation_limits':{'gateway_rows_retained':100,'gateway_requests':158,'gateway_rows_truncated':True,
   'native_traces_retained':35,'native_traces_truncated':False,'browser_http_rows_retained':len(B['http_observations']),
   'browser_http_truncated':False,'readiness_lifecycle_truncated':False,'native_payload_bytes':compact(N),'browser_payload_bytes':compact(B),
   'evidence_retention':N['evidence_retention'],'browser_output_bound':B['output_bound'],
   'pageerror_details_not_recorded':True,'quote_numeric_facts_not_persisted':True,'screenshots_are_clipped_root_at_capture_time':True},
 'screenshots':screens,'first_proven_stop':quote,
 'next_minimal_evidence':['Keep same candidate; instrument only safe bounded classification/source location of the first customer script error and record quote contract before button readiness wait.',
   'For P59appearance inspect native stylesheet application/CSP and the pinned template/style scope on the same protected document; screenshot capture success is not a theme acceptance.',
   'Use native logins again only as required to reproduce the affected authenticated screens in a fresh isolated session; do not re-run prior full suites.'],
 'reviewed_without_new_application_execution':True,'matrix_and_final_report':'PENDING_ROOT_FINAL_ARTIFACTS',
 'original_device_policy':'BLOCKED','Timeweb':'HOLD_UNCHANGED'}
(O/'PRIMARY-001-REVIEW.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
table='\n'.join('| '+r['id']+' | '+r['status']+' | '+r['finding']+' |' for r in rows)
md=f'''# QA74-7 — независимая сверка первичного прогона001

**Первичка подтверждена; итоговая приёмка остаётся BLOCKED.** В одном кандидате прошли оба штатных входа, инициализация П55 в заявленной области, native product/cart-set и чтения панели/сводки П59. Расчёт вернул HTTP200; UI корзины остановился. Заказ не создан.

Reviewer `/root/device`, время проверки **{result['checked_at_moscow']} МСК**. Проверка выполнялась чтением артефактов и исходников; нового приложения, SQL или Chrome reviewer не запускал.

## Закрепление

- Run: [47568510203](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/actions/runs/47568510203), API независимо подтвердил completed/failure, attempt1, head `{E['workflow_commit']}`.
- Результат: commit `{remote['result_commit']}`, SHA-256 `{sha(raw)}`,134471байт; повторное чтение GitHub совпало с локальным файлом. [Первичная квитанция](https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/{remote['result_commit']}/{remote['result']['path']}).
- Candidate tree: `{B['candidate_sha256']}`; attachment `{E['attachment_sha256']}`. Два input blob и inbox независимо проверены именно на execution commit, затем сопоставлены с PRE-EXECUTION BYTECHECKS.
- Время выполнения: **{result['primary_period_moscow']['started']} — {result['primary_period_moscow']['finished']} МСК**. Прогон пересёк полночь МСК; дата в task id сохранена.
- Среда: Windows{E['windows_version']}, Chrome{B['chrome_version']}, Playwright{B['playwright_version']}, PHP{N['environment']['php_cli']['version']} CGI-FCGI, MySQL{N['environment']['mysql']}, fresh owned WSL1. Это изолированная песочница, не Timeweb.

Workflow завершён failure, поскольку browser exit code2 соответствует BLOCKED сценарию; native environment exit code0/PASS не означает PASS сквозного заказа. Очистка Chrome и WSL подтверждена.

## Матрица фактов

| Проверка | Статус | Область и предел |
|---|---|---|
{table}

## Где остановилась цепочка

Клиент получил штатную сессию, `/market/` загрузился с `VSL=true`, `VSS=true`, root/main present, один core и один shop script с завершённой загрузкой. Затем штатная кнопка товара32055 добавила количество1 в корзину. Клиентский POST quote и native authenticated observer дали200.

Следующий итог шага — `P55_NATIVE_CART_UI_BLOCKED`, `TimeoutError`. Первичка не содержит отдельного `public_quote_contract`, поскольку harness записывает его только после видимости кнопки заказа. Порядок исходного кода позволяет предположить остановку на ожидании кнопки, но числовой контракт не объявляется отдельно измеренным. В браузере посчитана одна клиентская script error; сообщение, location и момент ошибки не сохранены. Поэтому причина остаётся предметом узкой диагностики.

COD checkout, confirmation и чтение заказа не выполнялись. SQL: orders0, items0, checkouts0, reserved_units0. В П59 открыт родной раздел заказов; сравнивать номер/статус не с чем. Сотрудник и штатная сводка проверены после остановки П55, как предусмотрено заданием.

Сводка отвечает честно: reg_today=2, десять источников unavailable; ads_today/ads_moder/orders_today/users_in_today=null. Это PASS native-контракта чтения, не полнота всех модулей и не доказательство количества COD-заказов.

## Визуальная область

Все4PNG самостоятельно получены из закреплённого result commit через base64, сверены по размерам/SHA-256/Git blob и просмотрены. `visual_checks.status=PASS` означает успешное получение изображения. На П59desktop/mobile видны одновременно оба логотипа, обычная синяя ссылка Admin, стандартные кнопки, огромные чёрные SVG на белом фоне. Тема и рабочая мобильная композиция не приняты. Измеренные themevars пусты, что согласуется с кадрами.

П55desktop снят сразу после корня: main ещё пуст. На mobile, снятом позднее, уже видны вводный блок и подборки. Эти изображения не доказывают полностью загруженную desktop-витрину. Доказательство сессии, JS-инициализации и последующей работы native product/cart-set при этом остаётся в первичке. Контактные маски присутствуют; они не являются дефектом родного оформления.

## Безопасность и полнота наблюдений

Нативные customer/staff OTP приняты локальным FIFO по одному; в preflight внешние/чужие назначения отвергнуты до транспорта. `forwarded_nonloopback=0`, CONNECT deny19; это не заявление об OS-kernel фильтрации браузера. Все141 runtime-файла (140native+1fixture) остались точными, native includes неизвестных0, fatal requests0. Сырые PHP-логи, адресаты, коды и сеансы не экспортированы; SQLSTATE/vendor/labels пусты.

Native HTTP traces сохранены35/35; browser HTTP и lifecycle не усечены. Gateway сохранён100/158 с явным `rows_truncated=true`; три изменённых media URL сохранены отдельно с200/SHA. Исправленный ограничитель удалил три повторных media rows; дополнительных gateway/native trace rows из-за размера не удалял. Payload native{compact(N)}B, browser{compact(B)}B. Нельзя описывать100 gateway rows как полную историю158запросов.

Исходная политика нового устройства и все шесть условий Timeweb остаются BLOCKED/HOLD. Итоговая матрица/отчёт ещё не представлены; эта сверка фиксирует первичный прогон001 и не подменяет будущую итоговую проверку.
'''
(O/'PRIMARY-001-REVIEW.md').write_text(md)
print(json.dumps({'status':result['status'],'sha256':sha(raw),'rows':len(rows),'screenshots_verified':len(screens),'browser_steps':B['step_counts']}))
