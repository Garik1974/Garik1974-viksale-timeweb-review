"""QA73: two genuinely overlapping P55 checkouts in the unchanged QA72 fixture."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import secrets
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'runtime'))
from native_runtime import NativeRuntime, RuntimeFailure  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from concurrency import simultaneous_checkout  # noqa: E402

UA = 'VikSale synthetic commerce acceptance'
BUYER_ID = 32002
STAFF_ID = 32003


def need(condition, reason):
    if not condition:
        raise RuntimeFailure(reason)


def private_file(path, body):
    with path.open('xb') as f:
        f.write(body)
    path.chmod(0o600)


def pins(inputs):
    data = json.loads((inputs / 'manifest.json').read_text())
    for name, expected in data['other_files'].items():
        path = inputs / name
        need(not path.is_symlink() and path.resolve().is_relative_to(inputs), 'FIXTURE_PIN_PATH')
        body = path.read_bytes()
        need(len(body) == expected['bytes'] and hashlib.sha256(body).hexdigest() == expected['sha256'], 'FIXTURE_PIN_MISMATCH')
    return data


def bootstrap(runtime, inputs, manifest):
    ident = runtime.admin('SELECT @@datadir, @@port, VERSION();').split('\t')
    need(len(ident) == 3 and Path(ident[0]).resolve(strict=True).is_relative_to(runtime.private_dir)
         and ident[1] == str(runtime.mysql_port) and ident[2].startswith('8.0.'), 'NONPRIVATE_MYSQL')
    suffix = secrets.token_hex(7)
    database, user, password = 'qa72shop_' + suffix, 'qa72c_' + suffix, secrets.token_hex(24)
    runtime.admin(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
    for name in manifest['ddl_order']:
        ddl = (inputs / name).read_text(encoding='utf-8-sig')
        need(not re.search(r'(?im)^\s*(?:USE\b|SOURCE\b|\x5c[.!])', ddl), 'DDL_SCHEMA_ESCAPE')
        runtime.admin(ddl, database=database)
    runtime.admin(f"CREATE USER '{user}'@'127.0.0.1' IDENTIFIED BY '{password}';")
    runtime.admin(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{database}`.* TO '{user}'@'127.0.0.1';")
    # Lighttpd CGI need not forward the parent's environment. Use the private
    # sibling selected by the real bootstrap when VS_PRIVATE_DIR is absent.
    private = runtime.app_root / 'private'
    private.mkdir(mode=0o700)
    sessions = private / 'sessions'
    admin_sessions = private / 'admin-sessions'
    sessions.mkdir(mode=0o700)
    admin_sessions.mkdir(mode=0o700)
    salt = secrets.token_hex(24)
    env = {
        'VS_PRIVATE_DIR': str(private), 'VS_DB_HOST': '127.0.0.1', 'VS_DB_PORT': str(runtime.mysql_port),
        'VS_DB_NAME': database, 'VS_DB_USER': user, 'VS_DB_PASS': password, 'VS_DASH_SALT': salt,
        'VS_ADMIN_SESS_DIR': str(admin_sessions), 'VS_RATE_SALT': secrets.token_hex(24),
        'VS_SHOP_PD_KEY': base64.b64encode(secrets.token_bytes(32)).decode('ascii'),
    }
    private_file(private / 'vs.env', ''.join(f'{key}={value}\n' for key, value in env.items()).encode())
    needed = runtime._run(runtime.php_cli_args + ['-r', 'echo (int)function_exists("sodium_crypto_secretbox");']).stdout
    need(needed == b'1', 'SODIUM_UNAVAILABLE')
    runtime.php_flags += ['-d', 'session.save_path=' + str(sessions), '-d', 'session.use_strict_mode=1',
                          '-d', 'session.use_only_cookies=1', '-d', 'allow_url_fopen=0', '-d', 'allow_url_include=0',
                          '-d', 'sendmail_path=/bin/false', '-d', 'disable_functions=mail,fsockopen,pfsockopen,stream_socket_client,socket_connect,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open']
    buyer_cookie, staff_cookie, csrf = [secrets.token_hex(24) for _ in range(3)]
    private_file(sessions / ('sess_' + buyer_cookie), f'uid|i:{BUYER_ID};csrf|s:{len(csrf)}:"{csrf}";'.encode())
    ua_hash, now = hashlib.sha256((UA + '|' + salt).encode()).hexdigest(), int(time.time())
    s = ('vsag|a:6:{s:2:"id";i:%d;s:3:"ver";i:1;s:2:"ua";s:64:"%s";s:5:"twofa";b:1;'
         's:2:"at";i:%d;s:3:"act";i:%d;}vsd_code|a:1:{s:5:"login";i:%d;}vsd_code_admin|i:%d;' %
         (STAFF_ID, ua_hash, now, now, now, STAFF_ID))
    private_file(admin_sessions / ('sess_' + staff_cookie), s.encode())
    return database, buyer_cookie, staff_cookie, csrf


def request(runtime, method, path, *, cookie=None, csrf=None, body=None, idem=None):
    headers = {'User-Agent': UA, 'Accept': 'application/json'}
    if cookie:
        headers['Cookie'] = cookie
    if csrf:
        headers['X-CSRF-Token'] = csrf
    if idem:
        headers['Idempotency-Key'] = idem
    if method == 'POST':
        headers.update({'Content-Type': 'application/json', 'Origin': runtime.origin, 'Sec-Fetch-Site': 'same-origin'})
    return runtime.exchange(method, path, headers=headers,
                            data=json.dumps(body, separators=(',', ':')).encode() if body is not None else None)


def json_body(body):
    try:
        value = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise RuntimeFailure('RESPONSE_JSON_INVALID') from None
    need(isinstance(value, dict), 'RESPONSE_JSON_SHAPE')
    return value


def failure_code(body):
    try:
        value = json_body(body).get('error')
    except RuntimeFailure:
        return 'NON_JSON_ERROR'
    if value == 'API route not found':
        return 'INDEX_ROUTE_NOT_FOUND'
    if isinstance(value, dict):
        code = value.get('code')
        if isinstance(code, str) and re.fullmatch(r'[A-Z_]{1,48}', code):
            return code
    return 'UNRECOGNIZED_ERROR'


def count(runtime, database):
    values = runtime.admin('SELECT (SELECT COUNT(*) FROM vs_shop_checkouts), (SELECT COUNT(*) FROM vs_biz_orders), (SELECT COUNT(*) FROM vs_biz_order_items), (SELECT COUNT(*) FROM vs_biz_audit WHERE action = \'shop_order_new\'), (SELECT reserved FROM vs_biz_stock WHERE product_id=32055 AND wh_id=32100);', database=database).split('\t')
    return dict(zip(('checkouts', 'orders', 'items', 'creation_events', 'reserved'), map(int, values), strict=True))


def scenario(runtime, database, buyer_cookie, staff_cookie, csrf, report):
    buyer = 'vssid=' + buyer_cookie
    staff = 'vs_adm=' + staff_cookie
    report['phase'] = 'CART_SET'
    before = count(runtime, database)
    need(before == dict.fromkeys(before, 0), 'DB_FIXTURE_NOT_EMPTY')
    status, cart_headers, cart_body = request(runtime, 'POST', '/api/v7/shop/cart-set', cookie=buyer, csrf=csrf,
                                              body={'pid': 32055, 'qty': 2})
    report['cart_http'] = status
    report['p55_adapter_dispatched'] = any(key.lower() == 'x-qa72-dispatch' and value == 'p55' for key, value in cart_headers)
    if status != 200:
        report['cart_failure_code'] = failure_code(cart_body)
    need(status == 200, 'P55_CART_SET_NOT_OK')
    report['phase'] = 'CONCURRENT_CHECKOUT'
    body = {'sel': {'32001': {'delivery': 'courier', 'pay': 'on_receipt'}},
            'receiver': {'name': 'Покупатель Тест'}, 'city': '', 'comment': '', 'agree': True, 'expect_total': 3448}
    idem = secrets.token_hex(16)
    winner_raw = simultaneous_checkout(runtime, database, buyer_cookie, csrf, body, idem,
                                       request, need, failure_code, report)
    winner = json_body(winner_raw)
    need(len(winner.get('orders', [])) == 1 and winner.get('pay') == {'need': False}, 'P55_RESPONSE_CONTRACT')
    order = winner['orders'][0]
    need(type(order.get('id')) is int and re.fullmatch(r'VS-\d{6}-\d{5}', order.get('number', '')) is not None, 'P55_ORDER_IDENTIFIER')
    after = count(runtime, database)
    report['before_counts'], report['after_counts'] = before, after
    need(after == {'checkouts': 1, 'orders': 1, 'items': 1, 'creation_events': 1, 'reserved': 2}, 'P55_DUPLICATE_OR_STOCK')
    actual = runtime.admin('SELECT id,number,status,pay,total_kop FROM vs_biz_orders;', database=database).split('\t')
    need(actual == [str(order['id']), order['number'], 'new', 'on_receipt', '344800'], 'P55_SQL_ORDER_MISMATCH')
    report['order'] = {'id': order['id'], 'number': order['number'], 'status': 'new', 'qty': 2, 'total_kop': 344800}
    report['concurrent_checkout_no_duplicate'] = True
    stock = runtime.admin('SELECT COUNT(*), SUM(reserved) FROM vs_biz_stock WHERE reserved > 0;', database=database).split('\t')
    need(stock == ['1','2'], 'NOT_ONE_STOCK_RESERVATION')
    report['reservation'] = {'stock_rows_reserved': 1, 'reserved_units': 2}
    report['phase'] = 'P55_AND_P59_READ'
    status, _, raw = request(runtime, 'GET', '/api/v7/shop/orders', cookie=buyer)
    report['p55_read_http'] = status
    items = json_body(raw).get('items', [])
    report['p55_observed'] = {key: items[0].get(key) for key in ('id', 'number', 'status')} if len(items) == 1 and isinstance(items[0], dict) else None
    need(status == 200 and len(items) == 1 and items[0].get('id') == order['id'] and items[0].get('number') == order['number']
         and items[0].get('status') == 'new', 'P55_READER_ORDER_MISMATCH')
    path = '/admin2/api/dash-shop?action=order&id=' + order['number']
    status, p59_headers, raw = request(runtime, 'GET', path, cookie=staff)
    report['p59_read_http'] = status
    report['p59_adapter_dispatched'] = any(key.lower() == 'x-qa72-dispatch' and value == 'p59' for key, value in p59_headers)
    if status != 200:
        report['p59_failure_code'] = failure_code(raw)
        raise RuntimeFailure('P59_CARD_NOT_OK')
    card = json_body(raw)
    report['p59_observed'] = {key: card.get(key) for key in ('id', 'status', 'qty')}
    report['p59_id_semantics'] = 'order number, not numeric SQL id'
    need(card.get('id') == order['number'] and card.get('status') == 'new' and card.get('qty') == 2,
         'P59_CARD_ORDER_MISMATCH')
    need('total' not in card and 'total_kop' not in card, 'P59_MONEY_EXPOSED')
    status, _, guest = request(runtime, 'GET', path)
    report['p59_guest_http'] = status
    need(status in {401,403,404} and order['number'].encode() not in guest, 'P59_GUEST_ACCESS')
    report['p55_p59_number_status_match'] = True
    report['phase'] = 'FINISHED'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    inputs = args.inputs.resolve(strict=True)
    report = {'schema': 'viksale.qa72.commerce.shop/v1', 'status': 'BLOCKED', 'phase': 'INPUTS',
              'secrets_emitted': False, 'timeweb_requests': 0, 'external_mail_transport': False,
              'real_payment_requested': False, 'browser_double_click_exercised': False,
              'fixture_sessions': ['synthetic buyer after verification', 'synthetic staff after pass and acknowledgment'],
              'p55_router': 'bounded test-only dispatch to unchanged P55 PHP endpoint',
              'p59_router': 'exact application front controller and authentication guard',
              'native_endpoints_executed': False, 'continuation': 'QA73_CONCURRENT_CHECKOUT',
              'passed_QA72_tests_repeated': False, 'payments': 'on_receipt_only'}
    runtime = None
    try:
        manifest = pins(inputs)
        runtime = NativeRuntime(inputs / 'site', manifest)
        report['phase'] = 'RUNTIME'
        with runtime:
            report['environment'] = runtime.safe_versions()
            report['phase'] = 'SYNTHETIC_SCHEMA'
            database, buyer, staff, csrf = bootstrap(runtime, inputs, manifest)
            report['phase'] = 'CGI_TLS'
            runtime.start_site()
            report['native_endpoints_executed'] = True
            scenario(runtime, database, buyer, staff, csrf, report)
            report['status'] = 'PASS_NATIVE_HTTP_AND_SQL'
    except RuntimeFailure as error:
        report['reason'] = str(error)
        if report['native_endpoints_executed']:
            report['status'] = 'BLOCKED' if str(error).startswith(('CONCURRENCY_GATE_', 'CONCURRENT_DB_OVERLAP_NOT_PROVEN')) else 'FAIL'
    except Exception:
        report['reason'] = 'SHOP_HARNESS_IO_ERROR'
        if report['native_endpoints_executed']:
            report['status'] = 'FAIL'
    if runtime is not None:
        report['cleanup_ok'] = runtime.cleanup_ok
        if not runtime.cleanup_ok and report['status'].startswith('PASS'):
            report.update(status='FAIL', reason='CLEANUP_FAILED')
    artifact = 'qa72-commerce-shop.json'
    (args.artifacts / artifact).write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'artifact': artifact, 'status': report['status']}), flush=True)
    return 0 if report['status'].startswith('PASS') else 2


if __name__ == '__main__':
    raise SystemExit(main())
