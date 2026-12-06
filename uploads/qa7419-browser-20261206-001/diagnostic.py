"""One isolated QA7419 ChromeDriver diagnostic. Standard library only.

No product source, database, authentication, fixtures or application endpoint
is loaded. Enter coordinator only inside a fresh network namespace, as root,
with a credential-free environment. Worker uses the QA7419 short owned browser path shape.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone, timedelta
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
BASELINE_SHA256 = '4e1ee4a812f4341ff1e5ffc2fdc5c39e55efdac37233ddf34b508d59a73ba99d'
CANDIDATE = '869d56919c50f5c4c6a6ab443ed977cff8d6d767'
UPSTREAM = '00d76fdd0c078e675ad673cdfffe02339e819c48'
REFERENCE_EXECUTION = '6e2dc311522e8305cd711ef172ac9b3177df3975'
REFERENCE_RESULT = 'c53c182875c8bd8c999e2400a143ebfd22b81919'
REFERENCE_SUMMARY = 'bd6051c75488d3ebeac6e4f2aa791387661ce0ba'
HOST = 'qa746-shop.example.test'
PAGE_PATH = '/__qa7418_blank.html'
BLANK = b'<!doctype html><html><head><meta charset="utf-8"><title>QA7418_EMPTY</title></head><body></body></html>'
ENV = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
       'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}
CURRENT = None


class Stop(RuntimeError):
    pass


def need(condition, reason):
    if not condition:
        raise Stop(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def msk(utc):
    return datetime.fromisoformat(utc).astimezone(timezone(timedelta(hours=3))).isoformat()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_error(error):
    value = str(error)
    return value if re.fullmatch(r'[A-Z0-9_]{1,100}', value) else 'BOUNDED_DIAGNOSTIC_FAILURE'


def signal_stop(*_):
    raise Stop('OWNED_DIAGNOSTIC_TERMINATED')


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + '\n')
    path.chmod(0o600)


def run(argv, timeout=10, *, data=None, env=None):
    result = subprocess.run(argv, input=data, stdin=None if data is not None else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=timeout, env=env or ENV)
    need(result.returncode == 0 and len(result.stdout) < 100000, 'LOCAL_COMMAND_FAILED')
    return result.stdout


def namespace_members(ns):
    members = []
    for path in Path('/proc').iterdir():
        if not path.name.isdigit() or int(path.name) == os.getpid():
            continue
        try:
            if os.readlink(path / 'ns/net') == ns and (path / 'stat').read_text().split(') ', 1)[1].split()[0] != 'Z':
                members.append(int(path.name))
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
    return members


def drain_namespace(ns):
    before = namespace_members(ns)
    for pid in before:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 6
    while namespace_members(ns) and time.monotonic() < deadline:
        time.sleep(.05)
    forced = namespace_members(ns)
    for pid in forced:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 3
    while namespace_members(ns) and time.monotonic() < deadline:
        time.sleep(.05)
    return {'residual_processes_before_cleanup': len(before),
            'forced_kill_count': len(forced), 'remaining_processes': len(namespace_members(ns))}


def owned_directory_receipt(path, scope):
    """Check only this run's canonical directory chain; do not follow symlinks."""
    need(path.is_absolute() and scope.is_absolute()
         and re.fullmatch(r'/tmp/q19-[A-Za-z0-9_-]{8}', str(scope)) is not None
         and scope.parent == Path('/tmp') and scope.parent.resolve() == scope.parent
         and not scope.parent.is_symlink() and path.is_relative_to(scope), 'OWNED_PATH_SCOPE')
    chain = [scope]
    current = scope
    for part in path.relative_to(scope).parts:
        current = current / part
        chain.append(current)
    for component in chain:
        value = component.lstat()
        need(stat.S_ISDIR(value.st_mode) and not stat.S_ISLNK(value.st_mode)
             and value.st_uid == os.geteuid() and value.st_mode & 0o777 == 0o700,
             'OWNED_DIRECTORY_TYPE_OWNER_MODE')
    need(path.resolve(strict=True) == path, 'OWNED_DIRECTORY_CANONICAL')
    value = path.lstat()
    return {'uid': value.st_uid, 'gid': value.st_gid, 'mode': '0700',
            'no_symlink_in_owned_chain': True, 'canonical': True,
            'checked_owned_components': len(chain), 'path_bytes': len(os.fsencode(path))}


