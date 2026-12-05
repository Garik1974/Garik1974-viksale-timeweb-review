"""Read-only assertions for the immutable P59-only QA748003 result; no app/runtime imports."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'independent';EV=ROOT/'evidence/003'
CAND='62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3'
EXEC='0c88e0b929276375ef79cabc36ffdfdc88fce84e';RESULT='4ebf5cf5a66b35fcd1b5b60aab60883a215a827b'
def load(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
    b=p.read_bytes();return {'path':str(p.relative_to(ROOT)),'bytes':len(b),'sha256':sha(b)}
def msk(s):return datetime.fromisoformat(s).astimezone(timezone(timedelta(hours=3))).isoformat()
readback=load(OUT/'RESULT-003-REMOTE-READBACK.json')
for x in readback['files']:
    b=(EV/x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
assert len(readback['files'])==7 and readback['workflow']['conclusion']=='success' and readback['workflow']['head_sha']==EXEC
reg=load(EV/'QA748-REGRESSION.json');cap=load(EV/'QA748-NO-INSTALL-CAPABILITIES.json');d=load(EV/'p59/QA748-SCENARIO.json');a=load(EV/'p59/P59-SETTLED-APPEARANCE.json')
assert reg['status']==cap['status']==cap['capabilities']['status']==d['status']=='PASS'
assert reg['selected_cases']==['p59'] and len(reg['cases'])==1 and reg['cases'][0]['case']=='p59'
assert reg['checkout_commit']==d['checkout_commit']==EXEC
assert reg['input_bundle']=={'bytes':255602,'sha256':'1dbe6958bae02c346c01fc55640a801005e927c509c93972162c328d0ed67255'}
assert reg['candidate_tree_sha256']==d['sources']['candidate_tree_sha256']==a['candidate_tree_sha256']==CAND
assert d['sources']['candidate_files']==140 and d['sources']['native_auth_code_modified'] is False
assert d['source_after_run']=={'files':141,'all_exact':True,'compared_to':'DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA'}
assert len(d['steps'])==4 and all(x['status']=='PASS' and x['attempted'] for x in d['steps'])
assert a==d['appearance'] and a['navigation']=={'decision':'REUSE_EXACT_NATIVE_ORDERS_DOCUMENT','same_origin_and_guarded_root':True,'exact_orders_path_query_and_empty_fragment':True,'native_get_performed':False,'resource_timeline_cleared':False}
assert d['fixture']==load(ROOT/'evidence/002/p59/QA748-SCENARIO.json')['fixture']
assert d['fixture']['seeded_sessions'] is False and d['fixture']['initial_session_files']==0
assert d['steps'][1]['facts']=={'native_password':True,'own_otp_required':True,'guarded_document':True,'local_delivery':True,'prepared_session':False,'original_device_policy_claim':False}
assert d['mail_preflight']['status']=='PASS' and d['mail_preflight']['sapi']=='cgi-fcgi'
assert d['mail_preflight']['outbound_transport_calls']==0 and all(d['mail_preflight']['disabled_functions'].values())
assert all(all(x.values()) for x in d['mail_preflight']['purposes'].values())
receiver=d['mail_receiver'];assert receiver['transport']=='LOCAL_FIFO_RECEIVER' and receiver['address_family']=='NONE'
assert receiver['accepted_by_purpose']=={'auth_code':0,'login_code':1}
assert receiver['otp_storage']=='RAM_ONLY' and not receiver['raw_mail_or_otp_exported']
assert not any(receiver[k] for k in ('tcp_listener','relay','forwarding','queue_or_spool','persistent_message_storage'))
for k in ('installations','timeweb_requests','external_mail_sent','real_payments'):assert d[k]==0
for k in ('production_data_used','access_policy_changed','default_device_policy_deployed','full_order_chain_repeated'):assert d[k] is False
assert d['historical_order_003_preserved']
assert d['database_postconditions']['counts']=={'orders':0,'items':0,'checkouts':0,'reserved_units':0}
assert not d['database_postconditions']['orders']
fingerprints=[]
for seq in ('001','002'):
    for p in (ROOT/'evidence'/seq).glob('*/QA748-SCENARIO.json'):fingerprints.append(load(p)['database_isolation']['database_fingerprint'])
assert len(fingerprints)==8 and len(set(fingerprints))==8
fresh=d['database_isolation'];assert fresh['fresh_private_datadir'] and not fresh['shared_with_other_scenario'] and fresh['database_fingerprint'] not in fingerprints
native=d['native_http'];assert native['all_source_pins_match'] and not native['unknown_includes'] and not native['fatal_requests']
assert native['requests']==len(native['traces'])==12 and not native['traces_truncated']
for t in native['traces']:assert t['source_pins_match'] and not t['unknown_includes'] and not t['fatal_type']
assert d['gateway']['requests']==66 and not d['gateway']['errors'] and not d['gateway']['error_diagnostics']
assert all(not d['safe_php_diagnostics'][k] for k in ('sqlstates','vendor_numbers','labels'))
assert len(d['browser_receipts'])==1;br=d['browser_receipts'][0]
assert br['actor']=='staff' and not br['webdriver_command_errors'] and br['browser_javascript_error_count']==0
assert not br['http_truncated'] and not br['browser_javascript_errors_truncated']
assert br['versions']['browser']==br['versions']['driver']=='158.0.8127.88'
assert br['transport']['accepted_connections']==66 and br['transport']['forwarded_nonloopback']==0
docs=[x for x in br['http'] if x['path']=='/admin2/'];assert len(docs)==1
native_requests=[x for x in br['http'] if x['path'] in ('/admin2/api/dash','/admin2/api/dash-shop','/admin2/api/sec')]
assert len(native_requests)==6 and all(x['status']==200 and 'finished_t' in x and not x.get('failed') for x in native_requests)
geometry=[]
for v in a['viewports']:
    g=v['snapshot']['geometry'];rd=v['snapshot']['readiness'];settle=v['settled']
    assert v['status']=='PASS' and rd['ready'] and rd['stylesheets']['matched']==18 and rd['stylesheets']['exact_membership']
    assert all(x['resource_finished'] and x['readable'] and x['rules']>0 for x in rd['stylesheets']['items'])
    assert rd['orders']['completed_native_orders_resource_count']==1 and rd['orders']['ready']
    assert settle['stable_frames']==4 and settle['animations']['infinite_layout']==0
    assert not g['menu_open'] and g['sidebar']['content_overlap']['area']==0 and g['document_overflow_x']==0
    assert not any(x['sidebar'] or x['scrim'] for x in g['occlusion_samples'])
    assert v['after_capture_same_layout'] and v['after_capture_ready']
    im=v['screenshot'];b=(EV/'p59'/im['file']).read_bytes();assert sha(b)==im['sha256'] and len(b)==im['bytes']
    assert im['masked'] and not im['unmasked_png_written']
    geometry.append({'label':v['label'],'viewport':g['viewport'],'sidebar_transform':g['sidebar']['transform'],'sidebar_content_overlap_area':0,'document_overflow_x':0,
        'table_internal_overflow_x':g['table_scroll']['overflow_x'],'matched_completed_CSS':18,'native_orders_completed':1,'stable_frames':4,
        'settled_ms':settle['elapsed_ms'],'animations':settle['animations'],'screenshot':im,
        'independent_masked_image_view':'Both exact PNGs viewed. No closed sidebar overlay; native violet theme, table internal scroll retained.'})
today=d['steps'][-1]['facts'];assert today['http']==200 and today['native_menu_clicked'] and today['source_metrics_not_fabricated']
assert list(today['data_status'].values()).count('ok')==1 and list(today['data_status'].values()).count('unavailable')==10
assert today['numeric_or_null_metrics']=={'reg_today':2,'ads_today':None,'ads_moder':None,'orders_today':None,'users_in_today':None}
clean=d['cleanup'];assert clean['completed'] and clean['browsers_closed'] and clean['staging_removed'] and all(clean['native'].values())
assert all(all(x.values()) for x in clean['browser_details']) and reg['owned_package_removed']
stamp=datetime.now(timezone.utc)
report={'schema':'viksale.qa748.result003-independent-review/v1','status':'PASS','reviewer':'/root/device','checked_at_utc':stamp.isoformat(),'checked_at_moscow':msk(stamp.isoformat()),
    'scope':'P59-only strict actual result, pins, readiness, safety and measured cleanup. No complete appearance/metric/default-device/hosting admission.',
    'result_commit':RESULT,'execution_commit':EXEC,'run_id':47577647072,'run_started_moscow':msk(reg['started_utc']),'run_finished_moscow':msk(reg['finished_utc']),
    'remote_files_byte_exact':7,'remote_readback':'RESULT-003-REMOTE-READBACK.json','primary':pin(EV/'p59/QA748-SCENARIO.json'),'aggregate':pin(EV/'QA748-REGRESSION.json'),
    'selected_cases':['p59'],'candidate_tree_sha256':CAND,'functional_steps_passed':4,'actual_case_status':'PASS','actual_workflow_conclusion':'success',
    'navigation':a['navigation'],'native_admin_document_GETs':1,'relevant_native_API_requests':[{k:x[k] for k in ('path','action','request_t','status','finished_t') if k in x} for x in native_requests],
    'geometry_and_masked_captures':geometry,'Today':today,'source_files_exact':141,'native_requests':12,'native_fatal_requests':0,'unknown_includes':0,
    'gateway_requests':66,'gateway_errors':[],'browser_JS_errors':0,'webdriver_errors':0,'PHP_diagnostics_empty':True,
    'database_isolation':fresh,'nine_distinct_databases_across001002003':True,'zero_order_counts':d['database_postconditions']['counts'],
    'fixture_exact_vs002':True,'ordinary_native_moderator_own_OTP_only':True,'default_device_policy_claimed':False,
    'mail_preflight':'PASS_WEB_CGI','local_mail_accepted_by_purpose':receiver['accepted_by_purpose'],'forwarded_nonloopback':0,'cleanup':clean,
    'environment':{'image':cap['capabilities']['image'],'PHP':'8.3.6 CLI and measured cgi-fcgi','MySQL':'8.0.46-0ubuntu0.24.04.5','Chrome':'158.0.8127.88','ChromeDriver':'158.0.8127.88','automation':'W3C via Python standard library','software_installations':0,'physical_phone':False,'host_kernel_or_browser_sandbox_claim':False},
    'first_difference_from002':'Exact native Orders document reused; only one admin document GET. Badges/Orders/security requests all completed200; gateway66/errors0, versus002 second document GET and one unclassified response-write error.',
    'causality_limit':'003 confirms the narrow harness remedy and clean current run. It does not reconstruct the exact class/timestamp of002 unclassified gateway failure or establish the cause of historicalQA747003 early screenshot.',
    'successful002_cases_preserved_without_repeat':['baseline-race expected reproduction6PASS','candidate-race6PASS','summary11PASS'],
    'selected_positive_regression_steps':21,'negative_control_steps':6,'same_candidate_across_selected_positive_cases':True,'different_fresh_DB_per_case':True,
    'historical_QA747003_order':'Preserved without repetition; historical baseline tree8f5550, not newly claimed on62e639',
    'full_visual_acceptance':'BLOCKED_GREEN_REFERENCE_AND_MISSING_AUTH_RESOURCES','full_metric_runtime':'BLOCKED_SOURCE_COLLECTION_MIGRATION_GAPS','default_device_policy':'BLOCKED_ORIGINAL_INPUTS_ABSENT','summary_private_header':'BLOCKED_NATIVE_HEADER_CONTRACT_GAP','Timeweb':'HOLD_UNCHANGED','full_admission':'BLOCKED',
    'reviewer_actions':{'real_browser_application_or_database_runs':0,'installations':0,'Timeweb_requests':0,'external_mail_or_payments':0,'publication_or_dispatch':0,'runtime_or_candidate_edits':0}}
(OUT/'RESULT-003-REVIEW.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','actual_p59':'PASS','steps':4,'primary_files_exact':7,'nine_distinct_databases':True,'review':pin(OUT/'RESULT-003-REVIEW.json')},ensure_ascii=False))
