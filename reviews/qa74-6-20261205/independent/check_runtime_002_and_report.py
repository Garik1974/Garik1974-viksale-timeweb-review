"""Read saved evidence and report files only; never execute the application or browser."""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = (ROOT / 'evidence/002/QA746-EXECUTOR-RESULT.json').read_bytes()
x = json.loads(raw)
b, n = x['browser'], x['native']
p = n['mail_preflight']
rows = {r['step']: r for r in b['steps']}
checks = []


def add(name, condition, **facts):
    checks.append({'check': name, 'status': 'PASS' if condition else 'BLOCKED', 'facts': facts})


def stamp(value):
    return datetime.fromisoformat(value)


def http(actor, method, path, status, action=None):
    return any(r['actor'] == actor and r['method'] == method and r['path'] == path
               and r['http'] == status and (action is None or r['action'] == action)
               for r in b['http_observations'])


add('Primary artifact exact hash', hashlib.sha256(raw).hexdigest() ==
    '2ee2051c759be65faf434a06a9a10a98878fc4c74cc2192769b189496748db07'
    and hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() ==
    '3ddd5b371bc915044860006d89209773a750fe19')
add('Pinned checkout and attachment', x['workflow_commit'] == '0df039180cc9a4f4e97a2ee7c3efb43e813c5253'
    and x['attachment_sha256'] == '911217ef4311fef6847cee693b8b58f601b49fcb426b3659bb7b93e7e9899204')
add('Original 136 application bytes unchanged', n['sources']['full_source_files'] == 136
    and n['sources']['accepted_native_overlap'] == 46
    and n['source_after_run'] == {'files': 136, 'all_exact': True}
    and n['native_http']['all_source_pins_match'] and n['native_http']['unknown_includes'] == 0)
add('Measured versions and required modules', p['php'] == n['environment']['php_cli']['version'] == '8.3.6'
    and p['sapi'] == 'cgi-fcgi' and n['environment']['php_cli']['sapi'] == 'cli'
    and all(p['modules'].values()) and len(p['modules']) == 12
    and all(n['environment']['php_cli']['extensions'].values())
    and n['environment']['mysql'] == '8.0.46-0ubuntu0.24.04.5'
    and b['chrome_version'] == '158.0.8127.89' and b['playwright_version'] == '1.65.3')
add('Both purpose preflight precedes browser and sends', stamp(p['observed_at_utc']) < stamp(b['started_at_utc'])
    and all(stamp(p['observed_at_utc']) < stamp(rows[k]['started_at_utc'])
            for k in ('CUSTOMER_NATIVE_CODE_SEND', 'STAFF_NATIVE_PASSWORD_AND_CODE_SEND')))
add('Web CGI local-only controls measured', p['status'] == 'PASS'
    and all(all(v.values()) for v in p['purposes'].values())
    and all(p['disabled_functions'].values())
    and all(p[k] for k in ('allow_url_fopen_disabled', 'allow_url_include_disabled',
                          'sendmail_path_disabled', 'adapter_selected', 'local_fifo_pair_type_owner_mode')))
add('Denied recipients rejected before transport', p['receiver']['accepted_by_purpose'] == {'auth_code': 0, 'login_code': 0}
    and p['outbound_transport_calls'] == 0
    and sum(e['event'] == 'MAIL_DENIED' and e.get('before_transport') is True for e in n['mail_events']) == 2)
add('Both actual native callers delivered to closed receiver', n['mail_receiver']['accepted_by_purpose'] == {'auth_code': 1, 'login_code': 1}
    and set(x['native_otp_bridge_purposes']) == {'customer', 'staff'}
    and all(any(e['event'] == 'MAIL_RESULT' and e['purpose'] == purpose
                    and e['accepted'] and e['source_caller_pin_match'] and caller in e['native_callers']
                for e in n['mail_events'])
            for purpose, caller in [('auth_code', 'vseMailSend'), ('login_code', 'vsdCodeSend')]))
