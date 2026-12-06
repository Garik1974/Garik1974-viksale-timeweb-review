"""Read/hash QA7410 artifacts only. Never imports or executes app/runtime code."""
from pathlib import Path
import datetime
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
E = ROOT / 'evidence/run-001'
R = ROOT / 'runtime/revisions/001'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': sha(b)}


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    manifest = read(E / 'PERSISTENCE_MANIFEST.json')
    remote = read(OUT / 'PRIMARY-001-READBACK.json')
    assert remote['status'] == 'PASS' and remote['file_count'] == 29
    assert all(x['status'] == 'PASS' for x in remote['files'])
    for row in remote['files']:
        b = (ROOT / row['local_path']).read_bytes()
        assert len(b) == row['bytes'] and sha(b) == row['sha256']
    assert manifest['persisted_file_count'] == 26 and len(manifest['persisted_files']) == 26
    for row in manifest['persisted_files']:
        b = (E / row['path']).read_bytes()
        assert len(b) == row['size_bytes'] and sha(b) == row['sha256']
    assert manifest['persisted_bytes'] == sum(x['size_bytes'] for x in manifest['persisted_files'])
    execution = read(E / 'QA7410-EXECUTION.json')
    cap = read(E / 'QA7410-NO-INSTALL-CAPABILITIES.json')
    fv = read(E / 'favicon/QA7410-FAVICON.json')
    browser = read(E / 'favicon/FAVICON-BROWSER-RECEIPT.json')
    expected_commit = '07145da6f87e692db53eb941e295d3ceb44b3478'
    assert execution['checkout_commit'] == cap['checkout_commit'] == fv['checkout_commit'] == expected_commit
    assert manifest['source_commit'] == expected_commit
    assert execution['status'] == cap['status'] == fv['status'] == 'BLOCKED'
    assert cap['capabilities']['status'] == 'PASS'
    assert cap['execution']['primary_sha256'] == sha((E / 'QA7410-EXECUTION.json').read_bytes())
    assert sha((R / 'qa7410-input.zip').read_bytes()) == execution['input_bundle']['sha256'] == 'b122a5183f10a2efaf9480409b94958ca9db9ca46be77571ad1c9441654a920f'
    candidate = 'b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71'
    assert execution['candidate_tree_sha256'] == fv['sources']['candidate_tree_sha256'] == browser['candidate_tree_sha256'] == candidate
    assert execution['bundle_members_verified'] == 43 and execution['input_members_after_run_exact'] is True
    assert fv['source_after_run'] == {'files': 142, 'all_exact': True, 'compared_to': 'DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA'}
    ns = execution['network_namespace']
    assert ns['status'] == 'PASS' and ns['different_from_dispatcher'] is True
    assert ns['interfaces'] == ['lo'] and ns['non_loopback_interfaces'] == ns['default_routes'] == 0
    assert ns['loopback_up'] and ns['routes_loopback_only']
    assert set(ns['inherited_environment_keys']) == {'LANG', 'LC_ALL', 'PATH', 'PYTHONDONTWRITEBYTECODE'}
    assert execution['owned_package_removed'] is True
    assert all(v == 0 for v in execution['final_namespace_cleanup'].values())
    for k in ['installations', 'timeweb_requests', 'external_mail_sent', 'real_payments']:
        assert execution[k] == fv[k] == cap[k] == 0
    assert execution['production_data_used'] is execution['full_order_chain_repeated'] is False
    assert execution['timeweb_admission'] == 'HOLD_UNCHANGED'
    assert execution['ten_unproven_metrics'] == 'UNAVAILABLE_UNCHANGED'
    cases = execution['cases']
    assert len(cases) == 11
    expected = {('ACT-01', x) for x in ['positive', 'bot', 'no_session', 'absent']} | {('ADSRC-01', 'positive')} | {('GROWTH-01', x) for x in ['positive', 'legacy_only', 'anonymous_only', 'time_flag_off', 'valid_zero']}
    assert {(c['case'], c['variant']) for c in cases[1:]} == expected
    assert cases[0]['case'] == 'FAVICON' and cases[0]['status'] == 'BLOCKED'
    for c in cases:
        b = (E / c['path'] / c['primary_file']).read_bytes()
        assert len(b) == c['primary_bytes'] and sha(b) == c['primary_sha256']
        assert c['timed_out'] is False and c['cleanup']['completed'] is True
        assert all(v == 0 for v in c['namespace_cleanup'].values())
        assert c['emergency_private_roots_removed'] == c['emergency_private_roots_remaining'] == 0
    schema = {b['table']: b for b in read(R / 'package/metrics/inputs/SCHEMA-BLOCKS.json')['blocks']}
    variant_rows = []
    names = set()
    for c in cases[1:]:
        wrapper = read(E / c['path'] / c['primary_file'])
        p = E / c['path'] / 'NATIVE-METRIC-CASE.json'
        native = read(p)
        assert c['status'] == wrapper['status'] == native['status'] == 'PASS'
        assert c['return_code'] == wrapper['php_return_code'] == 0
        assert wrapper['checkout_commit'] == expected_commit
        assert (native['case'], native['variant']) == (c['case'], c['variant'])
        assert native['stop'] is None and native['warnings'] == []
        assert wrapper['native_result']['sha256'] == c['native_result']['sha256'] == sha(p.read_bytes())
        assert len(p.read_bytes()) == wrapper['native_result']['bytes'] == c['native_result']['bytes']
        assert wrapper['fresh_server_per_variant'] and wrapper['fresh_database_per_variant']
        assert wrapper['database']['skip_networking'] and wrapper['database']['fresh_datadir']
        assert wrapper['database']['preexisting_tables'] == native['db']['preexisting_tables'] == 0
        assert wrapper['database']['transport'] == native['db']['transport'] == 'UNIX_SOCKET'
        assert wrapper['database']['name'] == native['db']['name']
        names.add(native['db']['name'])
        assert all(v is True for v in wrapper['cleanup'].values())
        assert native['private_cleanup']['status'] == 'PASS'
        assert wrapper['application_integration_claimed'] is native['application_candidate_acceptance'] is False
        assert native['new_authentication_or_role_fixture'] is native['network_mail_payment_cron_browser_consent_execution'] is False
        assert native['plan_commit'] == 'c29b64f74c22d48e76c36bba3b5cb381f42616b5'
        assert native['candidate_tree_reference'] == '62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3'
        assert native['sources']['native_origin_commit'] == '00d76fdd0c078e675ad673cdfffe02339e819c48'
        for src in native['source_after']:
            assert src['exact'] and src['sha256'] == sha((R / 'package/metrics' / src['path']).read_bytes())
        assert len(native['source_after']) == 4
        steps = {s['step']: s for s in native['steps']}
        assert len(steps) == len(native['steps']) == wrapper['native_result']['step_count']
        assert all(s['status'] == 'PASS' for s in steps.values())
        blocks = steps['EXACT_SELECTED_NATIVE_CREATE_BLOCKS']['facts']
        assert blocks['package_sql_executed'] is False
        for b in blocks['blocks']:
            assert b['statement_sha256'] == schema[b['table']]['sha256']
        final = steps['FINAL_MODULE_BOUNDARY']['facts']
        assert final['selected_table_set_exact'] and not final['auth_fixture_added'] and not final['application_bootstrap_loaded'] and final['native_stdout_bytes'] == 0
        business = {name: s['facts'] for name, s in steps.items() if name.startswith(('ACT_', 'ADSOURCE_', 'GROWTH_'))}
        if c['case'] == 'ACT-01':
            if c['variant'] == 'positive':
                assert business['ACT_FINAL_NATIVE_SELECT'] == {'online_ok': True, 'seen_ok': True, 'guest_rows': 1, 'user_rows': 1, 'online_rows': 2, 'seen_today': 1}
                assert business['ACT_IDENTITY_CHANGE_NATIVE_TOUCH']['identity_changed_without_wait']
                assert business['ACT_REPEAT_NATIVE_TOUCH']['no_duplicate_seen']
            elif c['variant'] == 'absent':
                assert business['ACT_ABSENT_NATIVE_CONSUMER'] == {'online_ok': False, 'seen_ok': False, 'guest_rows': None, 'user_rows': None, 'online_rows': None, 'seen_today': None}
            else:
                d = next(iter(business.values()))
                assert d == {'online_ok': True, 'seen_ok': True, 'guest_rows': 0, 'user_rows': 0, 'online_rows': 0, 'seen_today': 0}
        elif c['case'] == 'ADSRC-01':
            assert business['ADSOURCE_BELOW_THRESHOLD_NATIVE_READ'] == {'ok': True, 'uid_entries': 0, 'net_entries': 0}
            d = business['ADSOURCE_DUPLICATE_NATIVE_WRITE_AND_READ']
            assert d['net_count'] == d['table_rows'] == 5 and d['accounts'] == 2 and d['duplicate_ignored'] and d['network_output_mask_valid']
        else:
            d = business['GROWTH_NATIVE_AVERAGE_CONSUMER']
            if c['variant'] == 'positive':
                assert d['cohort'] == {'section': '_consented', 'pv': 3, 'visitors': 2, 'sec': 180}
                assert d['all'] == {'section': '_all', 'pv': 5, 'visitors': 3, 'sec': 390}
                assert d['average'] == {'ok': True, 'value': 90}
                replay = business['GROWTH_NATIVE_REPLAY']
                assert replay['replayed'] == replay['marker_rows'] == 3 and replay['pv'] == replay['tm'] == 0 and replay['aggregate_unchanged'] and replay['retired_files']
            elif c['variant'] == 'valid_zero':
                assert d['average'] == {'ok': True, 'value': 0} and d['cohort']['visitors'] == 1
            else:
                assert d['average'] == {'ok': False, 'value': None}
        log = native['observations']['native_log']
        if c['variant'] == 'absent':
            assert log == {'lines': 2, 'classes': {'PDOException': 2}, 'unclassified': 0, 'expected_absent_source_errors': 2}
        else:
            assert log['lines'] == log['unclassified'] == log['expected_absent_source_errors'] == 0
        variant_rows.append({'case': c['case'], 'variant': c['variant'], 'status': 'PASS', 'steps': len(steps), 'database': native['db'], 'business_facts': business, 'native_log': log, 'cleanup': wrapper['cleanup'], 'primary': pin(p), 'wrapper': pin(E / c['path'] / c['primary_file'])})
    assert len(names) == 10 and sum(v['steps'] for v in variant_rows) == 88
    assert browser['status'] == 'PASS' and len(browser['steps']) == 4 and all(s['status'] == 'PASS' for s in browser['steps'])
    assert browser['automatic_load_claim'] and not browser['diagnostic_browser_fetch_performed']
    assert browser['probe_navigation_count'] == 1 and browser['probe_login_or_OTP_actions'] == browser['probe_DOM_or_link_mutations'] == 0
    assert not browser['root_favicon_alias_created'] and not browser['raw_HTML_or_response_body_persisted']
    a = browser['automatic_request']; body = browser['automatic_response_body']
    assert a['request_id'] == body['request_id'] and a['status'] == body['status'] == 200 and a['method'] == 'GET'
    assert a['content_type'] == body['content_type'] == 'image/vnd.microsoft.icon'
    assert body['body_bytes'] == 7522 and body['body_sha256'] == 'f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684'
    assert a['finished_t'] > a['request_t'] and not a['redirect_observed'] and not a['from_disk_cache'] and not a['from_service_worker']
    assert len(fv['gateway']['errors']) == len(fv['gateway']['error_diagnostics']) == 1
    error = fv['gateway']['error_diagnostics'][0]
    assert error['path'] == '/api/v7/shop/me' and error['operation'] == 'response-write' and error['exception_class'] == 'SSLEOFError' and error['native_status_before_write'] == 200
    assert fv['postcondition_reason'] == 'GUEST_NATIVE_RUNTIME_ERROR'
    assert fv['native_http']['all_source_pins_match'] and fv['native_http']['unknown_includes'] == fv['native_http']['fatal_requests'] == 0
    assert all(v == 0 for v in fv['database_postconditions']['counts'].values())
    assert fv['fixture']['synthetic_accounts'] == 0 and fv['fixture']['source_ddl_count'] == 9 and fv['fixture']['fresh_database']
    assert not fv['fixture']['account_password_role_device_policy_seeded'] and not fv['fixture']['seeded_sessions']
    assert fv['mail_preflight']['status'] == 'PASS' and fv['prebrowser_mail_boundary']['accepted'] == 0
    assert len(fv['mail_events']) == 2 and all(x['event'] == 'MAIL_DENIED' and x['before_transport'] for x in fv['mail_events'])
    assert all(x == 0 for x in fv['mail_receiver']['accepted_by_purpose'].values())
    assert fv['browser_receipt']['transport']['forwarded_nonloopback'] == 0
    assert fv['browser_receipt']['browser_javascript_error_count'] == 0
    assert fv['cleanup']['completed'] and fv['cleanup']['browser_closed'] and fv['cleanup']['native']['processes_stopped'] and fv['cleanup']['native']['private_tree_removed']
    worker = (R / 'package/favicon_worker.py').read_text()
    assert worker.index('receipt=run_favicon_probe') < worker.index('if not browser.close()') < worker.index('native.postconditions')
    assert 'settle_native_guest_before_teardown' not in worker
    finish = datetime.datetime.fromisoformat(browser['finished_at_utc'])
    fail = datetime.datetime.fromisoformat(error['observed_at_utc'])
    assert fail > finish
    report = {
        'schema': 'viksale.qa7410.independent-actual-review/v1', 'revision': '001', 'review_status': 'PASS',
        'execution_status': 'BLOCKED', 'full_admission': 'BLOCKED', 'timeweb': 'HOLD_UNCHANGED', 'reviewer': '/root/device',
        'reviewed_at_utc': now.isoformat(), 'reviewed_at_moscow': now.astimezone(datetime.timezone(datetime.timedelta(hours=3))).isoformat(),
        'input_commit': '869d56919c50f5c4c6a6ab443ed977cff8d6d767', 'execution_commit': expected_commit,
        'result_commit': remote['result_commit'], 'run_id': 47584248654,
        'source_scope': 'Independent read/hash/source review only; reviewer did not execute PHP/SQL/browser/runtime.',
        'remote_primary_receipt': pin(OUT / 'PRIMARY-001-READBACK.json'),
        'primary_manifest': pin(E / 'PERSISTENCE_MANIFEST.json'), 'aggregate': pin(E / 'QA7410-EXECUTION.json'),
        'primary_integrity': {'remote_files_exact': 29, 'manifest_files_exact': 26, 'payload_members_after_run_exact': 43},
        'environment': {'capabilities': cap['capabilities'], 'network_namespace': ns, 'started_utc': execution['started_utc'], 'finished_utc': execution['finished_utc']},
        'candidate': {'native_files': 141, 'native_tree_sha256': candidate, 'runtime_files_plus_synthetic_media': 142, 'all_after_run_exact': True, 'delta_from_QA748': 'only canonical native favicon addition'},
        'metrics': {'status': 'PASS', 'variants': 10, 'steps': 88, 'unique_named_databases': 10, 'cases': variant_rows, 'application_integration': False, 'unproven_ten_dashboard_metrics': 'UNAVAILABLE_UNCHANGED'},
        'favicon': {'steps': browser['steps'], 'browser_component_status': 'PASS', 'wrapper_status': 'BLOCKED', 'canonical_path': browser['canonical_icon_path'], 'native_HTML_link': browser['native_DOM_link'], 'automatic_request': a, 'body': body, 'diagnostic_fetch_performed': False, 'browser_primary': pin(E / 'favicon/FAVICON-BROWSER-RECEIPT.json'), 'wrapper_primary': pin(E / 'favicon/QA7410-FAVICON.json')},
        'blocking_observation': {'code': fv['postcondition_reason'], 'gateway': error, 'probe_finished_utc': browser['finished_at_utc'], 'failure_after_probe_ms': round((fail-finish).total_seconds()*1000,3), 'native_fatal_requests': 0, 'close_timestamps_recorded_in_001': False, 'interpretation': 'Source order and timing strongly support teardown cutting off pending native /me. Exact browser-close timing was not measured in001, so causal attribution is an inference; originalBLOCKED is retained.'},
        'safety_and_cleanup': {'guest_database_fresh': True, 'guest_account_seed': False, 'guest_orders_items_checkouts_reserved': fv['database_postconditions']['counts'], 'expected_preflight_denials': 2, 'browser_mail_events_added': 0, 'mail_accepted': 0, 'all_11_worker_cleanups_confirmed': True, 'namespace_residual_processes': 0, 'emergency_cleanup_roots': 0, 'owned_package_removed': True, 'installations': 0, 'timeweb_actions': 0, 'external_mail': 0, 'real_payments': 0},
        'review_findings': [],
        'remaining_work': ['Narrow unchanged-candidate favicon repetition with observed native boot completion before browser close, retaining strict error and cleanup gates.', 'Do not repeat ten passed metric variants or historical QA747/8 suites.', 'Await independent002actual and final root report/matrix/checklist/publication review.'],
        'limitations': ['Native metric modules executed in isolated synthetic DBs; installed P59 metric integration is not proved.', 'No new-device policy test, access change, full order, accepted green theme or hosting admission is proved.', 'Favicon proof covers actual automatic HTTP/CDP bytes; browser toolbar pixels are not claimed.'],
        'checker': pin(Path(__file__)), 'actions_by_reviewer': {'application_executions': 0, 'remote_requests_dispatched': 0, 'installations': 0, 'timeweb_actions': 0, 'external_delivery': 0}
    }
    path = OUT / 'ACTUAL-001-REVIEW.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'execution': 'BLOCKED', 'metrics': '10 variants/88 steps PASS', 'favicon': '4 steps PASS / wrapper BLOCKED', 'file': pin(path)}))


if __name__ == '__main__':
    main()
