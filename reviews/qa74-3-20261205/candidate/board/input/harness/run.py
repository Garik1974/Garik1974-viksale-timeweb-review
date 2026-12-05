#!/usr/bin/env python3
"""QA743: disposable native HTTP OTP → photo/listing → staff OTP → public card.

Run only in the separately imported WSL1 sandbox selected by the outer runner.
No source or configuration is read from Timeweb. No old acceptance main runs.
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import tempfile

from common import (ARCHIVES, BOARD_ORDER, Blocked, Failed, need, require, digest,
                    utc, read_file, pin, verify_entries, extract, write_private, json_bytes)
from runtime import load_runtime, runtime_type, versions
from fixtures import prepare, RECIPIENTS
from sink import Sink
from http_flow import run as http_flow

PACKAGE = Path('/opt/viksale-qa743-board')
ARTIFACTS = Path('/opt/viksale-qa743-board-results')
RESULT = 'QA743-BOARD-RESULT.json'


def manifests(roots):
    native = json.loads(read_file(roots['native'], 'MANIFEST.json'))
    need(verify_entries(roots['native'], native['files']) == 404, 'NATIVE_MANIFEST_CLOSURE')
    native_app = json.loads(read_file(roots['native'], 'APP-MANIFEST.json'))['app']
    need(verify_entries(roots['native'] / 'app', native_app) == 383, 'NATIVE_APP_CLOSURE')
    board_root = roots['board'] / 'inputs'
    board = json.loads(read_file(board_root, 'manifest.json'))
    need(board['source_commit'] == '7d988dd1ee0fe626c6937d6f7c504486d5a09112'
         and board['application_php_changes'] == 0, 'BOARD_SOURCE_PIN')
    need(verify_entries(board_root / 'app', board['app']) == 382
         and verify_entries(board_root, board['ddl']) == 15
         and set(x['path'] for x in board['ddl']) == {'ddl/' + x for x in BOARD_ORDER}, 'BOARD_MANIFEST_CLOSURE')
    for name, sha in board['config'].items():
        need(digest(read_file(board_root / 'config', name)) == sha, 'BOARD_CONFIG_PIN')
    need(len(board['config']) == 2, 'BOARD_CONFIG_CLOSURE')
    n = {e['path']: e['sha256'] for e in native_app}
    b = {e['path']: e['sha256'] for e in board['app']}
    overlap = n.keys() & b.keys()
    need(len(overlap) == 380 and all(n[k] == b[k] for k in overlap), 'NATIVE_BOARD_COMMON_SOURCE_MISMATCH')
    need(b.keys() - n.keys() == {'private/submit/addad_hints.json', 'private/submit/addad_schemas.json'},
         'BOARD_ADDITIVE_FORM_SCOPE')
    mail = json.loads(read_file(roots['mail'], 'INPUT-MANIFEST.json'))
    need(verify_entries(roots['mail'], mail['files']) == 10, 'MAIL_MANIFEST_CLOSURE')
    for path in ('private/hosting/FullBoardEnvironment.php', 'private/board-database.php', 'private/hosting/PrivateWebFiles.php'):
        need(read_file(roots['mail'] / 'native', path) == read_file(board_root / 'app', path), 'MAIL_NATIVE_GATEWAY_MISMATCH')
    return board, {'native': {'manifest_file_pins': 404, 'app_file_pins': 383},
                   'board': {'app_file_pins': 382, 'ddl_file_pins': 15, 'config_file_pins': 2,
                             'native_shared_exact_app_files': 380, 'additive_form_json_files': 2},
                   'mail': {'manifest_file_pins': 10, 'archive_members': 11,
                            'native_gateway_files_exactly_match_board': 3}}


def emit(artifacts, name, body):
    need(re.fullmatch(r'[A-Za-z0-9._/-]{1,120}', name) is not None, 'ARTIFACT_PATH_SHAPE')
    parts = Path(name).parts
    need((len(parts) == 1 and name.endswith('.json')) or
         (len(parts) == 2 and parts[0] == 'MEDIA' and Path(name).suffix in ('.png', '.webp')),
         'ARTIFACT_ALLOWLIST')
    need('..' not in parts and not Path(name).is_absolute() and len(body) <= 4 * 1024 * 1024, 'ARTIFACT_SCOPE')
    target = artifacts / name
    write_private(target, body)
    return {'path': name, 'bytes': len(body), 'sha256': digest(body)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--package-root', required=True, type=Path)
    parser.add_argument('--artifact-dir', required=True, type=Path)
    parser.add_argument('--isolation-mode', required=True)
    args = parser.parse_args()
    report = {'schema': 'viksale.qa743.board-http/v1', 'status': 'BLOCKED',
              'started_at_utc': utc(), 'phase': 'GUARDS', 'outcome': {'steps': []},
              'timeweb_requests': 0, 'production_data_read': False, 'production_database_dumped': False,
              'external_mail_sent': 0, 'real_payments': False, 'old_acceptance_mains_reexecuted': False,
              'isolation': {'mode': 'DISPOSABLE_VM_LOOPBACK', 'new_independent_vm_and_wsl_required': True,
                            'fresh_owned_mysql_only': True, 'service_bind': '127.0.0.1',
                            'http_and_smtp_client_destination': '127.0.0.1',
                            'dns_for_target_used': False, 'kernel_egress_firewall_claimed': False,
                            'php_mail_and_sendmail_fallback_disabled': True,
                            'php_stream_socket_client_retained_for_frozen_loopback_callback': True},
              'native_application_php_changed': False, 'closed_mail_callback_changed': False,
              'test_auth_bypass': False, 'secrets_or_otp_digests_emitted': False,
              'cleanup': {'completed': False}, 'media': []}
    runtime = sink = work = artifacts = fixture = native = None
    current_phase = 'GUARDS'
    try:
        need(args.isolation_mode == 'DISPOSABLE_VM_LOOPBACK' and os.name == 'posix' and os.getuid() == 0
             and 'microsoft' in os.uname().release.lower(), 'DISPOSABLE_WSL1_REQUIRED')
        need(args.package_root == PACKAGE and PACKAGE.resolve(strict=True) == PACKAGE and not PACKAGE.is_symlink()
             and args.artifact_dir == ARTIFACTS and not ARTIFACTS.is_symlink(), 'RUNTIME_ROOT_SCOPE')
        os_release = Path('/etc/os-release').read_text()
        need(re.search(r'^ID=ubuntu$', os_release, re.M) and re.search(r'^VERSION_ID="24\.04"$', os_release, re.M),
             'UBUNTU_2404_REQUIRED')
        ARTIFACTS.mkdir(mode=0o700, exist_ok=True)
        need(ARTIFACTS.resolve(strict=True) == ARTIFACTS and not any(ARTIFACTS.iterdir()), 'ARTIFACT_ROOT_NOT_FRESH')
        artifacts = ARTIFACTS
        current_phase = 'INPUT_PINS'
        own_manifest = json.loads(read_file(PACKAGE, 'INPUT-MANIFEST.json'))
        own_count = verify_entries(PACKAGE, own_manifest['files'])
        need(own_count <= 40, 'INPUT_MANIFEST_SCOPE')
        report['input_manifest_sha256'] = digest(read_file(PACKAGE, 'INPUT-MANIFEST.json'))
        report['new_input_file_pins_verified'] = own_count
        work = Path(tempfile.mkdtemp(prefix='qa743-board-inputs-', dir='/tmp')).resolve()
        work.chmod(0o700)
        roots, receipts = {}, []
        for role in ARCHIVES:
            roots[role], receipt = extract(PACKAGE, work, role)
            receipts.append(receipt)
        board, proof = manifests(roots)
        report['archive_inputs'] = receipts
        report['source_pin_closure'] = proof
        report['outcome']['steps'].append({'name': 'EXACT_INPUT_AND_GATEWAY_CLOSURE', 'status': 'PASS'})
        native = load_runtime(roots['board'])
        runtime = runtime_type(native)(roots['board'] / 'inputs/app', board)
        runtime.__enter__()
        report['runtime'] = versions(runtime)
        report['runtime']['python'] = sys.version.split()[0]
        sink = Sink(secrets.token_hex(32), RECIPIENTS)
        sink.start()
        fixture = prepare(runtime, roots['board'] / 'inputs', board, roots['mail'], PACKAGE, sink, report)
        report['outcome']['steps'].append({'name': 'FRESH_SCHEMA_PRINCIPALS_AND_PINNED_HTTP_MAIL_ATTACHMENT', 'status': 'PASS'})
        runtime.start_site()

        def emit_media(name, body):
            entry = emit(artifacts, 'MEDIA/' + name, body)
            entry['synthetic_only'] = True
            report['media'].append(entry)

        http_flow(runtime, fixture, sink, report, emit_media)
        runtime.phase = 'FINAL_SOURCE_PIN_READBACK'
        need(verify_entries(runtime.app_root, board['app']) == 382, 'NATIVE_APPLICATION_BYTES_CHANGED')
        need(digest(read_file(runtime.app_root, 'private/test-mail/ClosedTestLoginMail.php'))
             == '36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4', 'CALLBACK_BYTES_CHANGED')
        for entry in report['board_schema']['attachments']:
            need(digest(read_file(runtime.app_root, entry['runtime_relative_path'])) == entry['sha256'], 'ATTACHMENT_BYTES_CHANGED')
        report['post_http_source_pins_unchanged'] = True
        report['outcome']['steps'].append({'name': 'UNCHANGED_NATIVE_AND_CALLBACK_BYTES_AFTER_HTTP', 'status': 'PASS'})
        report['status'] = 'PASS'
        report['phase'] = 'FINISHED'
    except Exception as error:
        report['phase'] = runtime.phase if runtime is not None else current_phase
        known = isinstance(error, (Blocked, Failed)) or (native is not None and isinstance(error, native.RuntimeFailure))
        label = str(error) if known else ''
        report['reason'] = label if re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}', label or '') else 'HARNESS_INTERNAL_ERROR'
        report['status'] = 'FAIL' if isinstance(error, Failed) else 'BLOCKED'
        if runtime is not None and runtime.last_child_failure:
            report['child_failure'] = runtime.last_child_failure
        report['outcome']['steps'].append({'name': report['phase'], 'status': report['status'], 'reason': report['reason']})
    finally:
        if fixture is not None:
            fixture['staff_password'] = ''
        inner = {'attempted': False, 'processes_stopped': True, 'private_tree_removed': True, 'otp_ram_cleared': True}
        if runtime is not None:
            if not (runtime.cleanup_ok and runtime.cleanup_report.get('attempted')):
                try:
                    runtime.close()
                except Exception:
                    runtime.cleanup_ok = False
            inner = dict(runtime.cleanup_report)
        sink_stopped = True
        if sink is not None:
            report['closed_mail'] = sink.snapshot()
            try:
                sink_stopped = sink.stop()
            except Exception:
                sink_stopped = False
                sink.clear()
        input_tree_removed = True
        if work is not None:
            try:
                shutil.rmtree(work)
            except Exception:
                input_tree_removed = False
        complete = (runtime is None or runtime.cleanup_ok) and sink_stopped and input_tree_removed
        report['cleanup'] = {'completed': complete, 'private_runtime': inner,
                              'closed_smtp_listener_and_workers_stopped': sink_stopped,
                              'sink_private_otp_and_token_ram_cleared': sink is None or sink.cleared,
                              'materialized_input_tree_removed': input_tree_removed,
                              'windows_wsl_removal_requires_separate_executor_receipt': True}
        if not complete:
            report['status'] = 'FAIL'
            report['cleanup']['reason'] = 'PRIVATE_CLEANUP_INCOMPLETE'
        report['finished_at_utc'] = utc()
        if artifacts is not None:
            emit(artifacts, RESULT, json_bytes(report))
        summary = {'status': report['status'], 'artifact': RESULT if artifacts is not None else None,
                   'steps': len(report['outcome']['steps']), 'cleanup': complete}
        print(json.dumps(summary, separators=(',', ':')))
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
