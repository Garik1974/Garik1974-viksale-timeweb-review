"""Pin accepted safe JSON evidence and derive profile comparisons, without executing PHP."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASELINE = 'b6a0dd66855619a27188d5a808480c294fdaa397'
REPO = 'Garik1974/Garik1974-viksale-timeweb-review'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(b):
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()


def main():
    by_path = {r['path']: r for r in json.loads((OUT/'BASELINE-BLOB-PINS.json').read_text())['entries']}
    pairs = [
        ('branches/native-account/actual/QA73-NATIVE-CONTINUATION.json', 'reviews/qa73-main33-continuation-20261205/evidence/native/QA73-NATIVE-CONTINUATION.json'),
        ('branches/native-account/actual/QA73-NATIVE-INPUT-RECEIPT.json', 'reviews/qa73-main33-continuation-20261205/evidence/native/QA73-NATIVE-INPUT-RECEIPT.json'),
        ('branches/native-account/actual/QA73-NATIVE-ARTIFACT-VERIFICATION.json', 'reviews/qa73-main33-continuation-20261205/evidence/native/QA73-NATIVE-ARTIFACT-VERIFICATION.json'),
        ('output/VikSale-QA73-Continuation/evidence/board/003/qa73-board.json', 'reviews/qa73-main33-continuation-20261205/evidence/board/003/qa73-board.json'),
        ('qa74-1/mail/evidence/run-47545143550/QA741-MAIL-RESULT.json', 'reviews/qa74-1-20261205/mail/evidence/run-47545143550/QA741-MAIL-RESULT.json'),
        ('qa74-1/mail/evidence/run-47545143550/QA741-EXECUTOR-RESULT.json', 'reviews/qa74-1-20261205/mail/evidence/run-47545143550/QA741-EXECUTOR-RESULT.json'),
    ]
    receipts = []
    evidence = OUT/'evidence'
    evidence.mkdir(exist_ok=True)
    for local, remote in pairs:
        b = (ROOT/local).read_bytes()
        expected = by_path[remote]
        assert blob(b) == expected['sha'] and len(b) == expected['size']
        dst = evidence/Path(local).name
        if dst.exists(): assert dst.read_bytes() == b
        else: dst.write_bytes(b)
        receipts.append({'path': 'evidence/' + dst.name, 'bytes': len(b), 'sha256': sha(b),
                         'git_blob_sha1': blob(b), 'matches_baseline_blob': True,
                         'source_url': f'https://github.com/{REPO}/blob/{BASELINE}/{remote}'})
    native = json.loads((evidence/'QA73-NATIVE-CONTINUATION.json').read_text())
    board = json.loads((evidence/'qa73-board.json').read_text())
    mail = json.loads((evidence/'QA741-MAIL-RESULT.json').read_text())
    executor = json.loads((evidence/'QA741-EXECUTOR-RESULT.json').read_text())
    assert native['status'] == 'PASS' and mail['status'] == executor['status'] == 'PASS'
    mail_profiles = [s['php'] for s in mail['steps']]
    assert len(mail_profiles) == 9 and all(s['status'] == 'PASS' for s in mail['steps'])
    required_php = ['PDO', 'pdo_mysql', 'mbstring', 'ctype', 'json', 'session', 'hash', 'openssl', 'filter', 'fileinfo']
    report = {
        'schema': 'viksale.qa742.profile-comparison/v1',
        'status': 'PASS_SOURCE_AND_ACCEPTED_PROFILE_COMPARISON',
        'no_new_runtime_tests': True,
        'baseline_commit': BASELINE,
        'native_login': {
            'accepted_actions_run_id': 47532889516,
            'input_sha256': native['archive_sha256'],
            'measured_php': native['native']['versions']['php'],
            'measured_web_handler': native['native']['versions']['cgi_binary'],
            'measured_mysql': native['native']['versions']['mysql'],
            'measured_chrome': native['chrome']['chrome_version'],
            'measured_playwright': native['chrome']['playwright_version'],
            'measured_package_versions': native['provision']['packages'],
            'profile': native['native']['versions']['profile'],
            'required_php_version_by_frozen_harness': '8.3.x; accepted observation is 8.3.6',
            'project_wide_minimum_php_not_claimed': True,
            'required_php_extensions_checked_in_successful_runtime_gate': required_php,
            'gate_source': 'qa73_native:runtime/native_runtime.py PHP_CAPABILITIES',
            'gate_proof_kind': 'SOURCE_GUARD_PLUS_COMPLETED_ACCEPTED_RUNTIME_NOT_INDEPENDENT_MODULE_DUMP',
            'php_extension_load_arguments': ['pdo','mysqlnd','pdo_mysql','mbstring','ctype','fileinfo','iconv'],
            'native_db_source_requirements': {
                'source': 'private/hosting/FullBoardEnvironment.php::vsFullBoardMysqlVersionAllowed / vsFullBoardAssertDatabase',
                'mysql_version_at_least': '8.0', 'mariadb_rejected': True,
                'configured_server_version_must_equal_actual': True,
                'driver': 'mysql', 'emulate_prepares': False, 'persistent': False, 'errmode': 'EXCEPTION',
                'expected_schema_account_port_compared_in_native_gateway': True,
            },
            'source_apis_for_login': ['mb_check_encoding','mb_strtolower','mb_substr','random_bytes','random_int',
                                      'hash_hmac','hash_equals','password_verify','session_start','session_regenerate_id',
                                      'PDO::prepare','JSON_THROW_ON_ERROR'],
            'prior_mail_transport': 'PHP_MAIL_TO_OWNED_PROCESS_TO_LOOPBACK_SMTP',
            'closed_test_mail_candidate_used_by_qa73_native_http': False,
            'accepted_scope': 'native customer account, logout button, guest denial; original OTP setup reused',
            'staff_full_http_not_credited': True,
        },
        'board_same_id': {
            'accepted_status': board['status'],
            'measured_php': board['runtime']['php'],
            'measured_mysql': board['runtime']['mysql'],
            'measured_gd_webp_capability': board['gd_webp_capability_measured'],
            'source_photo_requirement': 'gd with WEBP; measured in QA73 Board primary result',
            'native_login_exercised': board['native_login_exercised'],
            'scope': 'separate Board schema and synthetic fixtures, not a commerce root or the new mail overlay',
        },
        'closed_mail': {
            'accepted_actions_run_id': 47545143550,
            'observed_at_utc': mail['observed_at_utc'],
            'workflow_commit': executor['workflow_commit'],
            'input_archive_sha256': executor['input_archive_sha256'],
            'candidate_sha256': mail['candidate_sha256'],
            'native_gateway_sha256': mail['native_gateway_sha256'],
            'same_native_gateway_as_qa73': True,
            'measured_php': mail_profiles[0]['php_version'],
            'measured_sapi': mail_profiles[0]['php_sapi'],
            'all_nine_observations_same_php_profile': all({k:v for k,v in p.items() if k in ['php_version','php_sapi','mbstring_loaded','php_mail_disabled','allow_url_fopen_disabled']} ==
                                                         {k:v for k,v in mail_profiles[0].items() if k in ['php_version','php_sapi','mbstring_loaded','php_mail_disabled','allow_url_fopen_disabled']} for p in mail_profiles),
            'mbstring_loaded': True, 'php_mail_disabled': True, 'allow_url_fopen_disabled': True,
            'source_function_requirements': ['vsFullBoardConfig','mb_check_encoding','mb_strcut','stream_socket_client',
                                             'array_is_list','str_starts_with','str_ends_with','filter_var'],
            'mysql_required_or_tested': False,
            'environment': mail['environment'],
            'windows_version': executor['windows_version'],
            'windows_python_version': executor['windows_python_version'],
            'rootfs_sha256': executor['rootfs_sha256'],
            'passed_cases': [s['case'] for s in mail['steps']],
            'accepted_message_count': mail['receiver']['counts']['accepted_messages'],
            'credit_condition': 'exact candidate/gateway/input and measured PHP8.3.6 CLI mbstring configuration only; no carryover to a changed profile or future HTTP wiring',
            'full_customer_or_staff_http_login_tested_in_qa741': False,
            'callback_selected_in_existing_native_http_package': False,
        },
        'target_timeweb_php_or_bindings_remeasured': False,
        'future_profile_rule': 'New version/SAPI/server/module/wiring combination must be recorded separately; prior PASS is not a new runtime result.',
        'evidence': receipts,
        'line_endings': {
            'native_git_lf_sha256': '4e7024b4243dc903d73eab16e3a764d550c0052bbb141ca7946899154aff9d93',
            'native_runtime_crlf_sha256': '3b574dbccefeb9fbc5b66d5f5c4b6f967bd0c862cc1fef085ff6340f39fc3c9d',
            'verification_receipt': 'evidence/QA73-NATIVE-ARTIFACT-VERIFICATION.json',
            'copied_evidence_matches_git_bytes': True,
            'original_runtime_hash_not_assigned_to_lf_copy': True,
        },
    }
    (OUT/'QA742-RUNTIME-PROFILES.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':'PASS','baseline_evidence_blobs_checked':len(receipts),'mail_cases_reused':9,'new_runtime_tests':0}))


if __name__ == '__main__':
    main()