def driver_log_projection(path):
    """Never export raw driver text, command payloads, sessions, args or paths."""
    if not path.is_file() or path.is_symlink():
        return {'present': False, 'events': [], 'raw_log_exported': False}
    size = path.stat().st_size
    with path.open('rb') as stream:
        raw = stream.read(2 * 1024 * 1024)
    text = raw.decode('utf-8', 'replace')
    patterns = [
        ('DRIVER_STARTED', r'ChromeDriver was started successfully'),
        ('INIT_SESSION_COMMAND', r'COMMAND InitSession'),
        ('INIT_SESSION_RESPONSE', r'RESPONSE InitSession'),
        ('CHROME_LAUNCH_RECORDED', r'Launching chrome:'),
        ('DEVTOOLS_COMMAND', r'DevTools WebSocket Command:'),
        ('DEVTOOLS_RESPONSE', r'DevTools WebSocket Response:'),
        ('UNIX_DOMAIN_SOCKET_PATH_TOO_LONG', r'(?i)(?:socket(?:\s+path)?.{0,80}(?:too long|maximum length)|too long.{0,80}(?:unix|socket)|(?:unix|socket).{0,80}path.{0,80}length)'),
        ('USER_DATA_DIRECTORY_IN_USE', r'(?i)user data directory is already in use'),
        ('DEVTOOLS_ACTIVE_PORT_MISSING', r'DevToolsActivePort file doesn.t exist'),
        ('CHROME_FAILED_TO_START', r'(?i)(?:chrome failed to start|chrome not reachable|failed to start.*chrome)'),
        ('DEVTOOLS_DISCONNECTED', r'(?i)(?:not connected to DevTools|disconnected: unable to connect to renderer)'),
        ('DEVTOOLS_PIPE_ERROR', r'(?i)(?:remote-debugging-pipe.{0,80}(?:fail|error)|(?:fail|error).{0,80}remote-debugging-pipe)'),
        ('DISPLAY_ERROR', r'(?i)(?:missing X server|cannot open display|failed to open display)'),
        ('NO_SPACE', r'No space left on device'),
        ('PERMISSION_DENIED', r'Permission denied'),
        ('SESSION_NOT_CREATED', r'(?i)session not created'),
        ('RENDERER_TIMEOUT', r'(?i)timed out receiving message from renderer'),
    ]
    rows = []
    unclassified_errors = []
    for number, line in enumerate(text.splitlines(), 1):
        labels = [label for label, pattern in patterns if re.search(pattern, line)]
        if labels and len(rows) < 80:
            timestamp = re.match(r'^\[([0-9]+\.[0-9]+)\]', line)
            rows.append({'line': number, 'labels': labels,
                         'driver_epoch_seconds': float(timestamp[1]) if timestamp else None})
        elif not labels and ('[ERROR:' in line or '[SEVERE]' in line) and len(unclassified_errors) < 20:
            unclassified_errors.append(number)
    return {'present': True, 'bytes': size, 'scanned_bytes': len(raw),
            'scan_truncated': size > len(raw), 'scanned_sha256': sha(raw),
            'events': rows, 'event_bound': 80, 'raw_log_exported': False,
            'unclassified_error_line_numbers': unclassified_errors,
            'projection': 'ALLOWLISTED_EVENT_LABELS_ONLY_NO_MESSAGE_TEXT_OR_COMMAND_PAYLOADS'}


