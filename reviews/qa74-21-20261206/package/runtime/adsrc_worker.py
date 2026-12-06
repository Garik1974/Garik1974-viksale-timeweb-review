"""One owned native ADSRC scenario; exact base candidate plus eight original sources.

No app edits, auth overrides, source-event seeds, install, replay or Timeweb call.
The coordinator supplies the already installed isolated runtime and owns output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import tempfile
import time

sys.dont_write_bytecode = True
PACKAGE = Path(__file__).resolve().parent
sys.path[:0] = [str(PACKAGE), str(PACKAGE / 'environment')]
import linux_flow as native
from webdriver import Browser, Stop, need, now
from qa748_case_helpers import customer_login, staff_login, step, safe_report, label
from browser_probe import run_adsrc_probe, BusinessMismatch
from schema.schema_runtime import prepare as prepare_schema, verify as verify_schema
from photo_support import bind as bind_photo, cleanup_receipt as photo_cleanup, validate_gate as validate_photo_gate
from short_browser_paths import ShortBrowserPaths
from resource_guard import capture_xvfb, install_close_guard

CANDIDATE = '869d56919c50f5c4c6a6ab443ed977cff8d6d767'
BASE_TREE = 'b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71'
TERMINATING = False


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def terminate(*_):
    global TERMINATING
    TERMINATING = True
    raise Stop('OWNED_WORKER_TERMINATED')


def owned_root():
    p = Path(os.environ.get('QA7417_OWNED_ROOT', ''))
    need(p.is_absolute() and p.is_dir() and not p.is_symlink() and p.resolve() == p,
         'OWNED_ROOT_PATH')
    need(p.name == 'runtime' and p.parent.parent == Path('/tmp')
         and re.fullmatch(r'qa743-shop-qa7417-owned-[A-Za-z0-9_-]+', p.parent.name)
         and not p.parent.is_symlink(), 'OWNED_ROOT_NAMESPACE')
    need(p.stat().st_uid == os.geteuid() and p.stat().st_mode & 0o777 == 0o700,
         'OWNED_ROOT_IDENTITY_AND_MODE')
    need(Path(os.environ.get('TMPDIR', '')).resolve() == p, 'OWNED_TMPDIR_BINDING')
    tempfile.tempdir = str(p)
    return p


def in_owned(p, root, label_value):
    p = Path(p)
    need(p.is_absolute() and p.exists() and not p.is_symlink()
         and p.resolve() == p and p.is_relative_to(root), label_value)


def policy_snapshot(runtime, database):
    queries = {
        'staff_policy': "SELECT k,v FROM vs_dash_settings WHERE k IN ('setup_mode','sec_dev_code','sec_sms','sec_level','sec_ch_owner','email_owner','email_accountant') ORDER BY k",
        'roles': 'SELECT admin_id,role FROM vs_admin_roles ORDER BY admin_id,role',
        'feature_policy': "SELECT k,CAST(v AS CHAR) FROM vs_settings WHERE k LIKE 'feature.%' ORDER BY k",
    }
    return {key: sha(runtime.admin(sql, database=database).encode()) for key, sql in queries.items()}


def login_delivery_boundary(report, accepted):
    completed = {kind: any(row.get('step') == name and row.get('status') == 'PASS'
                          for row in report.get('steps', []))
                 for kind, name in (
                     ('auth_code', 'CUSTOMER_NATIVE_LOGIN_AND_STOREFRONT'),
                     ('login_code', 'STAFF_NATIVE_PASSWORD_OTP_AND_SESSION'))}
    expected = {kind: int(done) for kind, done in completed.items()}
    need(report.get('status') != 'PASS' or all(completed.values()), 'PASS_REQUIRES_BOTH_NATIVE_LOGINS')
    need(accepted == expected, 'EXPECTED_COMPLETED_NATIVE_LOGIN_DELIVERIES')
    return {'status': 'PASS', 'completed_native_logins': completed,
            'expected_deliveries': expected, 'actual_deliveries': dict(accepted),
            'PASS_still_requires_exactly_one_per_actor': True,
            'ordinary_session_guards_changed': False}


def add_original_sources(full, manifest, report):
    source_map = json.loads((PACKAGE / 'SOURCE-MAP.json').read_bytes())
    need(source_map['base_candidate_commit'] == CANDIDATE
         and source_map['base_candidate_tree_sha256'] == BASE_TREE, 'BASE_SOURCE_MAP_PIN')
    entries = source_map['additional_originals']
    need(len(entries) == 8 and len({x['path'] for x in entries}) == 8, 'EXACT_EIGHT_ORIGINALS')
    paths = {x['path'] for x in manifest['files']}
    added = []
    for row in entries:
        rel = row['path']
        need(re.fullmatch(r'[A-Za-z0-9_./-]+', rel) is not None
             and not any(x in ('', '.', '..') for x in rel.split('/')),
             'ORIGINAL_SOURCE_PATH')
        need('public_html/' + rel not in paths, 'ORIGINAL_MUST_BE_ABSENT_FROM_CANDIDATE')
        src = PACKAGE / 'sources' / rel
        need(src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(PACKAGE / 'sources'),
             'ORIGINAL_SOURCE_SCOPE')
        raw = src.read_bytes()
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        need(len(raw) == row['bytes'] and sha(raw) == row['sha256'] and blob == row['git_blob'],
             'EXACT_UPSTREAM_ORIGINAL_PIN')
        target = full / rel
        need(not target.exists(), 'ORIGINAL_DESTINATION_MUST_BE_ABSENT')
        target.parent.mkdir(parents=True, exist_ok=True)
        native.write_private(target, raw)
        item = {'path': 'public_html/' + rel, 'bytes': len(raw), 'sha256': sha(raw)}
        manifest['files'].append(item)
        paths.add(item['path'])
        added.append(item)
    manifest['files'].sort(key=lambda row: row['path'])
    media_paths = {'public_html/' + row['path'] for row in report['sources']['synthetic_media_fixtures']}
    native_entries = [row for row in manifest['files'] if row['path'] not in media_paths]
    extended_tree = sha(json.dumps(native_entries, separators=(',', ':'), sort_keys=True).encode())
    need(len(native_entries) == 149 and extended_tree == source_map['extended_native_tree_sha256'],
         'EXTENDED_NATIVE_149_TREE_PIN')
    report['source_attachment'] = {
        'status': 'PASS', 'source_revision': source_map['source_revision'],
        'base_candidate_commit': CANDIDATE, 'base_candidate_files': 141,
        'base_candidate_tree_sha256': BASE_TREE, 'base_candidate_bytes_changed': 0,
        'base_141_all_exact': True, 'extended_native_files': 149,
        'extended_native_tree_sha256': extended_tree,
        'additional_originals': added, 'additional_originals_count': 8,
        'synthetic_media_count': 1, 'runtime_files_including_synthetic_media': len(manifest['files']),
        'source_map_sha256': sha((PACKAGE / 'SOURCE-MAP.json').read_bytes()),
        'native_event_hook_already_exists': True, 'new_hook_added': False,
        'application_commit_created': False,
    }
    need(len(manifest['files']) == 150, 'BASE_141_PLUS_EIGHT_AND_ONE_MEDIA')


def bind_private_city_cache(runtime, root, report):
    in_owned(runtime.private_dir, root, 'RUNTIME_PRIVATE_ROOT_SCOPE')
    private = runtime.app_root / 'private'
    in_owned(private, root, 'APPLICATION_PRIVATE_ROOT_SCOPE')
    cache = private / 'cache'
    cache.mkdir(mode=0o700)
    (cache / 'vs_city').mkdir(mode=0o700)
    env_file = private / 'vs.env'
    need(env_file.is_file() and not env_file.is_symlink() and env_file.resolve().is_relative_to(root)
         and env_file.stat().st_uid == os.geteuid() and env_file.stat().st_mode & 0o777 == 0o600,
         'OWNED_CONFIG_FILE_REQUIRED')
    raw = env_file.read_bytes()
    need(b'VS_CACHE_DIR=' not in raw and raw.endswith(b'\n'), 'CITY_CACHE_NOT_PREBOUND')
    temporary = private / 'qa7417-env.new'
    native.write_private(temporary, raw + ('VS_CACHE_DIR=' + str(cache) + '\n').encode())
    os.replace(temporary, env_file)
    del raw
    previous_env = runtime._env

    def scoped_process_env(extra=None):
        need(cache.is_dir() and not cache.is_symlink() and cache.resolve().is_relative_to(root)
             and cache.stat().st_uid == os.geteuid() and cache.stat().st_mode & 0o777 == 0o700,
             'OWNED_CACHE_PROCESS_SCOPE')
        need(not extra or 'VS_CACHE_DIR' not in extra or extra['VS_CACHE_DIR'] == str(cache),
             'NO_CACHE_ENVIRONMENT_OVERRIDE')
        values = previous_env(extra)
        values['VS_CACHE_DIR'] = str(cache)
        return values

    runtime._env = scoped_process_env
    need(runtime._env().get('VS_CACHE_DIR') == str(cache), 'CITY_CACHE_PROCESS_BINDING')
    report['private_cache_binding'] = {
        'status': 'PASS', 'variable': 'VS_CACHE_DIR', 'owned_private_directory': True,
        'canonical_within_owned_root': cache.resolve().is_relative_to(root),
        'initial_city_cache_files': 0, 'native_postcommit_flush_scope': 'OWNED_PRIVATE_VS_CITY_ONLY',
        'private_config_and_process_environment_bound': True,
        'application_source_changed': False, 'private_values_exported': False,
    }


def settle(browsers, runtime, report):
    start = time.monotonic()
    polls = 0
    while True:
        polls += 1
        pending = {}
        for b in browsers:
            b.drain()
            pending[b.actor] = sum(r.get('finished_t') is None and not r.get('failed') for r in b.http)
        with runtime.process_lock:
            inflight = len(runtime.php_processes)
        if not any(pending.values()) and inflight == 0:
            break
        need(time.monotonic() - start < 25, 'NATIVE_REQUESTS_NOT_SETTLED_BEFORE_TEARDOWN')
        time.sleep(.04)
    need(not runtime.gateway_errors, 'NATIVE_GATEWAY_ERROR_BEFORE_TEARDOWN')
    report['teardown_boundary'] = {'status': 'PASS', 'polls': polls,
        'elapsed_ms': round((time.monotonic() - start) * 1000, 3),
        'observation_only': True, 'new_application_requests': 0,
        'pending_observed_requests_by_actor': pending, 'php_inflight': inflight}
    return report['teardown_boundary']


def main():
    signal.signal(signal.SIGTERM, terminate)
    parser = argparse.ArgumentParser()
    for key in ('commerce', 'qa65', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--photo-cgi-gate', type=Path, required=True)
    parser.add_argument('--photo-cgi-gate-sha256', required=True)
    for key in ('chrome', 'chromedriver', 'commit'):
        parser.add_argument('--' + key, required=True)
    args = parser.parse_args()
    need(os.geteuid() == 0 and PACKAGE.is_relative_to(Path('/tmp')), 'OWNED_WORKER_SCOPE')
    need(re.fullmatch(r'[a-f0-9]{40}', args.commit) is not None, 'CHECKOUT_PIN')
    root = owned_root()
    need(args.out.is_absolute() and args.out.is_dir() and not args.out.is_symlink()
         and args.out.resolve() == args.out and args.out.stat().st_uid == os.geteuid(),
         'COORDINATOR_OWNED_SANITIZED_OUTPUT_REQUIRED')
    report = {'schema': 'viksale.qa7417.adsrc-native-scenario/v1', 'status': 'BLOCKED',
        'started_utc': now(), 'checkout_commit': args.commit, 'candidate_commit': CANDIDATE,
        'environment': 'EXISTING_UBUNTU_NATIVE_CGI_HEADED_CHROME_XVFB_LOOPBACK_NAMESPACE',
        'steps': [], 'installations': 0, 'timeweb_requests': 0, 'external_mail_sent': 0,
        'real_payments': 0, 'production_data_used': False, 'access_policy_changed': False,
        'original_new_device_policy': 'BLOCKED_UNCHANGED', 'timeweb_admission': 'HOLD_UNCHANGED',
        'scenario_count': 1, 'publication_attempt_limit': 1, 'publication_ui_form_claim': False,
        'native_api_submission_from_authenticated_browser': True, 'moderation_approval_claim': False,
        'canonical_reference_in_private_input': True, 'original_static_legal_reference_used': False,
        'production_business_rows_used': False,
        'ACT_repeated': False, 'GROWTH_repeated': False, 'full_order_chain_repeated': False,
        'base_candidate_changed_files': 0, 'native_original_additions': 8, 'prepared_sessions': False}
    runtime = stage = database = password = None
    browsers = []
    short_paths = None
    policy_before = None
    try:
        report['photo_prelaunch_phase'] = 'CAPABILITY_GATE_BEFORE_RUNTIME_AND_SQL'
        gate, profile = validate_photo_gate(PACKAGE, args.photo_cgi_gate, args.photo_cgi_gate_sha256)
        report['photo_prelaunch_gate'] = {'status': 'PASS', 'gate_sha256': args.photo_cgi_gate_sha256,
            'source_receipt_sha256': gate['source_receipt_sha256'], 'profile_sha256': gate['profile_sha256'],
            'binary_sha256': gate['binary_sha256'], 'gd_module_sha256': gate['gd_module_sha256'],
            'baseline_module_sha256': gate['baseline_module_sha256'], 'image': gate['image'],
            'runtime_or_sql_allocated_before_gate': False}
        report['photo_prelaunch_phase'] = 'GATE_ACCEPTED'
        short_paths = ShortBrowserPaths()
        need(re.fullmatch(r':[0-9]+(?:\.0)?', os.environ.get('DISPLAY', '')) is not None,
             'EXISTING_XVFB_DISPLAY_REQUIRED')
        xauthority = Path(os.environ.get('XAUTHORITY', '/nonexistent'))
        need(xauthority.is_absolute() and xauthority.is_file() and not xauthority.is_symlink()
             and xauthority.resolve() == xauthority and xauthority.is_relative_to(root)
             and xauthority.stat().st_uid == 0 and xauthority.stat().st_mode & 0o777 == 0o600,
             'OWNED_XAUTHORITY_REQUIRED')
        report['xvfb_resources'] = capture_xvfb()
        stage = Path(tempfile.mkdtemp(prefix='qa7417-source-', dir=root))
        stage.chmod(0o700)
        full, manifest, archive, source_manifest = native.source_inputs(
            argparse.Namespace(commerce_archive=args.commerce, qa65_archive=args.qa65), stage, report)
        need(report['sources']['candidate_tree_sha256'] == BASE_TREE
             and report['sources']['candidate_files'] == 141, 'UNCHANGED_BASE_CANDIDATE_PIN')
        report['sources']['inherited_application_bytes_modified_interpretation'] = (
            'Accepted 136-to-141 base assembly only; QA7417 preserves all141 accepted bytes and separately attaches8 originals')
        report['sources']['base_archive_only_original_contact_bearing_source_republished'] = (
            report['sources'].pop('original_contact_bearing_source_republished'))
        report['sources']['static_legal_reference_attachment'] = {
            'classification': 'ORIGINAL_STATIC_LEGAL_REFERENCE', 'synthetic': False,
            'repackaged_input': True, 'runtime_webroot_included': False,
            'result_body_exported': False, 'reference_sha256': '9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25'}
        report['sources']['original_contact_bearing_source_republished_scope'] = (
            'Inherited false describes the141 source assembly only; one original static legal reference is a separate declared input')
        add_original_sources(full, manifest, report)
        runtime = native.make_runtime(full, manifest)
        install_close_guard(runtime, root, report)
        runtime.__enter__()
        in_owned(runtime.private_dir, root, 'NATIVE_RUNTIME_OWNED_ROOT')
        for name, pin in [('synthetic-fixture-supplement.sql', '4c6705b65990ab4649f0d8f624e46779fbe08fdcf3b3ca3f2f2b8da3d29e2f9b'),
                          ('customer-auth-ddl.sql', 'abeae085e1f598ba168902e750059a4f9c018ea7d54c1a47b90316d4661f2ac2')]:
            need(sha((PACKAGE / 'environment' / name).read_bytes()) == pin, 'UNCHANGED_AUTH_FIXTURE_PIN')
        database, password = native.bootstrap(runtime, archive, source_manifest, report)
        bind_private_city_cache(runtime, root, report)
        policy_before = policy_snapshot(runtime, database)
        step(report, 'ADSRC_SCHEMA_FIXTURE_AND_COMPLETE_PREFLIGHT',
             lambda: prepare_schema(runtime, database, report,
                                    legal_reference=PACKAGE / 'reference' / 'publication-consent.2026-10-10.txt'))
        need(policy_before == policy_snapshot(runtime, database), 'SCHEMA_PREPARATION_CHANGED_ACCESS_POLICY')
        report['environment_versions'] = {'php_cli': runtime.cli_profile, 'mysql': runtime.mysql_version,
                                          'php_lint_files': runtime.php_linted_files}
        report['database_isolation'] = {'fresh_private_datadir': True,
            'database_fingerprint': sha(database.encode()), 'shared_with_other_scenario': False,
            'root_wrapper_namespace_receipt_required': True}
        runtime.setup_mail()
        report['photo_environment'] = bind_photo(runtime, root, PACKAGE, args.photo_cgi_gate,
                                                  args.photo_cgi_gate_sha256)
        report['mail_preflight'] = runtime.preflight()
        need(all(x == 0 for x in runtime.receiver.accepted.values()), 'PREBROWSER_LOCAL_DELIVERY_ZERO')
        runtime.start_gateway()

        def make_browser(actor):
            private = short_paths.allocate(actor)
            try:
                b = Browser(private, runtime.tls_port, runtime.spki, args.chrome, args.chromedriver, actor,
                            display=os.environ['DISPLAY'], xauthority=os.environ['XAUTHORITY'])
            except Exception as error:
                report.setdefault('browser_initialization_failures', []).append({
                    'actor': actor, 'cleanup_confirmed': getattr(error, 'browser_cleanup_confirmed', False)})
                raise
            browsers.append(b)
            report.setdefault('short_browser_paths', []).append(short_paths.inspect(actor, b.private))
            identity = b.js('return {ua:navigator.userAgent,webdriver:navigator.webdriver};')
            need('Chrome/' in identity['ua'] and 'HeadlessChrome' not in identity['ua']
                 and identity['webdriver'] is True, 'NATIVE_HEADED_BROWSER_IDENTITY')
            report.setdefault('browser_identities', []).append({'actor': actor,
                'user_agent': identity['ua'], 'navigator_webdriver': True,
                'user_agent_override': False, 'webdriver_signal_hidden': False, 'headless': False})
            return b

        customer = make_browser('customer')
        customer_login(customer, runtime, report)
        def authenticated_staff_after_publication():
            nonlocal password
            staff = make_browser('staff')
            staff_login(staff, runtime, password, report)
            password = None
            return staff

        result = run_adsrc_probe(customer, authenticated_staff_after_publication,
                                 runtime, database, report, args.out)
        report['adsrc_result'] = result
        if result.get('status') == 'FAIL':
            raise BusinessMismatch(result.get('reason') or 'ADSRC_NATIVE_SEMANTIC_MISMATCH')
        need(result.get('status') == 'PASS_NATIVE_ADSRC_TO_P59_SYNTHETIC_ONLY', 'ADSRC_NATIVE_CHAIN_NOT_PASS')
        step(report, 'NATIVE_REQUESTS_SETTLED_BEFORE_TEARDOWN', lambda: settle(browsers, runtime, report))
        report['schema_after_scenario'] = verify_schema(runtime, database)
        need(policy_before == policy_snapshot(runtime, database), 'EXISTING_POLICY_OR_ROLE_CHANGED')
        report['status'] = 'PASS'
    except Exception as error:
        report['status'] = 'FAIL' if isinstance(error, BusinessMismatch) else 'BLOCKED'
        report['reason'] = label(error)
        report['error_type'] = type(error).__name__
        report['runtime_phase'] = getattr(runtime, 'phase', None)
    finally:
        password = None
        if not TERMINATING and runtime and browsers:
            try:
                if 'teardown_boundary' not in report:
                    settle(browsers, runtime, report)
            except Exception as error:
                report['teardown_reason'] = label(error)
                report['status'] = 'BLOCKED'
        report['browser_receipts'] = []
        for b in browsers:
            try:
                if not TERMINATING:
                    report['browser_receipts'].append({'actor': b.actor, **b.safe_observations()})
            except Exception:
                report['browser_receipts'].append({'actor': b.actor, 'reason': 'FINAL_BROWSER_RECEIPT_UNAVAILABLE'})
            if not b.close():
                report['status'] = 'BLOCKED'
        browser_closed = all(b.cleanup_ok for b in browsers) and all(
            x['cleanup_confirmed'] for x in report.get('browser_initialization_failures', []))
        report['short_browser_cleanup'] = (short_paths.close(browser_closed) if short_paths else
            {'status': 'NOT_ALLOCATED', 'actor_paths': 0})
        if report['short_browser_cleanup']['status'] == 'BLOCKED':
            report['status'] = 'BLOCKED'
        if not TERMINATING and runtime and database and getattr(runtime, 'trace_path', None):
            try:
                native.postconditions(runtime, database, report)
                report['extended_source_after'] = {'base_141_all_exact': report['source_after_run']['all_exact'],
                    'additional_eight_all_exact': report['source_after_run']['all_exact'],
                    'extended_native_files': 149,
                    'extended_native_tree_sha256': report['source_attachment']['extended_native_tree_sha256'],
                    'unchanged_synthetic_media_files': 1,
                    'observed_runtime_files': report['source_after_run']['files']}
                need(all(x == 0 for x in report['database_postconditions']['counts'].values()),
                     'UNEXPECTED_COMMERCE_WRITE')
                need(report['native_http']['fatal_requests'] == 0 and not report['gateway']['errors'],
                     'NATIVE_RUNTIME_ERROR')
                report['native_login_delivery_boundary'] = login_delivery_boundary(report, runtime.receiver.accepted)
                after = policy_snapshot(runtime, database)
                need(policy_before == after, 'POLICY_OR_ROLE_POSTCONDITION_CHANGED')
                report['policy_preservation'] = {'status': 'PASS', 'before': policy_before, 'after': after,
                    'exact_QA748_auth_fixture_reused': True, 'staff_role': 'moderator',
                    'original_owner_device_claim': False}
                report['schema_final'] = verify_schema(runtime, database)
            except Exception as error:
                report['postcondition_reason'] = label(error)
                report['status'] = 'BLOCKED'
        if runtime:
            try:
                runtime.close()
            except Exception:
                report['status'] = 'BLOCKED'
        if runtime:
            report['photo_cleanup'] = photo_cleanup(runtime)
            if report['photo_cleanup']['status'] == 'BLOCKED':
                report['status'] = 'BLOCKED'
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        clean = (browser_closed and report['short_browser_cleanup']['status'] != 'BLOCKED')
        report['cleanup'] = {'native': runtime.cleanup_report if runtime else None,
            'browsers_closed': clean, 'browser_details': [b.cleanup_details for b in browsers],
            'staging_removed': stage is None or not stage.exists(),
            'completed': bool(runtime and runtime.cleanup_ok and clean and stage and not stage.exists())}
        if not report['cleanup']['completed']:
            report['status'] = 'BLOCKED'
        report['terminated'] = TERMINATING
        reference = report.get('adsrc_schema', {}).get('legal_reference', {})
        report['original_static_legal_reference_used'] = (
            reference.get('type') == 'ORIGINAL_STATIC_LEGAL_REFERENCE'
            and reference.get('sha256') == '9753c61cc44817ef6c1a4fad7fa4a473ee884d1194001c3875275ac830506f25')
        report['finished_utc'] = now()
        (args.out / 'QA7417-ADSRC.json').write_bytes(safe_report(report))
    return 0 if report['status'] == 'PASS' else 1 if report['status'] == 'FAIL' else 2


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'status': 'BLOCKED', 'reason': label(error),
                          'error_type': type(error).__name__, 'phase': 'PRE_RECEIPT'},
                         ensure_ascii=True, separators=(',', ':')))
        raise SystemExit(2)
