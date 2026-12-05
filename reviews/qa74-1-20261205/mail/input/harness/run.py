#!/usr/bin/env python3
"""Actual PHP/native gateway -> authenticated closed loopback SMTP acceptance.

Required explicit mode: DISPOSABLE_VM_LOOPBACK. No kernel egress-denial claim.
Run only in the coordinator-provided disposable executor, never on Timeweb.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import subprocess
import sys
import tempfile

from sink import Sink, COUNTERS


TARGET = 'https://viksale-review-cc131013.tw1.ru/'
PROFILE = 'viksale.closed-test-smtp/v1'
BASELINE = '4cb96d75e0dc90d7562f4c029a70a1990abd3584'
NATIVE = ('private/hosting/FullBoardEnvironment.php',
          'private/hosting/PrivateWebFiles.php', 'private/board-database.php')
MODE = 'DISPOSABLE_VM_LOOPBACK'
DISABLED = ','.join(('mail', 'mb_send_mail', 'exec', 'system', 'passthru',
    'shell_exec', 'popen', 'proc_open', 'putenv', 'curl_exec', 'curl_multi_exec',
    'fsockopen', 'pfsockopen', 'socket_connect', 'socket_create', 'socket_sendto',
    'stream_socket_sendto', 'stream_socket_server', 'stream_socket_accept',
    'gethostbyname', 'gethostbynamel', 'dns_get_record', 'checkdnsrr', 'getmxrr',
    'file_put_contents', 'rename', 'unlink', 'mkdir', 'rmdir', 'chmod', 'chown',
    'chgrp', 'copy', 'touch', 'symlink', 'link', 'ini_set'))


class Stop(Exception):
    pass


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return value.replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\r\n')


def safe_php_case(php, runner, app, request):
    process = subprocess.run([php, '-n', '-d', 'extension=mbstring',
        '-d', 'display_errors=0', '-d', 'display_startup_errors=0', '-d', 'log_errors=0',
        '-d', 'allow_url_fopen=0', '-d', 'allow_url_include=0',
        '-d', 'disable_functions=' + DISABLED, str(runner), str(app)],
        input=json.dumps(request, ensure_ascii=True).encode('ascii'),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=20, cwd=str(app), env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
    if process.returncode != 0 or len(process.stdout) > 8192:
        raise Stop('PHP_CASE_PROCESS_FAILED_NO_RAW_OUTPUT')
    try:
        result = json.loads(process.stdout)
    except Exception:
        raise Stop('PHP_CASE_PRIVATE_OUTPUT_INVALID') from None
    if result.get('status') != 'OBSERVED':
        raise Stop('PHP_CASE_NOT_OBSERVED')
    if not result.get('mbstring_loaded') or not result.get('php_mail_disabled') or not result.get('allow_url_fopen_disabled'):
        raise Stop('PHP_RUNTIME_GUARD_FAILED')
    if result.get('php_sapi') != 'cli' or not isinstance(result.get('php_version'), str):
        raise Stop('PHP_RUNTIME_KIND_UNEXPECTED')
    # Do not forward arbitrary child fields even if a future child changes.
    allowed = ('accepted', 'transport_connect_invocations', 'all_transport_targets_literal_loopback',
               'php_version', 'php_sapi', 'mbstring_loaded', 'php_mail_disabled', 'allow_url_fopen_disabled')
    return {key: result[key] for key in allowed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--package-root', required=True)
    parser.add_argument('--artifact-dir', required=True)
    parser.add_argument('--isolation-mode', required=True, choices=[MODE])
    args = parser.parse_args()
    root = Path(args.package_root).resolve()
    artifacts = Path(args.artifact_dir).resolve()
    report = {
        'schema': 'viksale.qa74-1.closed-test-mail-acceptance/v1', 'status': 'BLOCKED',
        'baseline_commit': BASELINE, 'target_origin_metadata_only': TARGET,
        'observed_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'environment': {'mode': MODE, 'disposable_vm_attested_by_coordinator': True,
            'sink_bind': '127.0.0.1', 'random_port': True, 'ephemeral_authentication': True,
            'kernel_egress_denial_claimed': False, 'timeweb_runtime_claimed': False},
        'steps': [], 'cleanup': {'completed': False},
        'safety': {'timeweb_requests': 0, 'timeweb_file_or_database_writes': 0,
            'external_mail_recipients_used': False, 'raw_otp_or_messages_exported': False,
            'real_payments': False, 'native_login_acceptance_repeated': False},
    }
    sink, temp = None, None
    try:
        if root != Path(__file__).resolve().parent.parent or os.name != 'posix':
            raise Stop('PACKAGE_OR_OS_GUARD')
        if artifacts == root or root in artifacts.parents:
            raise Stop('ARTIFACTS_MUST_BE_OUTSIDE_IMMUTABLE_INPUT')
        manifest = json.loads((root / 'INPUT-MANIFEST.json').read_text())
        entries = manifest['files']
        for item in entries:
            p = root / item['path']
            if p.is_symlink() or not p.is_file() or p.stat().st_size != item['bytes'] or sha(p) != item['sha256']:
                raise Stop('INPUT_PIN_MISMATCH')
        report['input_files_verified'] = len(entries)
        report['input_manifest_sha256'] = sha(root / 'INPUT-MANIFEST.json')
        php = shutil.which('php')
        if not php:
            raise Stop('ISOLATED_PHP_NOT_AVAILABLE')
        report['environment']['python_version'] = platform.python_version()
        report['environment']['kernel'] = platform.release()
        temp = tempfile.TemporaryDirectory(prefix='viksale-qa741-mail-')
        work = Path(temp.name)
        os.chmod(work, 0o700)
        app = work / 'app'
        (app / 'config').mkdir(parents=True)
        for name in NATIVE:
            dst = app / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / 'native' / name, dst)
        candidate = 'private/test-mail/ClosedTestLoginMail.php'
        destination = app / candidate
        destination.parent.mkdir(parents=True)
        shutil.copyfile(root / 'candidate' / candidate, destination)
        report['candidate_sha256'] = sha(destination)
        report['native_gateway_sha256'] = sha(app / NATIVE[0])
        report['native_gateway_exact_unmodified'] = sha(app / NATIVE[0]) == 'd73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6'
        if not report['native_gateway_exact_unmodified']:
            raise Stop('NATIVE_GATEWAY_PIN')
        config = '''<?php
declare(strict_types=1);
$policy = json_decode(file_get_contents(__DIR__ . '/test-policy.json'), true, 12, JSON_THROW_ON_ERROR);
return ['version'=>1, 'enabled'=>true,
    'board_origin'=>'https://viksale-review-cc131013.tw1.ru',
    'shop_origin'=>'https://shop.viksale-test.example',
    'mail'=>['enabled'=>true, 'test_only'=>$policy['test_only'] ?? null,
             'test_policy'=>$policy['test_policy'] ?? null,
             'send'=>require dirname(__DIR__) . '/private/test-mail/ClosedTestLoginMail.php']];
'''
        (app / 'config/full-board.php').write_text(config)
        os.chmod(app / 'config/full-board.php', 0o600)
        recipients = {'customer_login': 'customer.qa741@viksale-test.invalid',
                      'staff_login': 'staff.qa741@viksale-test.invalid'}
        expected = {}
        for kind, subject in (('customer_login', 'Код входа в ВикСейл'),
                              ('staff_login', 'Код входа сотрудника ВикСейл')):
            otp = f'{secrets.randbelow(1000000):06d}'
            body = 'Код входа: ' + otp + '\nСрок действия — 10 минут. Никому не сообщайте код.'
            expected[kind] = {'to': recipients[kind], 'subject': subject, 'body': body,
                              'canonical_body': canonical(body)}
        auth_token = secrets.token_hex(32)
        sink = Sink(auth_token, expected, secrets.token_bytes(32))
        if sink.server_address[0] != '127.0.0.1' or sink.server_address[1] < 1024:
            raise Stop('SINK_BIND_GUARD')
        sink.thread.start()
        policy = {'test_only': True, 'test_policy': {
            'enabled': True, 'profile': PROFILE, 'host': '127.0.0.1',
            'port': sink.server_address[1], 'auth_token': auth_token,
            'allowlist': {kind: [address] for kind, address in recipients.items()}}}
        cases = [
            ('CUSTOMER_DELIVERY', 'customer_login', recipients['customer_login'], True, None),
            ('STAFF_DELIVERY', 'staff_login', recipients['staff_login'], True, None),
            ('OUTSIDE_ALLOWLIST_CUSTOMER', 'customer_login', 'outside.qa741@viksale-test.invalid', False, None),
            ('OUTSIDE_ALLOWLIST_STAFF', 'staff_login', 'outside.qa741@viksale-test.invalid', False, None),
            ('CROSS_PURPOSE_RECIPIENT', 'customer_login', recipients['staff_login'], False, None),
            ('CRLF_RECIPIENT', 'customer_login', recipients['customer_login'] + '\r\nBcc: other@viksale-test.invalid', False, None),
            ('UNKNOWN_PURPOSE', 'unrecognized_login', recipients['customer_login'], False, None),
            ('TEST_MODE_DISABLED', 'customer_login', recipients['customer_login'], False, 'disabled'),
            ('POLICY_MISSING', 'customer_login', recipients['customer_login'], False, 'missing'),
        ]
        for label, kind, recipient, accepted, mutation in cases:
            cfg = json.loads(json.dumps(policy))
            if mutation == 'disabled':
                cfg['test_only'] = False
            if mutation == 'missing':
                cfg.pop('test_policy')
            policy_path = app / 'config/test-policy.json'
            policy_path.write_text(json.dumps(cfg))
            os.chmod(policy_path, 0o600)
            before = sink.snapshot()
            example = expected.get(kind, expected['customer_login'])
            observed = safe_php_case(php, root / 'harness/php_case.php', app,
                {'kind': kind, 'to': recipient, 'subject': example['subject'], 'body': example['body']})
            after = sink.snapshot()
            delta = {key: after['counts'][key] - before['counts'][key] for key in COUNTERS}
            checks = {
                'expected_callback_result': observed['accepted'] is accepted,
                'exact_transport_invocation_count': observed['transport_connect_invocations'] == (1 if accepted else 0),
                'literal_loopback_only': observed['all_transport_targets_literal_loopback'] is True,
                'exact_tcp_connection_count': delta['tcp_connections'] == (1 if accepted else 0),
                'exact_rcpt_count': delta['rcpt_commands'] == (1 if accepted else 0),
                'exact_data_count': delta['data_commands'] == (1 if accepted else 0),
                'exact_receiver_acceptance_count': delta['accepted_messages'] == (1 if accepted else 0),
                'no_protocol_error': delta['protocol_errors'] == 0,
                'no_spool_created': after['spool_files_created'] == 0,
                'no_delivery_queue': after['queue_backend_configured'] is False,
            }
            if not accepted:
                checks['all_receiver_counters_unchanged'] = all(value == 0 for value in delta.values())
                checks['no_new_receipt'] = len(after['receipts']) == len(before['receipts'])
            step = {'case': label, 'purpose': kind if kind in expected else 'UNKNOWN_PURPOSE',
                    'status': 'PASS' if all(checks.values()) else 'FAIL',
                    'php': observed, 'receiver_counter_delta': delta, 'checks': checks}
            report['steps'].append(step)
            if step['status'] != 'PASS':
                raise Stop('ACCEPTANCE_CASE_FAILED')
        final = sink.snapshot()
        report['receiver'] = final
        report['transport_measurement'] = {
            'php_invocation_spy_delegates_to_real_global_stream_socket_client': True,
            'native_gateway_not_stubbed_or_rewritten': True,
            'tcp_accept_and_smtp_data_independently_counted_by_receiver': True,
            'payload_verified_in_receiver_memory_only': True,
            'receipt_success_is_not_a_stub_boolean': True}
        if final['counts']['accepted_messages'] != 2 or len(final['receipts']) != 2:
            raise Stop('FINAL_RECEIPT_COUNT_MISMATCH')
        report['status'] = 'PASS'
        report['phase'] = 'FINISHED'
    except Stop as error:
        report['reason'] = str(error)
        if report['steps']:
            report['status'] = 'FAIL'
    except subprocess.TimeoutExpired:
        report['reason'] = 'PRIVATE_PHP_TIMEOUT_NO_RAW_OUTPUT'
        report['status'] = 'FAIL'
    except Exception:
        report['reason'] = 'PRIVATE_HARNESS_ERROR_NO_RAW_OUTPUT'
        report['status'] = 'FAIL'
    finally:
        if sink is not None:
            if sink.thread.is_alive():
                sink.shutdown()
                sink.thread.join(timeout=3)
            sink.server_close()
        if temp is not None:
            temp_path = temp.name
            temp.cleanup()
            report['cleanup'] = {'completed': not Path(temp_path).exists(),
                                 'ephemeral_policy_and_raw_test_inputs_removed': not Path(temp_path).exists(),
                                 'sink_listener_closed': True}
        else:
            report['cleanup'] = {'completed': True, 'runtime_not_created': True}
    artifacts.mkdir(parents=True, exist_ok=True)
    output = artifacts / 'QA741-MAIL-RESULT.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'artifact': output.name,
                      'steps': len(report['steps']), 'cleanup': report['cleanup']['completed']}))
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
