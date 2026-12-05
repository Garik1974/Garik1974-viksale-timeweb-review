"""QA743: native external P55/P59 routes and one overlapping synthetic checkout.

Run only in the separately owned disposable WSL instance. This file prepares no
Timeweb connection. Source, DDL and runtime inputs are the exact QA73 archive.
Only the web-server attachment, observer and isolated test setup are new.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import stat
import sys
import tempfile
import time
import zipfile

ARCHIVE_SHA = '7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'
ARCHIVE_SIZE = 1362514
EXPECTED_ROOT = Path('/opt/viksale-qa743-shop')
EXPECTED_ARTIFACTS = Path('/opt/viksale-qa743-shop-results')
ARTIFACT = 'QA743-SHOP-RESULT.json'
UA = 'VikSale synthetic commerce acceptance'
BUYER_ID, STAFF_ID = 32002, 32003
RuntimeFailure = None


class Stop(Exception):
    pass


def need(condition, reason):
    if not condition:
        raise Stop(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def private_file(path, body):
    with path.open('xb') as f:
        f.write(body)
    path.chmod(0o600)


def safe_path(root, relative):
    need(isinstance(relative, str) and re.fullmatch(r'[A-Za-z0-9_./-]+', relative)
         and not relative.startswith('/') and all(p not in ('', '.', '..') for p in relative.split('/')), 'INPUT_PATH')
    path = root / relative
    need(not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(root), 'INPUT_NOT_REGULAR')
    return path


def verify_bundle(root):
    manifest = json.loads(safe_path(root, 'BUNDLE-MANIFEST.json').read_bytes())
    need(manifest.get('schema') == 'viksale.qa743.shop-bundle/v1', 'BUNDLE_SCHEMA')
    entries = manifest.get('files', [])
    need(5 <= len(entries) <= 16, 'BUNDLE_FILE_COUNT')
    names = set()
    for row in entries:
        name = row['path']; need(name not in names, 'BUNDLE_DUPLICATE'); names.add(name)
        body = safe_path(root, name).read_bytes()
        need(len(body) == row['bytes'] and sha(body) == row['sha256'], 'BUNDLE_PIN_MISMATCH')
    expected = names | {'BUNDLE-MANIFEST.json', 'archives/commerce.zip'}
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    need(actual == expected and not any(p.is_symlink() for p in root.rglob('*')), 'BUNDLE_CLOSURE')
    return manifest


def extract_archive(root, staging):
    raw = safe_path(root, 'archives/commerce.zip').read_bytes()
    need(len(raw) == ARCHIVE_SIZE and sha(raw) == ARCHIVE_SHA, 'COMMERCE_ARCHIVE_PIN')
    with zipfile.ZipFile(root / 'archives/commerce.zip') as archive:
        entries = archive.infolist()
        need(len(entries) == 83 and sum(x.file_size for x in entries) <= 16 * 1024 * 1024, 'ARCHIVE_BOUNDS')
        seen = set()
        for info in entries:
            name = info.filename
            path = PurePosixPath(name)
            need(not info.is_dir() and len(path.parts) >= 2 and not path.is_absolute()
                 and all(p not in ('', '.', '..') for p in path.parts)
                 and re.fullmatch(r'[A-Za-z0-9_./-]+', name) and name not in seen,
                 'ARCHIVE_PATH')
            seen.add(name)
            kind = stat.S_IFMT(info.external_attr >> 16)
            need(kind in (0, stat.S_IFREG) and not info.flag_bits & 1 and info.file_size < 2 * 1024 * 1024,
                 'ARCHIVE_ENTRY_TYPE')
            target = staging / name
            target.parent.mkdir(parents=True, exist_ok=True)
            private_file(target, archive.read(info))
    return staging


def inputs_manifest(inputs):
    manifest = json.loads((inputs / 'manifest.json').read_bytes())
    need(len(manifest['files']) == 47 and len(manifest['other_files']) == 27
         and len(manifest['ddl_order']) == 27, 'SOURCE_MANIFEST_COUNT')
    for name, row in manifest['other_files'].items():
        data = safe_path(inputs, name).read_bytes()
        need(len(data) == row['bytes'] and sha(data) == row['sha256'], 'DDL_PIN_MISMATCH')
    return manifest


def bootstrap(runtime, inputs, manifest, root, report):
    ident = runtime.admin('SELECT @@datadir, @@port, VERSION(), @@event_scheduler, @@local_infile, @@secure_file_priv;').split('\t')
    need(len(ident) == 6 and Path(ident[0]).resolve(strict=True).is_relative_to(runtime.private_dir)
         and ident[1] == str(runtime.mysql_port) and ident[2].startswith('8.0.')
         and ident[3] in ('OFF', 'DISABLED') and ident[4] == '0' and ident[5] == 'NULL', 'NONPRIVATE_MYSQL')
    suffix = secrets.token_hex(7)
    database, user, password = 'qa743shop_' + suffix, 'qa743c_' + suffix, secrets.token_hex(24)
    runtime.admin(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
    for name in manifest['ddl_order']:
        ddl = (inputs / name).read_text(encoding='utf-8-sig')
        need(not re.search(r'(?im)^\s*(?:USE\b|SOURCE\b|\x5c[.!])', ddl), 'DDL_SCHEMA_ESCAPE')
        runtime.admin(ddl, database=database)
    runtime.admin((root / 'harness/payment-disabled.sql').read_text(), database=database)
    runtime.admin(f"CREATE USER '{user}'@'127.0.0.1' IDENTIFIED BY '{password}';")
    runtime.admin(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{database}`.* TO '{user}'@'127.0.0.1';")
    private = runtime.app_root / 'private'; private.mkdir(mode=0o700)
    sessions = private / 'sessions'; sessions.mkdir(mode=0o700)
    admin_sessions = private / 'admin-sessions'; admin_sessions.mkdir(mode=0o700)
    salt = secrets.token_hex(24)
    env = {'VS_PRIVATE_DIR': str(private), 'VS_DB_HOST': '127.0.0.1', 'VS_DB_PORT': str(runtime.mysql_port),
           'VS_DB_NAME': database, 'VS_DB_USER': user, 'VS_DB_PASS': password, 'VS_DASH_SALT': salt,
           'VS_ADMIN_SESS_DIR': str(admin_sessions), 'VS_RATE_SALT': secrets.token_hex(24),
           'VS_SHOP_PD_KEY': base64.b64encode(secrets.token_bytes(32)).decode('ascii')}
    private_file(private / 'vs.env', ''.join(f'{key}={value}\n' for key, value in env.items()).encode())
    # Do not replace runtime's full disabled-functions list here.
    runtime.php_flags += ['-d', 'session.save_path=' + str(sessions), '-d', 'session.use_strict_mode=1',
                          '-d', 'session.use_only_cookies=1']
    buyers = (secrets.token_hex(24), secrets.token_hex(24))
    staff, csrf = secrets.token_hex(24), secrets.token_hex(24)
    for cookie in buyers:
        private_file(sessions / ('sess_' + cookie), f'uid|i:{BUYER_ID};csrf|s:{len(csrf)}:"{csrf}";'.encode())
    ua_hash, now = sha((UA + '|' + salt).encode()), int(time.time())
    body = ('vsag|a:6:{s:2:"id";i:%d;s:3:"ver";i:1;s:2:"ua";s:64:"%s";s:5:"twofa";b:1;'
            's:2:"at";i:%d;s:3:"act";i:%d;}vsd_code|a:1:{s:5:"login";i:%d;}vsd_code_admin|i:%d;'
            % (STAFF_ID, ua_hash, now, now, now, STAFF_ID))
    private_file(admin_sessions / ('sess_' + staff), body.encode())
    # v is JSON, so compare against an explicit JSON boolean, never a SQL string.
    raw = runtime.admin("SELECT k, JSON_TYPE(v), IF(JSON_TYPE(v)='BOOLEAN' AND v=CAST('false' AS JSON),1,0), IF(v='false',1,0) FROM vs_settings WHERE k IN ('feature.shop.pay_online','feature.integrations_goods_allowed') ORDER BY k;", database=database)
    expected_flags = {'feature.shop.pay_online', 'feature.integrations_goods_allowed'}
    flag_rows = []
    for line in raw.splitlines():
        cells = line.split('\t')
        need(len(cells) == 4 and cells[0] in expected_flags
             and cells[1] in ('BOOLEAN','STRING','INTEGER','DOUBLE','DECIMAL','NULL','ARRAY','OBJECT')
             and cells[2] in ('0','1') and cells[3] in ('0','1'), 'PAYMENT_GATE_PROJECTION_SHAPE')
        flag_rows.append({'flag': cells[0], 'json_type': cells[1],
                          'strict_json_false': cells[2] == '1', 'legacy_sql_string_equality': cells[3] == '1'})
    report['payment']['gate_receipt'] = {'column_type': 'JSON', 'expected_rows': 2,
                                       'observed_rows': len(flag_rows), 'rows': flag_rows,
                                       'raw_values_exported': False}
    need(len(flag_rows) == 2 and {row['flag'] for row in flag_rows} == expected_flags
         and all(row['json_type'] == 'BOOLEAN' and row['strict_json_false'] is True for row in flag_rows),
         'ONLINE_PAYMENT_NOT_DISABLED')
    return database, buyers, staff, csrf


def request(runtime, method, path, *, probe, cookie=None, csrf=None, body=None, idem=None):
    headers = {'User-Agent': UA, 'Accept': 'application/json', 'X-QA743-Probe': probe}
    if cookie: headers['Cookie'] = cookie
    if csrf: headers['X-CSRF-Token'] = csrf
    if idem: headers['Idempotency-Key'] = idem
    if method == 'POST':
        headers.update({'Content-Type': 'application/json', 'Origin': runtime.origin, 'Sec-Fetch-Site': 'same-origin'})
    return runtime.exchange(method, path, headers=headers,
                            data=json.dumps(body, separators=(',', ':')).encode() if body is not None else None)


def json_body(body):
    try: value = json.loads(body)
    except (ValueError, UnicodeDecodeError): raise Stop('RESPONSE_JSON_INVALID') from None
    need(isinstance(value, dict), 'RESPONSE_JSON_SHAPE')
    return value


def failure_code(body):
    try: value = json_body(body).get('error')
    except Stop: return 'NON_JSON_ERROR'
    if value == 'API route not found': return 'INDEX_ROUTE_NOT_FOUND'
    if isinstance(value, dict) and isinstance(value.get('code'), str) and re.fullmatch(r'[A-Z_]{1,48}', value['code']):
        return value['code']
    return 'UNRECOGNIZED_ERROR'


def counts(runtime, database):
    raw = runtime.admin("SELECT (SELECT COUNT(*) FROM vs_shop_checkouts), (SELECT COUNT(*) FROM vs_biz_orders), (SELECT COUNT(*) FROM vs_biz_order_items), (SELECT COUNT(*) FROM vs_biz_audit WHERE action='shop_order_new'), (SELECT reserved FROM vs_biz_stock WHERE product_id=32055 AND wh_id=32100);", database=database)
    values = raw.split('\t'); need(len(values) == 5, 'COUNT_SHAPE')
    return dict(zip(('checkouts', 'orders', 'items', 'creation_events', 'reserved'), map(int, values), strict=True))


def begin(report, name):
    row = {'name': name, 'status': 'BLOCKED'}
    report['outcome']['steps'].append(row)
    report['phase'] = name
    return row


def guards(runtime, buyer, csrf, report):
    row = begin(report, 'NATIVE_AUTH_AND_CSRF_GATES')
    status, _, raw = request(runtime, 'POST', '/api/v7/shop/checkout', probe='guest-checkout', body={})
    report['guards'] = {'guest_checkout': {'http': status, 'code': failure_code(raw)}}
    need(status == 401 and failure_code(raw) == 'AUTH', 'GUEST_CHECKOUT_NOT_DENIED')
    status, _, raw = request(runtime, 'POST', '/api/v7/shop/checkout', probe='csrf-denial',
                             cookie='vssid=' + buyer, csrf=secrets.token_hex(24), body={})
    report['guards']['wrong_csrf'] = {'http': status, 'code': failure_code(raw)}
    need(status == 403 and failure_code(raw) == 'CSRF', 'BAD_CSRF_NOT_DENIED')
    status, _, _ = request(runtime, 'GET', '/api/v7/admin/dash-shop?action=order&id=VS-000000-00000', probe='guest-admin')
    report['guards']['guest_admin'] = {'http': status}
    need(status == 404, 'GUEST_ADMIN_NOT_DENIED')
    row['status'] = 'PASS'


def postconditions(runtime, database, buyers, staff, report):
    row = begin(report, 'ORDER_RESERVE_AND_P55_P59')
    report['after_counts'] = counts(runtime, database)
    raw = runtime.admin('SELECT id,number,status,pay,total_kop FROM vs_biz_orders ORDER BY id LIMIT 10;', database=database)
    orders = []
    for line in raw.splitlines():
        cols = line.split('\t')
        need(len(cols) == 5 and cols[0].isdigit() and re.fullmatch(r'VS-\d{6}-\d{5}', cols[1])
             and re.fullmatch(r'[a-z_]{1,32}', cols[2]) and re.fullmatch(r'[a-z_]{1,32}', cols[3])
             and cols[4].isdigit(), 'ORDER_DIAGNOSTIC_SHAPE')
        orders.append({'id': int(cols[0]), 'number': cols[1], 'status': cols[2], 'pay': cols[3], 'total_kop': int(cols[4])})
    report['sql_orders_observed'] = orders
    stock = runtime.admin('SELECT COUNT(*), COALESCE(SUM(reserved),0) FROM vs_biz_stock WHERE reserved>0;', database=database).split('\t')
    need(len(stock) == 2, 'RESERVATION_SHAPE')
    report['reservation'] = {'stock_rows_reserved': int(stock[0]), 'reserved_units': int(stock[1])}
    status, _, raw = request(runtime, 'GET', '/api/v7/shop/orders', probe='p55-orders', cookie='vssid=' + buyers[0])
    report['p55_read_http'] = status
    if status != 200: report['p55_failure_code'] = failure_code(raw)
    try: items = json_body(raw).get('items', [])
    except Stop: items = []
    report['p55_items_observed'] = len(items) if isinstance(items, list) else None
    p55 = {k: items[0].get(k) for k in ('id', 'number', 'status')} if isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict) else None
    if p55 is not None:
        need(isinstance(p55['id'], int) and isinstance(p55['number'], str) and re.fullmatch(r'VS-\d{6}-\d{5}', p55['number'])
             and isinstance(p55['status'], str) and re.fullmatch(r'[a-z_]{1,32}', p55['status']), 'P55_PROJECTION_SHAPE')
    report['p55_observed'] = p55
    order = orders[0] if len(orders) == 1 else None
    if order:
        path = '/api/v7/admin/dash-shop?action=order&id=' + order['number']
        status, _, raw = request(runtime, 'GET', path, probe='p59-order', cookie='vs_adm=' + staff)
        report['p59_read_http'] = status
        if status != 200: report['p59_failure_code'] = failure_code(raw)
        try: card = json_body(raw)
        except Stop: card = {}
        p59 = {k: card.get(k) for k in ('id', 'status', 'qty')}
        if status == 200:
            need(isinstance(p59['id'], str) and re.fullmatch(r'VS-\d{6}-\d{5}', p59['id'])
                 and isinstance(p59['status'], str) and re.fullmatch(r'[a-z_]{1,32}', p59['status'])
                 and isinstance(p59['qty'], int), 'P59_PROJECTION_SHAPE')
            report['p59_observed'] = p59
        else: report['p59_observed'] = None
        report['p59_id_semantics'] = 'ORDER_NUMBER_NOT_SQL_ID'
        report['p59_money_fields_absent'] = 'total' not in card and 'total_kop' not in card
    report['postconditions_collected_after_gate_release'] = True
    need(report['after_counts'] == {'checkouts': 1, 'orders': 1, 'items': 1, 'creation_events': 1, 'reserved': 2}, 'P55_DUPLICATE_OR_STOCK')
    need(report['reservation'] == {'stock_rows_reserved': 1, 'reserved_units': 2}, 'NOT_ONE_STOCK_RESERVATION')
    need(order is not None and order['status'] == 'new' and order['pay'] == 'on_receipt' and order['total_kop'] == 344800, 'P55_SQL_ORDER_MISMATCH')
    winners = [r for r in report.get('checkout_response_summaries', []) if r.get('http') == 200]
    need(len(winners) == 1 and winners[0]['orders'] == [{'id': order['id'], 'number': order['number']}]
         and winners[0].get('pay_need') is False, 'P55_RESPONSE_CONTRACT')
    need(report['p55_read_http'] == 200 and report['p55_observed'] == {
        'id': order['id'], 'number': order['number'], 'status': 'new'}, 'P55_READER_ORDER_MISMATCH')
    need(report.get('p59_read_http') == 200 and report.get('p59_observed') == {
        'id': order['number'], 'status': 'new', 'qty': 2}, 'P59_CARD_ORDER_MISMATCH')
    need(report.get('p59_money_fields_absent') is True, 'P59_MONEY_EXPOSED')
    report['p55_p59_number_status_match'] = True
    row['status'] = 'PASS'


def trace_evidence(runtime, report, *, acceptance):
    expected = {'guest-checkout', 'csrf-denial', 'guest-admin', 'cart', 'checkout-a', 'checkout-b', 'p55-orders', 'p59-order'}
    body = runtime.trace_path.read_bytes()
    need(len(body) <= 512 * 1024, 'TRACE_SIZE')
    rows = [json.loads(line) for line in body.splitlines()]
    need(len(rows) <= 8 and all(isinstance(row, dict) and row.get('probe') in expected for row in rows), 'TRACE_SHAPE')
    report['native_http_trace'] = rows
    report['http_requests_observed'] = len(rows)
    if not acceptance: return
    row = begin(report, 'IMMUTABLE_NATIVE_CHAIN_AND_PARALLEL_WORKERS')
    by_label = {r['probe']: r for r in rows}
    need(len(rows) == 8 and set(by_label) == expected, 'HTTP_TRACE_INCOMPLETE')
    for item in rows:
        need(item.get('transport_and_route_guard') is True and item.get('included_pins_match') is True
             and item.get('unknown_includes') == 0 and item.get('legacy_adapter_included') is False
             and item.get('fatal_error_type') is None, 'NATIVE_TRACE_GUARD')
        need(item['php_sapi'] == 'cgi-fcgi' and item['php_version'] == runtime.php_version
             and item['sodium_secretbox'] is True and all(item['extensions'].values()), 'CGI_PROFILE_MISMATCH')
    p55_required = {'public_html/index.php', 'public_html/bootstrap.php', 'public_html/lib_layout.php',
                    'public_html/lib/VsPublicBrowse.php', 'public_html/api/v7/lk-pro-sitelink.php',
                    'public_html/api/v7/_lk_common.php', 'public_html/api/v7/shop.php',
                    'public_html/api/v7/_shop_lib.php', 'public_html/api/v7/_biz_lib.php',
                    'public_html/lib/shop/VsVerifiedContacts.php'}
    for label in ('cart', 'checkout-a', 'checkout-b', 'p55-orders'):
        need(p55_required <= set(by_label[label]['included_source_paths']), 'P55_NATIVE_CHAIN_INCOMPLETE')
    p59_required = {'public_html/index.php', 'public_html/bootstrap.php', 'public_html/lib_layout.php',
                    'public_html/lib/dash/VsAdminGuard.php', 'public_html/lib/dash/VsAdminSessionBridge.php',
                    'public_html/api/v7/_lk_common.php', 'public_html/api/v7/admin-dash-shop.php',
                    'public_html/lib/dash/VsDashShop.php', 'public_html/lib/dash/VsDashAccess.php',
                    'public_html/lib/dash/VsDash.php', 'public_html/lib/dash/config59.php'}
    need(p59_required <= set(by_label['p59-order']['included_source_paths']), 'P59_NATIVE_CHAIN_INCOMPLETE')
    a, b = by_label['checkout-a'], by_label['checkout-b']
    need(a['pid'] != b['pid'] and max(a['started_monotonic_ns'], b['started_monotonic_ns'])
         < min(a['finished_monotonic_ns'], b['finished_monotonic_ns']), 'PHP_WORKER_OVERLAP_NOT_PROVEN')
    report['concurrency']['two_distinct_overlapping_cgi_processes'] = True
    report['concurrency']['server_overlap_ns'] = min(a['finished_monotonic_ns'], b['finished_monotonic_ns']) - max(a['started_monotonic_ns'], b['started_monotonic_ns'])
    report['environment']['php_cgi'] = {k: a[k] for k in ('php_version', 'php_sapi', 'extensions', 'sodium_secretbox')}
    report['native_external_route_acceptance'] = True
    row['status'] = 'PASS'


def execute(runtime, database, buyers, staff, csrf, report, simultaneous_checkout):
    guards(runtime, buyers[0], csrf, report)
    cart_step = begin(report, 'NATIVE_CART')
    report['before_counts'] = counts(runtime, database)
    need(report['before_counts'] == dict.fromkeys(report['before_counts'], 0), 'DB_FIXTURE_NOT_EMPTY')
    status, _, raw = request(runtime, 'POST', '/api/v7/shop/cart-set', probe='cart', cookie='vssid=' + buyers[0],
                             csrf=csrf, body={'pid': 32055, 'qty': 2})
    report['cart_http'] = status
    if status != 200: report['cart_failure_code'] = failure_code(raw)
    need(status == 200 and json_body(raw).get('qty') == 2, 'P55_CART_SET_NOT_OK')
    cart_step['status'] = 'PASS'
    concurrent_step = begin(report, 'CONCURRENT_NATIVE_CHECKOUT')
    payload = {'sel': {'32001': {'delivery': 'courier', 'pay': 'on_receipt'}},
               'receiver': {'name': 'Покупатель Тест'}, 'city': '', 'comment': '', 'agree': True, 'expect_total': 3448}
    reason = None
    try:
        simultaneous_checkout(runtime, database, buyers, csrf, payload, secrets.token_hex(16),
                              request, need, failure_code, report)
        concurrent_step['status'] = 'PASS'
    except (Stop, RuntimeFailure) as error:
        reason = str(error)
    except Exception:
        reason = 'CONCURRENCY_OBSERVER_ERROR'
    if reason:
        report['concurrency_acceptance_error'] = reason
        concurrent_step['status'] = 'BLOCKED' if 'OVERLAP' in reason or 'OBSERVER' in reason or 'GATE' in reason else 'FAIL'
    diagnostic_error = None
    try: postconditions(runtime, database, buyers, staff, report)
    except (Stop, RuntimeFailure) as error: diagnostic_error = str(error)
    if reason: raise Stop(reason)
    if diagnostic_error: raise Stop(diagnostic_error)
    need(report['concurrency'].get('controller_exit_code') == 0, 'CONCURRENCY_GATE_RELEASE_FAILED')
    trace_evidence(runtime, report, acceptance=True)


def main():
    global RuntimeFailure
    parser = argparse.ArgumentParser()
    parser.add_argument('--package-root', type=Path, required=True)
    parser.add_argument('--artifact-dir', type=Path, required=True)
    parser.add_argument('--isolation-mode', required=True)
    args = parser.parse_args()
    report = {'schema': 'viksale.qa743.shop-http/v1', 'status': 'BLOCKED',
              'started_utc': datetime.now(timezone.utc).isoformat(), 'phase': 'INPUTS',
              'outcome': {'steps': []}, 'timeweb_requests': 0, 'production_data_read': False,
              'production_database_dumped': False, 'external_mail_sent': 0, 'real_payments': False,
              'native_external_route_acceptance': False, 'secrets_emitted': False,
              'authentication': {'method': 'EXPLICIT_SYNTHETIC_SESSION_SEEDS_NOT_LOGIN',
                                 'buyer_sessions': 2, 'same_synthetic_buyer_id': BUYER_ID,
                                 'staff_id': STAFF_ID, 'staff_prerequisites': 'seeded role, pass, policy acknowledgment, device hash, 2FA and recent login-code stamp',
                                 'login_or_2fa_delivery_exercised': False, 'native_guards_unmodified': True},
              'payment': {'choice': 'on_receipt', 'online_and_integration_features': False,
                          'provider_configured': False, 'handler_executed': False, 'payment_execution_acceptance': False,
                          'expected_order_status': 'new', 'expected_pay_need': False},
              'source_archive': {'sha256': ARCHIVE_SHA, 'bytes': ARCHIVE_SIZE,
                                 'baseline': '93449b4e27d460b40b1834c1d9051a5a61401bf5'},
              'scope': {'native_external_api_only': True, 'full_QA73_repeated': False,
                        'frontend_assets_fetched': False, 'browser_ui_exercised': False,
                        'timeweb_readiness_claimed': False}}
    runtime, staging = None, None
    artifact_dir = args.artifact_dir
    try:
        need(args.isolation_mode == 'DISPOSABLE_VM_LOOPBACK', 'ISOLATION_MODE_REQUIRED')
        root = args.package_root.resolve(strict=True)
        need(root == EXPECTED_ROOT and args.artifact_dir == EXPECTED_ARTIFACTS
             and not args.package_root.is_symlink() and os.name == 'posix' and os.geteuid() == 0, 'ISOLATED_PATHS_REQUIRED')
        need(not args.artifact_dir.is_symlink(), 'ARTIFACT_DIRECTORY_SYMLINK')
        args.artifact_dir.mkdir(mode=0o700, exist_ok=True)
        need(not any(args.artifact_dir.iterdir()), 'ARTIFACT_DIRECTORY_NOT_EMPTY')
        step = begin(report, 'PINNED_COMPONENT_TO_NATIVE_WEBROOT')
        manifest = verify_bundle(root)
        report['bundle_files'] = manifest['files']
        staging = Path(tempfile.mkdtemp(prefix='qa743-shop-input-', dir='/tmp')).resolve()
        staging.chmod(0o700)
        extract_archive(root, staging)
        inputs = staging / 'inputs'
        source = inputs_manifest(inputs)
        sys.path.insert(0, str(staging / 'runtime'))
        sys.path.insert(0, str(root / 'harness'))
        RuntimeFailure = importlib.import_module('native_runtime').RuntimeFailure
        ShopRuntime = importlib.import_module('shop_runtime').ShopRuntime
        simultaneous_checkout = importlib.import_module('concurrency').simultaneous_checkout
        report['component_attachment'] = json.loads((root / 'COMPONENT-TO-WEBROOT.json').read_bytes())
        step['status'] = 'PASS'
        step = begin(report, 'FRESH_RUNTIME_AND_SYNTHETIC_SCHEMA')
        runtime = ShopRuntime(inputs / 'site', source, root / 'routing')
        with runtime:
            report['environment'] = runtime.safe_versions()
            database, buyers, staff, csrf = bootstrap(runtime, inputs, source, root, report)
            runtime.start_site()
            step['status'] = 'PASS'
            try: execute(runtime, database, buyers, staff, csrf, report, simultaneous_checkout)
            finally:
                if hasattr(runtime, 'trace_path') and 'native_http_trace' not in report:
                    try: trace_evidence(runtime, report, acceptance=False)
                    except Exception: report['trace_diagnostic'] = 'SAFE_TRACE_UNAVAILABLE'
            report['status'] = 'PASS'
    except Exception as error:
        fixed = str(error) if isinstance(error, Stop) or (RuntimeFailure is not None and isinstance(error, RuntimeFailure)) else 'SHOP_HARNESS_ERROR'
        reason = fixed if re.fullmatch(r'[A-Z0-9_]{1,100}', fixed) else 'SHOP_HARNESS_ERROR'
        report['reason'] = reason
        if runtime is not None and runtime._server is not None:
            report['status'] = 'BLOCKED' if any(x in reason for x in ('OVERLAP', 'OBSERVER', 'GATE_RELEASE', 'GATE_NOT_READY', 'GATE_EXITED')) else 'FAIL'
        if report['outcome']['steps'] and report['outcome']['steps'][-1]['status'] != 'PASS':
            report['outcome']['steps'][-1]['status'] = report['status']
    finally:
        staging_removed = staging is None
        if staging is not None:
            try: shutil.rmtree(staging); staging_removed = True
            except Exception: staging_removed = False
        cleanup = dict(runtime.cleanup_report) if runtime is not None else {'attempted': True, 'processes_stopped': True, 'private_tree_removed': True}
        cleanup['staging_removed'] = staging_removed
        cleanup['completed'] = staging_removed and (runtime is None or runtime.cleanup_ok)
        report['cleanup'] = cleanup
        if not cleanup['completed']:
            report['status'] = 'FAIL'; report['reason'] = 'OWNED_CLEANUP_FAILED'
        report['outcome']['steps'].append({'name': 'OWNED_RUNTIME_CLEANUP', 'status': 'PASS' if cleanup['completed'] else 'FAIL'})
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    # Only this explicitly approved destination can receive the redacted result.
    if artifact_dir == EXPECTED_ARTIFACTS and artifact_dir.is_dir() and not artifact_dir.is_symlink():
        body = (json.dumps(report, indent=2, ensure_ascii=False) + '\n').encode()
        need(len(body) <= 2 * 1024 * 1024, 'SAFE_RESULT_SIZE')
        private_file(artifact_dir / ARTIFACT, body)
    summary = {'status': report['status'], 'artifact': ARTIFACT,
               'steps': report['outcome']['steps'], 'cleanup': {'completed': report['cleanup']['completed']}}
    text = json.dumps(summary, separators=(',', ':'))
    need(len(text.encode()) <= 2048, 'STDOUT_SIZE')
    print(text, flush=True)
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    raise SystemExit(main())