add('Receiver remains FIFO-only RAM storage', n['mail_receiver']['transport'] == 'LOCAL_FIFO_RECEIVER'
    and all(n['mail_receiver'][k] is False for k in ('tcp_listener', 'relay', 'forwarding', 'queue_or_spool',
                                                   'persistent_message_storage', 'raw_mail_or_otp_exported'))
    and n['mail_receiver']['otp_storage'] == 'RAM_ONLY' and n['mail_receiver']['protocol_errors'] == 0)
add('Explicit ordinary staff policy, no prepared session', n['fixture']['staff_policy_measured_from_synthetic_database']
    and n['fixture']['staff_policy'] == 'EXPLICIT_NATIVE_PASSWORD_AND_OWN_LOGIN_OTP'
    and not n['fixture']['additional_owner_device_challenge'] and not n['fixture']['setup_mode']
    and n['fixture']['staff_role'] == 'moderator' and n['fixture']['staff_active_pass']
    and n['fixture']['default_device_policy_001_result'] == 'BLOCKED_NOT_REPLACED'
    and not n['fixture']['native_security_code_changed'] and not n['fixture']['seeded_sessions']
    and n['fixture']['initial_session_files'] == 0 and b['separate_fresh_browser_contexts'])
add('Staff real password and own code authenticate protected P59', b['staff_native_login'] == 'PASS'
    and http('staff', 'POST', '/admin2/api/login', 200, 'password')
    and http('staff', 'POST', '/admin2/api/login', 200, 'code')
    and http('staff', 'GET', '/admin2/', 200)
    and rows['STAFF_NATIVE_CODE_CHECK_AND_SESSION']['facts']['native_code_required']
    and rows['STAFF_NATIVE_CODE_CHECK_AND_SESSION']['facts']['native_dashboard_root']
    and any(t['path'] == '/admin2/' and t['status'] == 200 and t['staff_authenticated'] for t in n['native_http']['traces']))
add('P59 Shop screen and protected order-list API observed', rows['P59_NATIVE_SHOP_SCREEN']['status'] == 'PASS'
    and rows['P59_NATIVE_SHOP_SCREEN']['facts']['orders_heading_visible']
    and http('staff', 'GET', '/admin2/api/dash-shop', 200, 'orders')
    and any(t['path'] == '/admin2/api/dash-shop' and t['status'] == 200 and t['staff_authenticated'] for t in n['native_http']['traces']))
add('Customer authenticated server evidence does not promote browser timeout', b['customer_native_login'] == 'BLOCKED'
    and rows['CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION']['exception_class'] == 'TimeoutError'
    and http('customer', 'POST', '/api/v7/auth/enter/check', 200) and http('customer', 'GET', '/market/', 200)
    and not any(r['path'] == '/api/v7/shop/me' for r in b['http_observations'])
    and all(any(t['path'] == path and t['status'] == 200 and t['customer_authenticated'] for t in n['native_http']['traces'])
            for path in ['/api/v7/auth/enter/check', '/market/']))
add('Quote and checkout not attempted in 002', rows['P55_NATIVE_CART_AND_QUOTE']['attempted'] is False
    and rows['P55_NATIVE_COD_CHECKOUT']['attempted'] is False
    and not any(r['path'] == '/api/v7/shop/quote' for r in b['http_observations']))
add('Zero created orders, items, checkout and reserve', b['order'] is None
    and n['database_postconditions']['orders'] == []
    and n['database_postconditions']['counts'] == {'orders': 0, 'items': 0, 'checkouts': 0, 'reserved_units': 0}
    and rows['P55_P59_SAME_ORDER_NUMBER_AND_STATUS']['status'] == 'BLOCKED')
fatals = [t for t in n['native_http']['traces'] if t['path'] == '/admin2/api/dash' and t['status'] == 500 and t['fatal_type'] == 1]
add('Ancillary P59 three fatal requests retained despite empty classifier', len(fatals) == n['native_http']['fatal_requests'] == 3
    and all(n['safe_php_diagnostics'][k] == [] for k in ('sqlstates', 'vendor_numbers', 'labels')))