def worker(args):
    signal.signal(signal.SIGTERM, signal_stop)
    signal.signal(signal.SIGINT, signal_stop)
    start = time.monotonic()
    report = {'schema': 'viksale.qa7419.browser-diagnostic/v1', 'status': 'BLOCKED',
              'started_utc': now(), 'checkout_commit': args.commit, 'candidate_commit': CANDIDATE,
              'upstream_commit': UPSTREAM, 'reference_run_id': 47619294827,
              'reference_execution_commit': REFERENCE_EXECUTION, 'reference_result_commit': REFERENCE_RESULT,
              'environment': 'EXISTING_UBUNTU_NATIVE_HEADED_CHROME_XVFB_LOOPBACK_NAMESPACE',
              'baseline_webdriver_sha256': BASELINE_SHA256,
              'browser_session_attempts': 0, 'application_requests': 0, 'sql_statements': 0,
              'ACT_01_repeated': False, 'ADSRC_01_repeated': False, 'GROWTH_01_executed': False,
              'timeweb_admission': 'HOLD_UNCHANGED', 'installations': 0,
              'phases': [], 'active_phase': 'WORKER_PREFLIGHT',
              'intentional_diagnostic_changes': [
                  'Instrument raw WebDriver command boundaries; original implementation bytes unchanged',
                  'Exec adapter enables ALL ChromeDriver log only in owned temporary directory',
                  'Use own empty TLS loopback page instead of product CGI; no database or application is loaded'],
              'path_shape_preserved_from_qa7417': False,
              'only_functional_delta_from_qa7418': 'SHORT_OWNED_RUNTIME_TMPDIR_PROFILE_PATHS_WITH_MATCHING_GUARDS'}
    runtime = server = server_thread = browser = None
    baseline = None
    def checkpoint():
        save(args.out / 'QA7419-BROWSER-PHASES.json', {
            'schema': 'viksale.qa7419.browser-phase-checkpoint/v1',
            'checkout_commit': args.commit, 'candidate_commit': CANDIDATE,
            'observed_utc': now(), 'active_phase': report['active_phase'],
            'last_failed_phase': report.get('last_failed_phase'),
            'primary_failure_phase': report.get('primary_failure_phase'),
            'browser_session_attempts': report['browser_session_attempts'],
            'phases': report['phases'],
        })
    try:
        root = Path(os.environ.get('QA7419_OWNED_ROOT', '/nonexistent'))
        need(os.geteuid() == 0 and root.is_dir() and not root.is_symlink()
             and re.fullmatch(r'/tmp/q19-[A-Za-z0-9_-]{8}/r', str(root)) is not None,
             'OWNED_RUNTIME_ROOT_REQUIRED')
        report['owned_root'] = owned_directory_receipt(root, root.parent)
        display = os.environ.get('DISPLAY', '')
        authority = Path(os.environ.get('XAUTHORITY', '/nonexistent'))
        need(re.fullmatch(r':[0-9]+(?:\.0)?', display) is not None, 'HEADED_DISPLAY_REQUIRED')
        need(authority.is_file() and not authority.is_symlink() and authority.is_relative_to(root)
             and authority.resolve() == authority and authority.stat().st_uid == 0
             and authority.stat().st_mode & 0o777 == 0o600, 'OWNED_XAUTHORITY_REQUIRED')
        need(sha((HERE / 'webdriver.py').read_bytes()) == BASELINE_SHA256, 'BASELINE_WEBDRIVER_PIN')
        need(args.chromedriver == '/usr/bin/chromedriver', 'EXISTING_DRIVER_PATH_PIN')
        report['input_hashes'] = {name: sha((HERE / name).read_bytes())
                                  for name in ('diagnostic.py', 'driver_launch.py', 'webdriver.py')}
        authority_parent = owned_directory_receipt(authority.parent, root.parent)
        report['xauthority'] = {'owned': True, 'uid': authority.stat().st_uid, 'mode': '0600', 'under_runtime_root': True,
                                'parent_chain': authority_parent,
                                'display_number': int(display[1:].split('.')[0])}
        spec = importlib.util.spec_from_file_location('qa7417_webdriver_baseline', HERE / 'webdriver.py')
        baseline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(baseline)
        need(baseline.HOST == HOST, 'BASELINE_HOST_PIN')

        class InstrumentedBrowser(baseline.Browser):
            def raw(self, method, path, payload=None, timeout=50):
                if 'finished_utc' not in spawn:
                    spawn.update(status='PASS' if self.process is not None else 'BLOCKED',
                                 process_created=self.process is not None, finished_utc=now())
                if path == '/status':
                    phase = 'CHROMEDRIVER_READINESS'
                elif path == '/session':
                    report['active_phase'] = 'WEBDRIVER_SESSION_PATH_PREFLIGHT'
                    checkpoint()
                    report['path_observations']['browser_ownership_before_session'] = owned_directory_receipt(self.private, root.parent)
                    need(not (self.private / 'profile').exists() and not (self.private / 'profile').is_symlink(),
                         'FRESH_BROWSER_PROFILE_REQUIRED')
                    phase = 'WEBDRIVER_NEW_SESSION'
                elif path.endswith('/goog/cdp/execute'):
                    phase = 'CDP_' + payload['cmd'].replace('.', '_')
                elif method == 'DELETE':
                    phase = 'WEBDRIVER_DELETE_SESSION'
                elif path.endswith('/url'):
                    phase = 'OWN_EMPTY_PAGE_NAVIGATION'
                elif path.endswith('/execute/sync'):
                    phase = 'OWN_EMPTY_PAGE_DOM'
                else:
                    phase = 'UNEXPECTED_WEBDRIVER_COMMAND'
                    raise Stop(phase)
                report['active_phase'] = phase
                row = {'phase': phase, 'started_utc': now(), 'method': method,
                       'transport_timeout_seconds': timeout, 'status': 'STARTED'}
                report['phases'].append(row)
                checkpoint()
                tick = time.monotonic()
                try:
                    if phase == 'WEBDRIVER_NEW_SESSION':
                        report['browser_session_attempts'] += 1
                        checkpoint()
                    value = super().raw(method, path, payload, timeout)
                    row['status'] = 'PASS'
                    if phase != 'WEBDRIVER_DELETE_SESSION':
                        report.pop('last_failed_phase', None)
                    if phase == 'CHROMEDRIVER_READINESS':
                        row['ready'] = bool(isinstance(value, dict) and value.get('ready'))
                    return value
                except Exception as error:
                    row.update(status='BLOCKED', error_type=type(error).__name__, reason=safe_error(error))
                    report['last_failed_phase'] = phase
                    if phase != 'CHROMEDRIVER_READINESS':
                        report.setdefault('primary_failure_phase', phase)
                    raise
                finally:
                    row['finished_utc'] = now()
                    row['duration_ms'] = round((time.monotonic() - tick) * 1000, 3)
                    need(len(report['phases']) <= 600, 'COMMAND_OBSERVATION_BOUND')
                    checkpoint()

            def close(self):
                private = getattr(self, 'private', None)
                if private is not None:
                    report['safe_driver_log'] = driver_log_projection(private / 'chromedriver-diagnostic.log')
                result = super().close()
                if private is not None:
                    report['safe_driver_log'] = driver_log_projection(private / 'chromedriver-diagnostic.log')
                return result

        runtime = Path(tempfile.mkdtemp(prefix='w-', dir=root))
        runtime.chmod(0o700)
        (runtime / 'tmp').mkdir(mode=0o700)
        browser_path = runtime / 'b'
        runtime_ownership = owned_directory_receipt(runtime, root.parent)
        need(not browser_path.exists() and not browser_path.is_symlink(), 'FRESH_BROWSER_DIRECTORY_REQUIRED')
        need(len(os.fsencode(browser_path)) <= 32 and len(os.fsencode(browser_path / 'profile')) <= 40,
             'SHORT_BROWSER_PATH_BOUND')
        report['path_observations'] = {
            'owned_root_shape': '/tmp/q19-<8>/r',
            'runtime_shape': '<owned-root>/w-<8>',
            'browser_shape': '<runtime>/b',
            'browser_tmpdir_equals_private': True,
            'runtime_bytes': len(os.fsencode(runtime)),
            'browser_tmpdir_bytes': len(os.fsencode(browser_path)),
            'profile_bytes': len(os.fsencode(browser_path / 'profile')),
            'path_length_failure_claimed_without_log': False,
            'runtime_ownership': runtime_ownership,
            'fresh_browser_directory_before_constructor': True,
            'maximum_browser_tmpdir_bytes': 32, 'maximum_profile_bytes': 40,
        }
        report['active_phase'] = 'OWN_LOOPBACK_TLS_SETUP'
        cert = runtime / 'tls.crt'
        key = runtime / 'tls.key'
        run(['/usr/bin/openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-sha256', '-nodes',
             '-days', '1', '-subj', '/CN=' + HOST, '-addext', 'subjectAltName=DNS:' + HOST,
             '-out', str(cert), '-keyout', str(key)], timeout=20)
        key.chmod(0o600)
        public = run(['/usr/bin/openssl', 'x509', '-in', str(cert), '-pubkey', '-noout'])
        der = run(['/usr/bin/openssl', 'pkey', '-pubin', '-outform', 'DER'], data=public)
        spki = base64.b64encode(hashlib.sha256(der).digest()).decode('ascii')
        http_counts = {'empty_page': 0, 'favicon_empty': 0, 'rejected': 0}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.path == PAGE_PATH and self.headers.get('Host') == HOST:
                    http_counts['empty_page'] += 1
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.send_header('Content-Length', str(len(BLANK)))
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
                    self.end_headers()
                    self.wfile.write(BLANK)
                elif self.path == '/favicon.ico' and self.headers.get('Host') == HOST:
                    http_counts['favicon_empty'] += 1
                    self.send_response(204)
                    self.end_headers()
                else:
                    http_counts['rejected'] += 1
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.daemon_threads = True
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        report['own_page'] = {'bytes': len(BLANK), 'sha256': sha(BLANK),
                              'body_empty': True, 'external_resources': 0,
                              'network_listener': 'IPV4_LOOPBACK_ONLY',
                              'tls_exception': 'ONLY_OWN_CERTIFICATE_SPKI'}
        report['active_phase'] = 'CHROMEDRIVER_SPAWN'
        spawn = {'phase': 'CHROMEDRIVER_SPAWN', 'started_utc': now(), 'status': 'STARTED',
                 'observation': 'Constructor entered; PID/readiness independently confirmed below'}
        report['phases'].append(spawn)
        checkpoint()
        browser = InstrumentedBrowser.__new__(InstrumentedBrowser)
        try:
            browser.__init__(browser_path, server.server_port, spki, args.chrome,
                             str(HERE / 'driver_launch.py'), 'customer', display, str(authority))
        finally:
            process = getattr(browser, 'process', None)
            if 'finished_utc' not in spawn:
                spawn.update(status='PASS' if process is not None else 'BLOCKED',
                             process_created=process is not None, finished_utc=now())
            spawn['duration_ms'] = round((datetime.fromisoformat(spawn['finished_utc']) -
                                         datetime.fromisoformat(spawn['started_utc'])).total_seconds() * 1000, 3)
            checkpoint()
        report['active_phase'] = 'BROWSER_PROFILE_OWNERSHIP_CHECK'
        checkpoint()
        report['path_observations']['profile_ownership_after_session'] = owned_directory_receipt(browser.private / 'profile', root.parent)
        report['negotiated_versions'] = browser.versions
        report['initialization_command_errors'] = browser.command_errors
        browser.goto(PAGE_PATH)
        dom = browser.js('return {title:document.title,bodyChildren:document.body.children.length,bodyTextLength:document.body.textContent.length,host:location.hostname,path:location.pathname,webdriver:navigator.webdriver,chromeUA:navigator.userAgent.includes("Chrome/"),headlessUA:navigator.userAgent.includes("HeadlessChrome")};')
        expected = {'title': 'QA7418_EMPTY', 'bodyChildren': 0, 'bodyTextLength': 0,
                    'host': HOST, 'path': PAGE_PATH, 'webdriver': True, 'chromeUA': True,
                    'headlessUA': False}
        report['own_page_dom'] = {'status': 'PASS' if dom == expected else 'FAIL',
                                  'expected': expected, 'observed': dom}
        report['own_page_http_counts'] = dict(http_counts)
        need(dom == expected and http_counts['empty_page'] == 1 and http_counts['rejected'] == 0,
             'OWN_EMPTY_PAGE_MISMATCH')
        need(report['browser_session_attempts'] == 1, 'ONE_BROWSER_SESSION_REQUIRED')
        report['status'] = 'PASS'
        report['last_completed_functional_phase'] = 'OWN_EMPTY_PAGE_DOM'
    except Exception as error:
        report['status'] = 'FAIL' if str(error) == 'OWN_EMPTY_PAGE_MISMATCH' else 'BLOCKED'
        report['reason'] = safe_error(error)
        report['error_type'] = type(error).__name__
        report['failure_phase'] = report.get('primary_failure_phase', report['active_phase'])
        report['constructor_cleanup_confirmed'] = bool(getattr(error, 'browser_cleanup_confirmed', False))
    finally:
        cleanup = {'browser_close_completed': browser is None, 'tls_server_stopped': server is None,
                   'owned_runtime_removed': runtime is None}
        if browser is not None:
            try:
                already_closed = bool(getattr(browser, 'cleanup_ok', False))
                cleanup['browser_close_completed'] = already_closed or bool(browser.close())
                cleanup['browser_details'] = getattr(browser, 'cleanup_details', {})
                process = getattr(browser, 'process', None)
                report['chromedriver_exit_code'] = process.poll() if process is not None else None
                tunnel = getattr(browser, 'tunnel', None)
                if tunnel is not None:
                    report['proxy'] = {'allowed_target': HOST + ':443', 'accepted': tunnel.accepted,
                                       'denied_other_connections': tunnel.denied,
                                       'forwarded_nonloopback': tunnel.forwarded_nonloopback}
                report['webdriver_command_errors'] = getattr(browser, 'command_errors', [])
            except Exception as error:
                cleanup['browser_close_error_type'] = type(error).__name__
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
                server_thread.join(2)
                cleanup['tls_server_stopped'] = not server_thread.is_alive()
            except Exception as error:
                cleanup['tls_server_error_type'] = type(error).__name__
        if runtime is not None:
            report['safe_driver_log'] = driver_log_projection(runtime / 'b' / 'chromedriver-diagnostic.log')
            try:
                cleanup['runtime_scope_rechecked_before_removal'] = owned_directory_receipt(runtime, root.parent)
                need(shutil.rmtree.avoids_symlink_attacks, 'FD_SAFE_RMTREE_REQUIRED')
                cleanup['fd_safe_rmtree'] = True
                cleanup['owned_descendants_before_removal'] = sum(1 for _ in runtime.rglob('*'))
                shutil.rmtree(runtime)
                cleanup['owned_runtime_removed'] = not runtime.exists()
                cleanup['owned_descendants_after_removal'] = 0 if not runtime.exists() else None
                cleanup['raw_log_tls_key_browser_profile_removed'] = not runtime.exists()
            except Exception as error:
                cleanup['runtime_cleanup_error_type'] = type(error).__name__
        cleanup['status'] = 'PASS' if all(cleanup.get(key, False) for key in (
            'browser_close_completed', 'tls_server_stopped', 'owned_runtime_removed')) else 'BLOCKED'
        report['cleanup'] = cleanup
        if cleanup['status'] != 'PASS':
            report['diagnostic_outcome_before_cleanup_gate'] = report['status']
            report['status'] = 'BLOCKED'
            report['cleanup_reason'] = 'OWNED_CLEANUP_NOT_CONFIRMED'
            report.setdefault('failure_phase', report.get('primary_failure_phase', report['active_phase']))
        report['finished_utc'] = now()
        report['started_msk'] = msk(report['started_utc'])
        report['finished_msk'] = msk(report['finished_utc'])
        report['duration_ms'] = round((time.monotonic() - start) * 1000, 3)
        checkpoint()
        save(args.out / 'QA7419-BROWSER.json', report)
    return {'PASS': 0, 'FAIL': 1, 'BLOCKED': 2}[report['status']]


