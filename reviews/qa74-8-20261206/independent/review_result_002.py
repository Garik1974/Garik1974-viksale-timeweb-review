"""Independent read-only review of the immutable QA748002 evidence; no runtime imports."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'independent'
EV = ROOT / 'evidence/002'
BASE = '8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9'
CAND = '62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3'
EXEC = '3eea04f0cb0c5c2e76ec492f3ac027b7c1c73a20'
RESULT = '31dcc4785823ee4faabbd157b32e829148c6b627'
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_bytes())
def pin(p):
    b=p.read_bytes();return {'path':str(p.relative_to(ROOT)),'bytes':len(b),'sha256':sha(b)}
def msk(s): return datetime.fromisoformat(s).astimezone(timezone(timedelta(hours=3))).isoformat()

readback=load(OUT/'RESULT-002-REMOTE-READBACK.json')
for x in readback['files']:
    b=(EV/x['path']).read_bytes()
    assert len(b)==x['bytes'] and sha(b)==x['sha256']
assert len(readback['files'])==10
assert readback['workflow']['head_sha']==EXEC and readback['workflow']['conclusion']=='failure'
reg=load(EV/'QA748-REGRESSION.json');cap=load(EV/'QA748-NO-INSTALL-CAPABILITIES.json')
assert reg['status']=='BLOCKED' and reg['checkout_commit']==EXEC
assert reg['input_bundle']['sha256']=='d189a54e0a8e49a18fdba63b5a3201bc113c9251a1c1ab7ec5f5ba9258dac2b1'
assert cap['capabilities']['status']=='PASS' and cap['status']=='BLOCKED'
assert reg['candidate_tree_sha256']==CAND and reg['baseline_tree_sha256']==BASE
assert reg['owned_package_removed'] is True
cases={x['case']:load(EV/x['primary_path']) for x in reg['cases']}
assert list(cases)==['baseline-race','candidate-race','summary','p59']
fingerprints=[];case_rows=[]
for row in reg['cases']:
    c=row['case'];d=cases[c];tree=BASE if c=='baseline-race' else CAND
    b=(EV/row['primary_path']).read_bytes()
    assert sha(b)==row['primary_sha256'] and len(b)==row['primary_bytes']
    assert d['checkout_commit']==EXEC and d['sources']['candidate_tree_sha256']==tree==row['candidate_tree_sha256']
    assert d['sources']['candidate_files']==140 and d['sources']['native_auth_code_modified'] is False
    assert d['source_after_run']['files']==141 and d['source_after_run']['all_exact'] is True
    assert d['source_after_run']['compared_to']=='DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA'
    assert all(x['status']=='PASS' and x['attempted'] for x in d['steps'])
    assert d['status']==('BLOCKED' if c=='p59' else 'PASS')==row['status']
    assert len(d['steps'])=={'baseline-race':6,'candidate-race':6,'summary':11,'p59':4}[c]
    db=d['database_isolation'];fingerprints.append(db['database_fingerprint'])
    assert db['fresh_private_datadir'] and not db['shared_with_other_scenario'] and db['scenario']==c
    assert d['database_postconditions']['counts']=={'orders':0,'items':0,'checkouts':0,'reserved_units':0}
    assert not d['database_postconditions']['orders']
    assert d['mail_preflight']['status']=='PASS' and d['mail_preflight']['sapi']=='cgi-fcgi'
    assert d['mail_preflight']['outbound_transport_calls']==0
    assert all(d['mail_preflight']['disabled_functions'].values())
    for purpose in d['mail_preflight']['purposes'].values():assert all(purpose.values())
    receiver=d['mail_receiver']
    assert receiver['transport']=='LOCAL_FIFO_RECEIVER' and receiver['address_family']=='NONE'
    assert receiver['otp_storage']=='RAM_ONLY' and not receiver['raw_mail_or_otp_exported']
    assert not any(receiver[k] for k in ('tcp_listener','relay','forwarding','queue_or_spool','persistent_message_storage'))
    assert all(x['source_caller_pin_match'] for x in d['mail_events'] if x['event']=='MAIL_RESULT')
    assert d['fixture']['seeded_sessions'] is False and d['fixture']['initial_session_files']==0
    assert d['fixture']['staff_role']=='moderator' and d['fixture']['setup_mode'] is False
    assert d['fixture']['staff_policy']=='EXPLICIT_NATIVE_PASSWORD_AND_OWN_LOGIN_OTP'
    for k in ('installations','timeweb_requests','external_mail_sent','real_payments'):assert d[k]==0
    for k in ('access_policy_changed','default_device_policy_deployed','full_order_chain_repeated','production_data_used'):assert d[k] is False
    assert d['historical_order_003_preserved'] is True
    native=d['native_http'];assert native['all_source_pins_match'] and not native['unknown_includes'] and not native['fatal_requests']
    assert not native['traces_truncated'] and native['requests']==len(native['traces'])
    for t in native['traces']:assert t['source_pins_match'] and not t['unknown_includes'] and not t['fatal_type']
    for x in d['browser_receipts']:
        assert x['transport']['forwarded_nonloopback']==0 and x['transport']['accepted_connections']>0
        assert x['versions']['browser']==x['versions']['driver']=='158.0.8127.88'
        assert not x['http_truncated'] and not x['webdriver_command_errors'] and not x['browser_javascript_errors_truncated']
        assert x['browser_javascript_error_count']==(1 if c=='baseline-race' else 0)
    clean=d['cleanup'];assert clean['completed'] and clean['browsers_closed'] and clean['staging_removed']
    assert all(clean['native'].values()) and all(all(x.values()) for x in clean['browser_details'])
    case_rows.append({'case':c,'status':d['status'],'passing_steps':len(d['steps']),'candidate_tree_sha256':tree,
        'primary':pin(EV/row['primary_path']),'database_fingerprint':db['database_fingerprint'],
        'source_files_exact':141,'native_requests':native['requests'],'gateway_requests':d['gateway']['requests'],
        'gateway_errors':d['gateway']['errors'],'browser_js_errors':sum(x['browser_javascript_error_count'] for x in d['browser_receipts']),
        'zero_order_counts':d['database_postconditions']['counts'],'mail_accepted_by_purpose':receiver['accepted_by_purpose'],
        'cleanup_measured_completed':True})
assert len(set(fingerprints))==4
race=[]
for c in ('baseline-race','candidate-race'):
    d=cases[c];f=d['fast_navigation'];obs=f['observation'];events=obs['state']['events'];resources=obs['resources']
    add=next(e['at'] for e in events if e['event']=='ADD_CLICK');cart=next(e['at'] for e in events if e['event']=='CART_CLICK')
    sets=[r for r in resources if r['path']=='/api/v7/shop/cart-set' and r['start']>=add];assert len(sets)==1
    counts=[r for r in resources if r['path']=='/api/v7/shop/cart-count' and r['start']>=sets[0]['end']];assert len(counts)==1
    callback=obs['state']['native_add_callback_at'];assert cart<counts[0]['end']<=callback
    assert f['trusted_native_click_pair'] and not f['wait_between_add_and_cart'] and not f['checkout_attempted']
    assert f['correlated_native_cart_set_count']==f['correlated_native_cart_count_count']==1
    assert f['observer_removed'] and f['pointer_actions_released']
    stale=c=='baseline-race';assert f['stale_product_render_observed']==stale
    assert obs['state']['cart_shell_observed'] and obs['order_control_visible']==(not stale)
    steps={x['step']:x['facts'] for x in d['steps']}
    quote=steps['P55_NATIVE_QUOTE_SHORT_REGRESSION'];sql=steps['P55_CART_NATIVE_WRITE_SQL_READBACK']
    assert quote['http']==200 and quote['qty']==1 and quote['totals']['total']==1599 and quote['cod_available']
    assert sql['rows']==1 and sql['qty']==1 and sql['product_id']==32055 and sql['user_id']==32002
    if not stale:assert obs['quantity']==1 and obs['total']==1599 and not f['native_errors']
    race.append({'case':c,'status':'PASS_EXPECTED_DEFECT_REPRODUCTION' if stale else 'PASS_NATIVE_FAST_NAVIGATION',
        'add_click_ms':round(add,3),'cart_click_ms':round(cart,3),'measured_click_gap_ms':round(cart-add,3),
        'explicit_delay_between_clicks':False,'cart_set_start_ms':round(sets[0]['start'],3),'cart_set_end_ms':round(sets[0]['end'],3),
        'cart_count_start_ms':round(counts[0]['start'],3),'cart_count_end_ms':round(counts[0]['end'],3),
        'native_callback_ms':round(callback,3),'actual_overlap_confirmed':True,'stale_product_render':stale,
        'native_errors':f['native_errors'],'native_quote':quote,'cart_SQL':sql})
s=cases['summary'];steps={x['step']:x['facts'] for x in s['steps']}
assert steps['SUMMARY_GUEST_GET_REFUSED']['http']==401
assert steps['SUMMARY_STAFF_ONLY_GET_REFUSED']['http']==401 and not steps['SUMMARY_STAFF_ONLY_GET_REFUSED']['customer_identity']
assert steps['SUMMARY_CUSTOMER_POST_REFUSED']['http']==405 and steps['SUMMARY_CUSTOMER_POST_REFUSED']['allow']=='GET'
assert steps['SUMMARY_CUSTOMER_OTHER_UID_QUERY_IGNORED']['query_identity_override_ignored']
assert steps['SUMMARY_CUSTOMER_OTHER_UID_QUERY_IGNORED']['own_shops']==1 and steps['SUMMARY_CUSTOMER_OTHER_UID_QUERY_IGNORED']['other_user_SQL_shops']==0
assert s['native_cache_control']['no_store'] and s['native_cache_control']['private'] is False
appearance=load(EV/'p59/P59-SETTLED-APPEARANCE.json');geometry=[]
for v in appearance['viewports']:
    g=v['snapshot']['geometry'];rd=v['snapshot']['readiness'];settle=v['settled']
    assert v['status']=='PASS' and rd['ready'] and rd['stylesheets']['matched']==18 and rd['stylesheets']['exact_membership']
    assert all(x['resource_finished'] and x['readable'] and x['rules']>0 for x in rd['stylesheets']['items'])
    assert rd['orders']['completed_native_orders_resource_count']>=1 and rd['orders']['ready']
    assert settle['stable_frames']>=4 and settle['animations']['infinite_layout']==0
    assert not g['menu_open'] and g['sidebar']['content_overlap']['area']==0 and g['document_overflow_x']==0
    assert not any(x['sidebar'] or x['scrim'] for x in g['occlusion_samples'])
    assert v['after_capture_same_layout'] and v['after_capture_ready']
    im=v['screenshot'];b=(EV/'p59'/im['file']).read_bytes();assert sha(b)==im['sha256'] and len(b)==im['bytes']
    assert im['masked'] and not im['unmasked_png_written']
    geometry.append({'label':v['label'],'viewport':g['viewport'],'sidebar_transform':g['sidebar']['transform'],
        'sidebar_content_overlap_area':0,'document_overflow_x':0,'table_internal_overflow_x':g['table_scroll']['overflow_x'],
        'matched_completed_CSS':18,'native_orders_completed':rd['orders']['completed_native_orders_resource_count'],
        'settled_ms':settle['elapsed_ms'],'animations':settle['animations'],'screenshot':im,
        'independent_masked_image_view':'No closed sidebar overlay visible; violet native theme; internal horizontal table scroller remains.'})
p59=cases['p59'];assert p59['postcondition_reason']=='NATIVE_RUNTIME_ERROR'
assert p59['gateway']['errors']==['BOUNDED_GATEWAY_FAILURE'] and len(p59['gateway']['error_diagnostics'])==1
today=p59['steps'][-1]['facts'];assert today['http']==200 and today['native_menu_clicked']
assert list(today['data_status'].values()).count('ok')==1 and list(today['data_status'].values()).count('unavailable')==10
http=p59['browser_receipts'][0]['http'];docs=[x for x in http if x['path']=='/admin2/'];assert len(docs)==2
unresolved=[{k:x[k] for k in ('path','action','request_t') if k in x} for x in http if docs[0]['request_t']<x['request_t']<docs[1]['request_t'] and x['path'].startswith('/admin2/api/') and 'finished_t' not in x and not x.get('failed')]
stamp=datetime.now(timezone.utc)
report={'schema':'viksale.qa748.result002-independent-review/v1','status':'PASS','review_scope':'Integrity, actual result interpretation, same-case pins, isolation, limits and minimal follow-up; not full product admission',
    'reviewer':'/root/device','checked_at_utc':stamp.isoformat(),'checked_at_moscow':msk(stamp.isoformat()),
    'result_commit':RESULT,'execution_commit':EXEC,'run_id':47576743571,'remote_readback':'RESULT-002-REMOTE-READBACK.json','remote_files_byte_exact':10,
    'actual_regression_status':'BLOCKED','workflow_conclusion':'failure','passing_cases':3,'blocked_cases':1,'case_step_passes':27,
    'run_started_moscow':msk(reg['started_utc']),'run_finished_moscow':msk(reg['finished_utc']),
    'candidate_tree_sha256':CAND,'baseline_tree_sha256':BASE,'cases':case_rows,'fast_navigation':race,
    'summary':{'status':'PASS','steps':11,'guest':'401 AUTH','native_customer':'200 counts; visible own shops=1','foreign_UID':'ignored; current-user shops1, other-user SQL0','POST':'405 METHOD; Allow GET','native_moderator_only':'401 AUTH; no customer identity','business_fixture_unchanged':True,'cache_control':s['native_cache_control']},
    'P59':{'status':'BLOCKED','functional_steps_passed':4,'geometry_and_capture':geometry,'Today':today,'gateway_error':p59['gateway']['error_diagnostics'][0],
        'native_fatal_requests':0,'unknown_includes':0,'safe_php_diagnostics_empty':True,
        'first_admin_document_request_t':docs[0]['request_t'],'redundant_second_document_request_t':docs[1]['request_t'],'old_requests_without_terminal_browser_receipt':unresolved,
        'cause':'Redundant reload could cancel unfinished old-page requests; correlation supports a hypothesis, exact002 exception class/timing not observed. NATIVE_RUNTIME_ERROR is a shared postcondition label, not proof of a PHP fatal.'},
    'first_difference_from001':'002 successful CONNECT/gateway activity and native forms200, versus001 zero accepted CONNECT and zero gateway rows. This resolves the transport blocker in practice;001 exact net error remains unavailable.',
    'environment':{'image':cap['capabilities']['image'],'PHP':'8.3.6 CLI and measured cgi-fcgi','MySQL':'8.0.46-0ubuntu0.24.04.5','Chrome':'158.0.8127.88','ChromeDriver':'158.0.8127.88','automation':'W3C via Python standard library','software_installations':0,'host_kernel_or_browser_sandbox_claim':False,'responsive_viewport_not_physical_phone':True},
    'minimal_remaining_runtime_action':'Only P59 on unchanged candidate; reuse exact authenticated Orders document, retain18CSS/settle/Today/error/cleanup gates. Preserve successful three002 cases; no checkout/order rerun.',
    'original_device_policy':'BLOCKED_UNCHANGED; accepted own-login-OTP fixture only','approved_green_theme_and_reference':'BLOCKED','full_metrics':'BLOCKED;10 unavailable retained','native_summary_private_header':'BLOCKED','Timeweb':'HOLD_UNCHANGED','full_admission':'BLOCKED',
    'historical_QA747003_order':'Preserved without repetition; historical baseline tree8f5550, not newly claimed on62e639',
    'reviewer_actions':{'real_browser_application_or_database_runs':0,'installations':0,'Timeweb_requests':0,'external_mail_or_payments':0,'publication_or_dispatch':0,'runtime_or_candidate_edits':0}}
(OUT/'RESULT-002-REVIEW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','actual_regression':'BLOCKED','cases':'3 PASS / 1 BLOCKED','primary_files_exact':10,'review':pin(OUT/'RESULT-002-REVIEW.json')},ensure_ascii=False))