add('Six native PASS steps have limited environment scope', len(n['steps']) == 6 and all(s['status'] == 'PASS' for s in n['steps'])
    and 'independent step statuses' in n['native_http']['environment_PASS_scope'] and x['status'] == 'BLOCKED')
add('Browser 16 statuses and counts preserved', len(rows) == len(b['steps']) == 16
    and b['step_counts'] == {'PASS': 8, 'BLOCKED': 8}
    and sum(r['status'] == 'PASS' for r in rows.values()) == 8
    and sum(r['status'] == 'BLOCKED' for r in rows.values()) == 8)
add('No native route rewrite or direct API bypass', not b['native_dispatch_modified'] and not b['direct_api_test_bypass']
    and n['gateway']['native_index_unchanged'] and not n['gateway']['missing_api_routes_added']
    and not n['gateway']['direct_handler_fallbacks_added'])
add('Browser proxy scope is bounded, no host-firewall claim', b['closed_browser_transport']['forwarded_nonloopback'] == 0
    and b['closed_browser_transport']['denied_connects'] == 16
    and b['closed_browser_transport']['synthetic_origin_only']
    and b['closed_browser_transport']['os_kernel_browser_egress_filter_claimed'] is False)
add('Owned sandbox cleanup confirmed', x['wsl_cleanup_ok'] and x['chrome_job_cleanup_ok'] and all(n['cleanup'].values()))
add('No Timeweb, external send, payment, working data or old suite', x['timeweb_requests'] == x['external_mail_sent'] == x['real_payments'] == 0
    and not x['production_data_used'] and not x['board_or_concurrency_suite_repeated']
    and not x['provider_questions_sent'] and x['timeweb_admission'] == 'HOLD')

forbidden = {'code', 'otp', 'password', 'staffPassword', 'customerLogin', 'staffLogin', 'cookie', 'cookies',
             'session_id', 'session_data', 'session_token', 'authorization', 'csrf', 'headers', 'request_body', 'response_body'}
violations = []


def walk(value, path='$'):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in forbidden:
                violations.append(path + '.' + key)
            walk(child, path + '.' + key)
    elif isinstance(value, list):
        for child in value:
            walk(child, path + '[]')
    elif isinstance(value, str) and (re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', value)
                                   or re.fullmatch(r'\d{6}', value) or 'BEGIN PRIVATE KEY' in value):
        violations.append(path)


walk(x)
add('Primary evidence contains no code, password, session or address payload', not violations)

matrix = json.loads((ROOT / 'STEP-MATRIX.json').read_text())
index = json.loads((ROOT / 'SOURCE-AND-INPUT-INDEX.json').read_text())
consistency, dates, urls, pins, receipts = [], [], [], [], []
for attempt in ('001', '002'):
    primary_raw = (ROOT / f'evidence/{attempt}/QA746-EXECUTOR-RESULT.json').read_bytes()
    primary = json.loads(primary_raw)
    receipt = json.loads((ROOT / f'evidence/{attempt}/ACTIONS-RECEIPT.json').read_text())
    input_receipt = json.loads((ROOT / ('submission' if attempt == '001' else 'submission-002') / 'INPUT-RECEIPT.json').read_text())
    run = next(r for r in matrix['runs'] if r['run'] == attempt)
    exe = next(r for r in index['executions'] if r['run'] == attempt)
    receipts.append(receipt['workflow_status'] == 'completed' and receipt['workflow_conclusion'] == 'failure'
                    and receipt['functional_result'] == primary['status'] == run['functional_status'] == 'BLOCKED'
                    and receipt['workflow_head_sha'] == primary['workflow_commit'] == exe['workflow_checkout']
                    and receipt['primary']['sha256'] == hashlib.sha256(primary_raw).hexdigest() == exe['primary_sha256']
                    and receipt['primary']['bytes'] == len(primary_raw)
                    and run['run_id'] == receipt['run_id'] == exe['run_id'])
    pins.append(exe['inputs'] == input_receipt['input_files'] and exe['attachment_files'] == input_receipt['attachment']['files'])
    for pos, original in enumerate(primary['browser']['steps']):
        row = next(r for r in matrix['steps'] if r['run'] == attempt and r['step'] == original['step'])
        consistency.append(all(row.get(k) == v for k, v in original.items()))
        dates.append(all(row[k.replace('_utc', '_msk')] == stamp(v).astimezone(timezone(timedelta(hours=3))).isoformat()
                         for k, v in original.items() if k.endswith('_at_utc')))
        urls.append(row['json_pointer'] == f'/browser/steps/{pos}'
                    and row['evidence'] == f'evidence/{attempt}/QA746-EXECUTOR-RESULT.json'
                    and row['primary_url'].endswith('/' + receipt['primary']['path'])
                    and '/blob/' + receipt['result_commit'] + '/' in row['primary_url'])
    dates.append(run['started_at_msk'] == stamp(primary['started_at_utc']).astimezone(timezone(timedelta(hours=3))).isoformat()
                 and run['finished_at_msk'] == stamp(primary['finished_at_utc']).astimezone(timezone(timedelta(hours=3))).isoformat())