def coordinator(args):
    global CURRENT
    signal.signal(signal.SIGTERM, signal_stop)
    signal.signal(signal.SIGINT, signal_stop)
    started = time.monotonic()
    report = {'schema': 'viksale.qa7419.browser-execution/v1', 'status': 'BLOCKED',
              'started_utc': now(), 'checkout_commit': args.commit, 'candidate_commit': CANDIDATE,
              'upstream_commit': UPSTREAM, 'reference_run_id': 47619294827,
              'reference_summary_commit': REFERENCE_SUMMARY, 'timeweb_admission': 'HOLD_UNCHANGED',
              'installations': 0, 'product_code_loaded': False, 'sql_statements': 0,
              'selected_diagnostics': ['BROWSER-EMPTY-PAGE-01'], 'browser_worker_launches': 0}
    owned = None
    ns = None
    output_owner = None
    try:
        need(args.out.is_absolute() and not args.out.is_symlink(), 'OUTPUT_SCOPE')
        args.out.mkdir(parents=True, exist_ok=True)
        need(args.out.resolve() == args.out, 'OUTPUT_CANONICAL_PATH')
        output_owner = (args.out.stat().st_uid, args.out.stat().st_gid)
        need(not any(args.out.iterdir()), 'DEDICATED_EMPTY_OUTPUT_DIRECTORY_REQUIRED')
        args.out.chmod(0o700)
        need(os.geteuid() == 0, 'OWNED_ROOT_CONTEXT')
        need(re.fullmatch(r'[a-f0-9]{40}', args.commit) is not None, 'EXECUTION_COMMIT_PIN')
        ns = os.readlink('/proc/self/ns/net')
        need(ns != args.outer_netns, 'FRESH_NETWORK_NAMESPACE_REQUIRED')
        need(not any(key.startswith(('GITHUB_', 'ACTIONS_')) or 'TOKEN' in key or 'SECRET' in key
                     for key in os.environ), 'CREDENTIAL_FREE_ENVIRONMENT_REQUIRED')
        run([args.ip, 'link', 'set', 'lo', 'up'])
        links = json.loads(run([args.ip, '-j', 'link', 'show']))
        routes = json.loads(run([args.ip, '-j', 'route', 'show', 'table', 'all']))
        routes += json.loads(run([args.ip, '-j', '-6', 'route', 'show', 'table', 'all']))
        need(len(links) == 1 and links[0].get('ifname') == 'lo' and 'UP' in links[0].get('flags', []),
             'ONLY_LOOPBACK_INTERFACE_REQUIRED')
        need(all(route.get('dev') == 'lo' and route.get('dst') != 'default' for route in routes),
             'NO_EXTERNAL_ROUTE_REQUIRED')
        report['namespace'] = {'status': 'PASS', 'different_from_dispatcher': True, 'interfaces': ['lo'],
                               'external_routes': 0, 'inherited_environment_keys': sorted(os.environ)}
        versions = {}
        for key, command in [('chrome', [args.chrome, '--version']),
                             ('chromedriver', [args.chromedriver, '--version']),
                             ('openssl', ['/usr/bin/openssl', 'version']),
                             ('python', ['/usr/bin/python3', '--version'])]:
            versions[key] = run(command).decode('utf-8', 'replace').strip()[:300]
        report['versions'] = versions
        need(args.chrome == '/usr/bin/google-chrome' and args.chromedriver == '/usr/bin/chromedriver',
             'SAME_INSTALLED_BROWSER_PATHS_REQUIRED')
        need(sha((HERE / 'webdriver.py').read_bytes()) == BASELINE_SHA256, 'BASELINE_WEBDRIVER_PIN')
        owned = Path(tempfile.mkdtemp(prefix='q19-', dir='/tmp'))
        owned.chmod(0o700)
        package = owned / 'package'
        package.mkdir(mode=0o700)
        root = owned / 'r'
        root.mkdir(mode=0o700)
        report['owned_root'] = owned_directory_receipt(owned, owned)
        report['runtime_root'] = owned_directory_receipt(root, owned)
        report['package_root'] = owned_directory_receipt(package, owned)
        need(shutil.rmtree.avoids_symlink_attacks, 'FD_SAFE_RMTREE_REQUIRED')
        hashes = {}
        for name in ('diagnostic.py', 'driver_launch.py', 'webdriver.py'):
            raw = (HERE / name).read_bytes()
            hashes[name] = sha(raw)
            (package / name).write_bytes(raw)
            (package / name).chmod(0o500 if name == 'driver_launch.py' else 0o400)
        report['input_hashes'] = hashes
        report['worker_environment'] = 'ENV_I_PLUS_OWNED_TMPDIR_XVFB_DISPLAY_XAUTHORITY'
        child_env = {**ENV, 'TMPDIR': str(root), 'QA7419_OWNED_ROOT': str(root)}
        argv = [args.xvfb_run, '-a', '-s', '-screen 0 1280x900x24 -nolisten tcp',
                '/usr/bin/python3', '-I', '-B', str(package / 'diagnostic.py'), '--worker',
                '--out', str(args.out), '--commit', args.commit, '--chrome', args.chrome,
                '--chromedriver', args.chromedriver]
        report['browser_worker_launches'] = 1
        CURRENT = subprocess.Popen(argv, env=child_env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
        try:
            report['worker_exit_code'] = CURRENT.wait(timeout=180)
            report['worker_timed_out'] = False
        except subprocess.TimeoutExpired:
            report['worker_timed_out'] = True
            os.killpg(CURRENT.pid, signal.SIGTERM)
            try:
                report['worker_exit_code'] = CURRENT.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(CURRENT.pid, signal.SIGKILL)
                report['worker_exit_code'] = CURRENT.wait(timeout=5)
        primary = args.out / 'QA7419-BROWSER.json'
        need(primary.is_file() and not primary.is_symlink() and primary.stat().st_size < 200000,
             'BROWSER_PRIMARY_REQUIRED')
        value = json.loads(primary.read_bytes())
        report['primary'] = {'path': primary.name, 'bytes': primary.stat().st_size,
                             'sha256': sha(primary.read_bytes())}
        need(value['checkout_commit'] == args.commit and value['candidate_commit'] == CANDIDATE
             and value['input_hashes'] == hashes, 'PRIMARY_REVISION_PIN')
        report['diagnostic_outcome'] = value['status']
        display_number = value.get('xauthority', {}).get('display_number')
        if isinstance(display_number, int) and 0 <= display_number < 65536:
            report['xvfb_endpoints_after_exit'] = {
                'lock_absent': not Path('/tmp/.X' + str(display_number) + '-lock').exists(),
                'socket_absent': not Path('/tmp/.X11-unix/X' + str(display_number)).exists(),
                'only_owned_display_checked': True,
            }
            need(report['xvfb_endpoints_after_exit']['lock_absent']
                 and report['xvfb_endpoints_after_exit']['socket_absent'], 'OWNED_XVFB_ENDPOINT_REMAINS')
        report['failure_phase'] = value.get('failure_phase')
        report['reason'] = value.get('reason')
        report['status_exit_consistent'] = report['worker_exit_code'] == {'PASS': 0, 'FAIL': 1, 'BLOCKED': 2}.get(value['status'])
        report['status'] = value['status']
        need(not report['worker_timed_out'] and report['status_exit_consistent'], 'WORKER_TIMEOUT_OR_STATUS_MISMATCH')
        report['inputs_after_run_exact'] = all(sha((package / name).read_bytes()) == value for name, value in hashes.items())
        need(report['inputs_after_run_exact'], 'INPUTS_CHANGED_DURING_RUN')
    except Exception as error:
        report['status'] = 'BLOCKED'
        report['reason'] = safe_error(error)
        report['error_type'] = type(error).__name__
    finally:
        if CURRENT is not None and CURRENT.poll() is None:
            try:
                os.killpg(CURRENT.pid, signal.SIGTERM)
                CURRENT.wait(timeout=8)
            except Exception:
                try:
                    os.killpg(CURRENT.pid, signal.SIGKILL)
                    CURRENT.wait(timeout=5)
                except Exception:
                    pass
        if ns and ns != args.outer_netns:
            report['namespace_cleanup'] = drain_namespace(ns)
        if owned is not None:
            try:
                report['owned_scope_rechecked_before_removal'] = owned_directory_receipt(owned, owned)
                if (owned / 'r').exists():
                    report['runtime_scope_rechecked_before_outer_removal'] = owned_directory_receipt(owned / 'r', owned)
                    report['runtime_paths_before_outer_cleanup'] = len(list((owned / 'r').iterdir()))
                else:
                    report['runtime_paths_before_outer_cleanup'] = 0
                need(shutil.rmtree.avoids_symlink_attacks, 'FD_SAFE_RMTREE_REQUIRED')
                shutil.rmtree(owned)
            except Exception as error:
                report['owned_cleanup_error_type'] = type(error).__name__
        report['owned_package_and_runtime_removed'] = owned is None or not owned.exists()
        report['raw_logs_private_keys_profiles_exported'] = False
        clean = report.get('namespace_cleanup', {})
        report['cleanup_status'] = 'PASS' if report['owned_package_and_runtime_removed'] and report.get('runtime_paths_before_outer_cleanup', 0) == 0 and not any(clean.get(key, 0) for key in (
            'residual_processes_before_cleanup', 'forced_kill_count', 'remaining_processes')) else 'BLOCKED'
        if report['cleanup_status'] != 'PASS':
            report['status'] = 'BLOCKED'
            report['cleanup_reason'] = 'OWNED_CLEANUP_NOT_CLEAN'
        report['finished_utc'] = now()
        report['started_msk'] = msk(report['started_utc'])
        report['finished_msk'] = msk(report['finished_utc'])
        report['duration_ms'] = round((time.monotonic() - started) * 1000, 3)
        if args.out.is_dir():
            save(args.out / 'QA7419-BROWSER-EXECUTION.json', report)
            allowed = {'QA7419-BROWSER.json', 'QA7419-BROWSER-EXECUTION.json', 'QA7419-BROWSER-PHASES.json'}
            exported = []
            try:
                for path in args.out.iterdir():
                    need(path.name in allowed and path.parent == args.out and path.is_file()
                         and not path.is_symlink() and path.resolve() == path
                         and path.stat().st_size <= 200000, 'OUTPUT_FILE_ALLOWLIST')
                    value = json.loads(path.read_bytes())
                    need(isinstance(value, dict) and value.get('checkout_commit') == args.commit
                         and value.get('candidate_commit') == CANDIDATE, 'OUTPUT_JSON_PIN')
                    exported.append(path)
                need(output_owner is not None, 'OUTPUT_OWNER_REQUIRED')
                for path in exported:
                    os.chown(path, *output_owner)
                report['output_audit'] = {'status': 'PASS', 'files': sorted(path.name for path in exported),
                                          'file_owner_returned_to_output_directory_owner': True,
                                          'output_directory_owner_changed': False}
                save(args.out / 'QA7419-BROWSER-EXECUTION.json', report)
                os.chown(args.out / 'QA7419-BROWSER-EXECUTION.json', *output_owner)
            except Exception as error:
                report['status'] = 'BLOCKED'
                report['reason'] = 'OUTPUT_AUDIT_FAILED'
                report['output_audit'] = {'status': 'BLOCKED', 'error_type': type(error).__name__}
                save(args.out / 'QA7419-BROWSER-EXECUTION.json', report)
                if output_owner is not None:
                    os.chown(args.out / 'QA7419-BROWSER-EXECUTION.json', *output_owner)
    print(json.dumps({'status': report['status'], 'diagnostics': report['browser_worker_launches'], 'installations': 0}))
    return {'PASS': 0, 'FAIL': 1, 'BLOCKED': 2}[report['status']]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    for key in ('commit', 'chrome', 'chromedriver'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--outer-netns')
    parser.add_argument('--ip', default='/usr/sbin/ip')
    parser.add_argument('--xvfb-run', default='/usr/bin/xvfb-run')
    args = parser.parse_args()
    if not args.worker:
        need(args.outer_netns is not None, 'OUTER_NAMESPACE_REQUIRED')
    return worker(args) if args.worker else coordinator(args)


if __name__ == '__main__':
    raise SystemExit(main())