add('All 32 report rows retain primary facts/status/attempts', len(matrix['steps']) == len(consistency) == 32 and all(consistency))
add('Every row has matching immutable source and JSON pointer', len(urls) == 32 and all(urls))
add('All row and run MSK timestamps match UTC plus03', all(dates))
add('Both execution receipts and primary hashes match report', all(receipts))
add('Both exact input receipts match report index', all(pins))
add('Report matrix retains run-specific login and default policy scope', matrix['runs'][0]['customer_login'] == 'PASS'
    and matrix['runs'][0]['staff_login'] == 'BLOCKED' and matrix['runs'][1]['customer_login'] == 'BLOCKED'
    and matrix['runs'][1]['staff_login'] == 'PASS' and matrix['Timeweb_admission'] == 'HOLD_UNCHANGED'
    and matrix['default_device_profile'] == 'BLOCKED_NOT_CLOSED_BY_EXPLICIT_POLICY_002')
next_steps = json.loads((ROOT / 'NEXT-STEPS.json').read_text())
gap = next(r for r in next_steps['items'] if r['id'] == 'P59_GENERAL_DASHBOARD_HANDLER_INPUT')
add('Missing P59 module next step rejects incompatible Board replacement',
    gap['available_but_incompatible_source']['sha256'] == 'edbdca8278d6bf7f40ec6c6dad5bf2cc5ac3e144f8af5b648d0e8341c5db0417'
    and 'users.role/is_active do exist' in gap['available_but_incompatible_source']['reason']
    and 'compatible authorized native P59' in gap['minimum_next_action'])

now = datetime.now(timezone.utc)
out = {'schema': 'viksale.qa746.independent-runtime-and-report-audit/v1', 'run': 47564856531, 'attempt': '002',
       'status': 'PASS' if all(c['status'] == 'PASS' for c in checks) else 'BLOCKED',
       'scope': 'EVIDENCE_AND_REPORT_CONSISTENCY_ONLY_APPLICATION_REMAINS_BLOCKED', 'reviewer': 'qa746_independent',
       'reviewed_at_utc': now.isoformat(), 'reviewed_at_msk': now.astimezone(timezone(timedelta(hours=3))).isoformat(),
       'primary': 'evidence/002/QA746-EXECUTOR-RESULT.json', 'checks': checks,
       'counts': {'PASS': sum(c['status'] == 'PASS' for c in checks), 'BLOCKED': sum(c['status'] == 'BLOCKED' for c in checks)},
       'must_fix': [c['check'] for c in checks if c['status'] != 'PASS'],
       'application': {'customer_002_browser_readiness': 'BLOCKED', 'staff_002_ordinary_policy_login': 'PASS',
                       'default_device_001': 'BLOCKED', 'linked_order': 'BLOCKED', 'full_dashboard': 'BLOCKED',
                       'Timeweb_admission': 'HOLD_UNCHANGED'}}
(ROOT / 'independent/RUNTIME-AUDIT-002-AND-REPORT.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'status': out['status'], 'counts': out['counts'], 'must_fix': out['must_fix']}))
