"""QA746: real isolated Chrome UI, native P55/P59 logins, one COD order.

This child is launched only by the owned Windows/WSL coordinator. READY, synthetic
credentials and the two native-app OTPs use anonymous process pipes and memory.
Only the final bounded safe report may be persisted. Application sources and
native routing are unchanged. No session storage/cookie injection or API bypass.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import select
import socket
import socketserver
import sys
import threading
from urllib.parse import parse_qs, urlsplit

HOST = 'qa746-shop.example.test'
ORIGIN = 'https://' + HOST
CUSTOMER_LOGIN = '/login?back=/market/'
STAFF_LOGIN = '/admin2/login.php?back=/admin2/?s=shop_orders'
STAFF_HOME = '/admin2/?s=shop_orders'
ORDER_PATTERN = r'VS-\d{6}-\d{5}'


class Stop(RuntimeError):
    pass


def need(condition, reason):
    if not condition:
        raise Stop(reason)


def now():
    return datetime.now(timezone.utc).isoformat()


def ipc_read(limit=16384):
    raw = sys.stdin.buffer.readline(limit + 1)
    need(0 < len(raw) <= limit and raw.endswith(b'\n'), 'PRIVATE_INPUT_BOUND')
    value = json.loads(raw)
    need(isinstance(value, dict), 'PRIVATE_INPUT_SHAPE')
    return value


def emit(frame):
    # The coordinator consumes this private pipe. OTP frames are never artifacts.
    print(json.dumps(frame, separators=(',', ':'), ensure_ascii=True), flush=True)


def native_otp(purpose):
    emit({'event': 'OTP_REQUEST', 'purpose': purpose})
    reply = ipc_read()
    need(reply.get('event') == 'OTP' and reply.get('purpose') == purpose
         and re.fullmatch(r'\d{6}', reply.get('code', '')), 'NATIVE_OTP_FRAME')
    return reply['code']


class Tunnel(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, port):
        self.upstream_port = port
        self.accepted = 0
        self.denied = 0
        self.forwarded_nonloopback = 0
        super().__init__(('127.0.0.1', 0), TunnelConnection)


class TunnelConnection(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            raw = b''
            while b'\r\n\r\n' not in raw and len(raw) < 8192:
                part = self.request.recv(4096)
                if not part:
                    return
                raw += part
            end = raw.find(b'\r\n\r\n')
            first = raw.split(b'\r\n', 1)[0].split(b' ')
            target = HOST.encode('ascii') + b':443'
            if end < 0 or first not in ([b'CONNECT', target, b'HTTP/1.1'], [b'CONNECT', target, b'HTTP/1.0']):
                self.server.denied += 1
                self.request.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
                return
            # There is no hostname resolution or variable destination here.
            with socket.create_connection(('127.0.0.1', self.server.upstream_port), timeout=5) as upstream:
                self.server.accepted += 1
                self.request.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
                if raw[end + 4:]:
                    upstream.sendall(raw[end + 4:])
                sockets = {self.request: upstream, upstream: self.request}
                total = 0
                while total < 16 * 1024 * 1024:
                    available = select.select(list(sockets), [], [], 30)[0]
                    if not available:
                        break
                    for source in available:
                        block = source.recv(65536)
                        if not block:
                            return
                        total += len(block)
                        sockets[source].sendall(block)
        except OSError:
            self.request.close()


def response_json(response):
    need(response is not None, 'RESPONSE_MISSING')
    value = response.json()
    need(isinstance(value, dict), 'JSON_RESPONSE_SHAPE')
    # Never return the raw response to an artifact or exception message.
    return value


def purpose_gate(frame, purpose):
    row = frame.get('preflight', {}).get(purpose, {})
    return (row.get('status') == 'PASS' and row.get('native_call_confirmed') is True
            and row.get('local_only') is True and row.get('external_deny_before_transport') is True)


def safe_path(raw_url):
    parsed = urlsplit(raw_url)
    need(parsed.hostname == HOST, 'OBSERVATION_ORIGIN')
    path = parsed.path
    need(re.fullmatch(r'/[A-Za-z0-9_./-]*', path), 'OBSERVATION_PATH')
    # Query values (including credentials, tokens and arbitrary IDs) are omitted.
    action = parse_qs(parsed.query).get('action', [])
    allowed = {'password', 'code', 'resend', 'orders', 'order'}
    return path, action[0] if len(action) == 1 and action[0] in allowed else None


def page_observer(page, actor, report):
    def observe(response):
        try:
            parsed = urlsplit(response.url)
            if parsed.hostname != HOST:
                return
            path, action = safe_path(response.url)
            if len(report['http_observations']) >= 300:
                report['http_observations_truncated'] = True
                return
            report['http_observations'].append({'actor': actor, 'method': response.request.method,
                'path': path, 'action': action, 'http': response.status,
                'resource_type': response.request.resource_type})
        except Exception:
            report['observer_shape_rejections'] += 1
    page.on('response', observe)
    page.on('pageerror', lambda error: report['browser_script_error_counts'].__setitem__(actor, report['browser_script_error_counts'][actor] + 1))


def begin(report, name):
    row = {'step': name, 'status': 'BLOCKED', 'started_at_utc': now(), 'attempted': True}
    report['steps'].append(row)
    report['phase'] = name
    return row


def passed(row, **facts):
    row.update(status='PASS', finished_at_utc=now(), facts=facts)


def blocked(row, reason, next_step, error=None):
    row.update(status='BLOCKED', finished_at_utc=now(), reason=reason, minimum_next_step=next_step)
    if error is not None:
        # Exception text can contain entered values or raw HTTP bodies.
        row['exception_class'] = type(error).__name__


def endpoint(path, method=None, action=None):
    def predicate(response):
        parsed = urlsplit(response.url)
        return (parsed.hostname == HOST and parsed.path == path
                and (method is None or response.request.method == method)
                and (action is None or parse_qs(parsed.query).get('action') == [action]))
    return predicate


def customer_login(page, frame, report):
    row = begin(report, 'CUSTOMER_NATIVE_LOGIN_FORM')
    try:
        response = page.goto(ORIGIN + CUSTOMER_LOGIN, wait_until='load', timeout=45000)
        need(response is not None and response.status == 200, 'CUSTOMER_FORM_HTTP')
        widget = page.locator('[data-vse]')
        widget.locator('[data-f="id"]').wait_for(state='visible')
        need(widget.count() == 1 and widget.locator('[data-f="go1"]').is_visible(), 'CUSTOMER_NATIVE_WIDGET')
        passed(row, http=200, native_widget=True, native_js_control=True, route='/login')
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'CUSTOMER_FORM_NOT_RENDERED',
                'Restore exact native login template/JS dependency reported in the bounded HTTP trace; do not replace the form.', error)
        return False
    row = begin(report, 'CUSTOMER_CLOSED_MAIL_PRECONDITION')
    if not purpose_gate(frame, 'customer'):
        blocked(row, 'CUSTOMER_LOCAL_ONLY_PREFLIGHT_NOT_PASS', 'Provide customer native-call and local-only recipient/transport preflight before clicking send.')
        return False
    passed(row, native_call_confirmed=True, local_only=True, out_of_list_denied_before_transport=True)
    row = begin(report, 'CUSTOMER_NATIVE_CODE_SEND')
    try:
        widget.locator('[data-f="id"]').fill(frame['customerLogin'])
        widget.locator('[data-f="privacy"]').check()
        with page.expect_response(endpoint('/api/v7/auth/enter/send', 'POST'), timeout=20000) as sent:
            widget.locator('[data-f="go1"]').click()
        value = response_json(sent.value)
        need(sent.value.status == 200 and 'demo_code' not in value, 'CUSTOMER_SEND_NOT_NATIVE_200')
        widget.locator('[data-f="code"]').wait_for(state='visible')
        passed(row, http=200, native_code_form_visible=True, demo_code_absent=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'CUSTOMER_SEND_UI_BLOCKED',
                'Resolve the exact native send status/dependency in the HTTP and server receipts; no OTP/session bypass.', error)
        return False
    row = begin(report, 'CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION')
    code = None
    try:
        code = native_otp('customer')
        # Native vs-enter submits on the sixth input digit. Attach both waits
        # before filling; clicking go2 afterward would race the real redirect.
        # The check response body may become unavailable during navigation, so
        # prove the resulting native session with the storefront's own me read.
        with page.expect_response(endpoint('/api/v7/shop/me', 'GET'), timeout=25000) as identity:
            with page.expect_response(endpoint('/api/v7/auth/enter/check', 'POST'), timeout=20000) as checked:
                widget.locator('[data-f="code"]').fill(code)
                code = None
            need(checked.value.status == 200, 'CUSTOMER_NATIVE_CHECK_HTTP')
        page.wait_for_url(ORIGIN + '/market/', timeout=20000)
        value = response_json(identity.value)
        need(identity.value.status == 200 and value.get('me', {}).get('auth') is True, 'CUSTOMER_NATIVE_SESSION_NOT_AUTHENTICATED')
        passed(row, http=200, native_code_autosubmit=True, native_redirect='/market/',
               storefront_me_http=200, native_authenticated_session=True, seeded_session=False)
        return True
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'CUSTOMER_CODE_CHECK_UI_BLOCKED',
                'Resolve native check/redirect or required synthetic account schema; keep code handling native.', error)
        return False
    finally:
        code = None


def customer_order(page, frame, report, authenticated):
    row = begin(report, 'P55_NATIVE_STOREFRONT_AFTER_LOGIN')
    if not authenticated:
        blocked(row, 'CUSTOMER_AUTH_DEPENDENCY', 'Complete the failed customer native login step first.')
        return None
    try:
        page.locator('#vss[data-api="/api/v7/shop/"]').wait_for(state='visible', timeout=20000)
        passed(row, route='/market/', native_shop_root=True)
    except Exception as error:
        blocked(row, 'P55_NATIVE_STOREFRONT_NOT_RENDERED', 'Resolve pinned native storefront route or required UI dependency; no synthetic storefront substitution.', error)
        return None
    row = begin(report, 'P55_NATIVE_PRODUCT_ADD_TO_CART')
    try:
        product = int(frame['productId'])
        need(product == 32055, 'SYNTHETIC_PRODUCT_ID')
        # Direct navigation to a source-defined product URL is ordinary browser UI.
        # It does not submit a hidden API request or fabricate a cart/session.
        response = page.goto(ORIGIN + frame['productPath'], wait_until='load', timeout=30000)
        need(response is not None and response.status == 200, 'P55_PRODUCT_DOCUMENT_HTTP')
        # Native detail page uses toCart; add/data-id belongs to catalog cards.
        add = page.locator('#vss [data-act="toCart"]')
        add.wait_for(state='visible', timeout=20000)
        with page.expect_response(endpoint('/api/v7/shop/cart-set', 'POST'), timeout=20000) as added:
            add.click()
        value = response_json(added.value)
        need(added.value.status == 200 and value.get('qty') == 1, 'P55_NATIVE_CART_SET_CONTRACT')
        passed(row, http=200, synthetic_product_id=product, added_quantity=1, ordinary_native_button=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_NATIVE_ADD_UI_BLOCKED',
                'Restore the exact product/native JS dependency or route shown in the trace; do not create the cart via a direct test API call.', error)
        return None
    row = begin(report, 'P55_NATIVE_CART_AND_QUOTE')
    try:
        cart_link = page.locator('#vss .vss-icons a.vss-ib[data-nav][href="/market/cart/"]')
        need(cart_link.count() == 1 and cart_link.is_visible(), 'P55_NATIVE_CART_LINK')
        with page.expect_response(endpoint('/api/v7/shop/quote', 'POST'), timeout=20000) as quoted:
            cart_link.click()
        page.wait_for_url(ORIGIN + '/market/cart/', timeout=15000)
        row['observed_quote_http'] = quoted.value.status
        row['observed_quote_route'] = '/api/v7/shop/quote'
        if quoted.value.status != 200:
            try:
                error = response_json(quoted.value).get('error')
                if error == 'API route not found':
                    row['safe_native_error'] = 'INDEX_ROUTE_NOT_FOUND'
            except Exception:
                pass
        need(quoted.value.status == 200, 'P55_NATIVE_QUOTE_ROUTE_NOT_200')
        page.locator('[data-act="order"]').wait_for(state='visible')
        passed(row, native_spa_cart_link_clicked=True, native_browser_route='/market/cart/',
               quote_http=200, native_checkout_controls=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_NATIVE_CART_UI_BLOCKED',
                'Pin and separately approve the missing native quote routing dependency, then test only that changed candidate; this run does not augment native dispatch.', error)
        return None
    row = begin(report, 'P55_NATIVE_COD_CHECKOUT')
    try:
        pickup = page.locator('input[data-chg="dlv"][value="pickup"]')
        need(pickup.count() == 1, 'P55_PICKUP_OPTION')
        if not pickup.is_checked():
            with page.expect_response(endpoint('/api/v7/shop/quote', 'POST'), timeout=15000) as picked:
                pickup.check()
            need(picked.value.status == 200, 'P55_PICKUP_REQUOTE')
        pay = page.locator('input[data-chg="pay"][value="on_receipt"]')
        need(pay.count() == 1, 'P55_COD_OPTION')
        if not pay.is_checked():
            with page.expect_response(endpoint('/api/v7/shop/quote', 'POST'), timeout=15000) as payment:
                pay.check()
            need(payment.value.status == 200, 'P55_COD_REQUOTE')
        page.locator('#vssRn').fill('QA746 Buyer')
        page.locator('input[data-chg="agree"]').check()
        with page.expect_response(endpoint('/api/v7/shop/checkout', 'POST'), timeout=25000) as checkout:
            page.locator('[data-act="order"]').click()
        value = response_json(checkout.value)
        need(checkout.value.status == 200 and isinstance(value.get('orders'), list)
             and len(value['orders']) == 1 and value.get('pay', {}).get('need') is False, 'P55_COD_CHECKOUT_CONTRACT')
        raw = value['orders'][0]
        need(isinstance(raw.get('id'), int) and re.fullmatch(ORDER_PATTERN, raw.get('number', '')), 'P55_ORDER_PROJECTION')
        order = {'id': raw['id'], 'number': raw['number'], 'status': None, 'pay': 'on_receipt'}
        passed(row, http=200, order_reference={'id': order['id'], 'number': order['number']},
               online_payment_needed=False, native_ui_submit=True, status_read_pending=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_COD_CHECKOUT_UI_BLOCKED',
                'Resolve the exact native checkout dependency in the safe trace; retain on_receipt and disabled real providers.', error)
        return None
    row = begin(report, 'P55_NATIVE_CHECKOUT_CONFIRMATION')
    try:
        page.get_by_role('heading', name=re.compile(r'Заказ оформлен')).wait_for(state='visible', timeout=15000)
        matches = [item for item in report['http_observations']
                   if item['actor'] == 'customer' and item['path'] == '/api/v7/shop/checkout-info']
        need(matches and matches[-1]['http'] == 200, 'P55_CHECKOUT_INFO_HTTP')
        need(page.locator('#vssMain .vsl-row__t').filter(has_text=order['number']).count() == 1, 'P55_CONFIRMATION_ORDER_NUMBER')
        passed(row, native_confirmation_visible=True, number=order['number'], checkout_info_http=200)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_NATIVE_CONFIRMATION_UI_BLOCKED',
                'Resolve the exact native checkout-info routing/confirmation dependency; preserve the already observed checkout result.', error)
    row = begin(report, 'P55_NATIVE_ORDER_VISIBLE')
    try:
        orders_link = page.locator('#vss .vss-icons a.vss-ib[data-nav][href="/account/purchases/orders/"]')
        need(orders_link.count() == 1 and orders_link.is_visible(), 'P55_NATIVE_ORDERS_LINK')
        with page.expect_response(endpoint('/api/v7/shop/orders', 'GET'), timeout=20000) as listed:
            orders_link.click()
        value = response_json(listed.value)
        need(listed.value.status == 200, 'P55_ORDER_READ_HTTP')
        page.wait_for_url(ORIGIN + '/account/purchases/orders/', timeout=15000)
        matches = [item for item in value.get('items', []) if item.get('id') == order['id']]
        need(len(matches) == 1 and matches[0].get('number') == order['number'] and matches[0].get('status') == 'new', 'P55_NATIVE_ORDER_STATUS')
        card = page.locator(f'.vss-ord[data-order="{order["id"]}"]')
        card.wait_for(state='visible')
        need(order['number'] in card.locator('.vss-ord__h').inner_text()
             and 'Ждёт подтверждения продавца' in card.locator('.vss-ord__h').inner_text(), 'P55_ORDER_DOM')
        order['p55_visible'] = True
        order['status'] = 'new'
        passed(row, http=200, number=order['number'], status='new', native_order_card_visible=True,
               native_spa_orders_link_clicked=True,
               safe_dom_assertion_sha256=hashlib.sha256((order['number'] + '|new|P55_NATIVE_CARD').encode()).hexdigest())
    except Exception as error:
        order['p55_visible'] = False
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_ORDER_UI_NOT_VISIBLE',
                'Restore native purchases/order page or its routed read dependency; no alternate API read used as browser acceptance.', error)
    return order


def staff_login(page, frame, report):
    row = begin(report, 'STAFF_NATIVE_LOGIN_FORM')
    try:
        response = page.goto(ORIGIN + STAFF_LOGIN, wait_until='load', timeout=30000)
        need(response is not None and response.status == 200, 'STAFF_FORM_HTTP')
        page.get_by_label('Логин или почта', exact=True).wait_for(state='visible')
        need(page.locator('[data-vd-root][data-login]').get_attribute('data-login-api') == '/admin2/api/login', 'STAFF_NATIVE_API_SELECTION')
        passed(row, http=200, native_form=True, native_api='/admin2/api/login')
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'STAFF_FORM_NOT_RENDERED',
                'Resolve exact native admin2 template/JS/iso dependency; do not inject staff session state.', error)
        return False
    row = begin(report, 'STAFF_CLOSED_MAIL_PRECONDITION')
    if not purpose_gate(frame, 'staff'):
        blocked(row, 'STAFF_LOCAL_ONLY_PREFLIGHT_NOT_PASS', 'Provide ordinary-staff native-call and local-only delivery preflight before password submit.')
        return False
    passed(row, native_call_confirmed=True, local_only=True, out_of_list_denied_before_transport=True)
    row = begin(report, 'STAFF_NATIVE_PASSWORD_AND_CODE_SEND')
    try:
        page.get_by_label('Логин или почта', exact=True).fill(frame['staffLogin'])
        page.get_by_label('Пароль', exact=True).fill(frame['staffPassword'])
        with page.expect_response(endpoint('/admin2/api/login', 'POST', 'password'), timeout=20000) as password:
            page.get_by_role('button', name='Войти', exact=True).click()
        value = response_json(password.value)
        need(password.value.status == 200 and value.get('need_code') is True and 'demo_code' not in value, 'STAFF_NATIVE_PASSWORD_CONTRACT')
        page.get_by_label('Код из письма, 6 цифр', exact=True).wait_for(state='visible')
        passed(row, http=200, ordinary_password_to_code=True, demo_code_absent=True, native_code_form=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'STAFF_PASSWORD_UI_BLOCKED',
                'Resolve native staff password/role/setup dependency and local sink receipt; trusted/setup bypass is not an alternative.', error)
        return False
    row = begin(report, 'STAFF_NATIVE_CODE_CHECK_AND_SESSION')
    code = None
    try:
        code = native_otp('staff')
        page.get_by_label('Код из письма, 6 цифр', exact=True).fill(code)
        code = None
        # Native JS navigates immediately on a successful code response. Read
        # its HTTP status and prove the resulting guard/session by the actual
        # protected document, not a response body from a page being destroyed.
        with page.expect_response(endpoint('/admin2/', 'GET'), timeout=25000) as dashboard:
            with page.expect_response(endpoint('/admin2/api/login', 'POST', 'code'), timeout=20000) as checked:
                page.get_by_role('button', name='Войти', exact=True).click()
            need(checked.value.status == 200, 'STAFF_NATIVE_CODE_HTTP')
        page.wait_for_url(lambda url: urlsplit(url).hostname == HOST and urlsplit(url).path == '/admin2/',
                          wait_until='load', timeout=20000)
        need(dashboard.value.status == 200, 'STAFF_NATIVE_GUARDED_DOCUMENT_HTTP')
        page.locator('[data-vd-root]:not([data-login])').wait_for(state='visible', timeout=15000)
        need(page.locator('[data-login]').count() == 0, 'STAFF_NATIVE_REDIRECT')
        passed(row, http=200, native_redirect='/admin2/', native_code_required=True,
               protected_document_http=200, native_dashboard_root=True, seeded_session=False)
        return True
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'STAFF_CODE_CHECK_UI_BLOCKED',
                'Resolve native code/guard/session bridge dependency; never supply a prepared session.', error)
        return False
    finally:
        code = None


def staff_order(page, report, authenticated, order):
    row = begin(report, 'P59_NATIVE_SHOP_SCREEN')
    if not authenticated:
        blocked(row, 'STAFF_AUTH_DEPENDENCY', 'Complete the failed staff native login step first.')
        return
    try:
        if page.url != ORIGIN + STAFF_HOME:
            response = page.goto(ORIGIN + STAFF_HOME, wait_until='load', timeout=30000)
            need(response is not None and response.status == 200, 'P59_SHOP_DOCUMENT_HTTP')
        root = page.locator('[data-vd-root]:not([data-login])')
        root.wait_for(state='visible', timeout=20000)
        page.get_by_role('heading', name='Заказы', exact=True).wait_for(state='visible', timeout=20000)
        passed(row, route='/admin2/?s=shop_orders', native_admin_root=True, orders_heading_visible=True)
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P59_NATIVE_SCREEN_NOT_RENDERED',
                'Resolve the exact P59 native screen/asset/read dependency; preserve the real staff login result separately.', error)
        return
    row = begin(report, 'P55_P59_SAME_ORDER_NUMBER_AND_STATUS')
    if order is None:
        blocked(row, 'P55_NATIVE_UI_ORDER_NOT_CREATED', 'Repair and separately pin the failed P55 native UI dependency, then repeat only the affected linked scenario; no synthetic precreated order substitutes for it.')
        return
    try:
        table_row = page.locator('tr').filter(has_text=order['number'])
        need(table_row.count() == 1, 'P59_EXACT_ORDER_ROW')
        with page.expect_response(endpoint('/admin2/api/dash-shop', 'GET', 'order'), timeout=20000) as opened:
            table_row.click()
        value = response_json(opened.value)
        need(opened.value.status == 200 and value.get('id') == order['number'] and value.get('status') == 'new', 'P59_NATIVE_ORDER_STATUS')
        heading = page.locator('.vds-rec__top h2')
        heading.wait_for(state='visible')
        need(heading.inner_text().strip() == 'Заказ ' + order['number'], 'P59_ORDER_HEADING')
        need('ждёт подтверждения' in page.locator('.vds-rec__top').inner_text().lower(), 'P59_ORDER_STATUS_DOM')
        need('при получении' in page.locator('.vds-rec__meta').inner_text().lower(), 'P59_COD_DOM')
        need(order.get('p55_visible') is True, 'P55_VISIBLE_PROOF_REQUIRED')
        passed(row, number=order['number'], p55_status='new', p59_status='new', payment='on_receipt',
               native_row_opened=True, matching_native_dom=True,
               safe_dom_assertion_sha256=hashlib.sha256((order['number'] + '|new|P59_NATIVE_CARD').encode()).hexdigest())
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P59_LINKED_ORDER_UI_BLOCKED',
                'Resolve exact native P59 route/card dependency and repeat only the affected UI read; do not substitute a direct-handler request.', error)


def run(frame, report):
    from playwright.sync_api import sync_playwright
    need(sys.platform == 'win32' and frame.get('event') == 'READY' and frame.get('host') == HOST
         and type(frame.get('port')) is int and 1024 <= frame['port'] <= 65535
         and re.fullmatch(r'[A-Za-z0-9+/]{43}=', frame.get('spki', ''))
         and re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.invalid', frame.get('customerLogin', ''))
         and re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.invalid', frame.get('staffLogin', ''))
         and frame['customerLogin'] != frame['staffLogin']
         and isinstance(frame.get('staffPassword'), str) and 12 <= len(frame['staffPassword']) <= 72
         and re.fullmatch(r'/market/p/\d+/\?v=32055', frame.get('productPath', '')), 'BROWSER_READY_SCOPE')
    report['playwright_version'] = importlib.metadata.version('playwright')
    tunnel = Tunnel(frame['port'])
    worker = threading.Thread(target=tunnel.serve_forever, daemon=True)
    worker.start()
    browser = customer = staff = None
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome', headless=True,
                proxy={'server': f'http://127.0.0.1:{tunnel.server_address[1]}', 'bypass': '<-loopback>'},
                args=['--disable-background-networking', '--disable-component-update', '--disable-quic',
                      '--disable-domain-reliability', '--disable-sync', '--no-first-run', '--no-default-browser-check',
                      '--dns-prefetch-disable', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
                      '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
                      '--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication',
                      '--ignore-certificate-errors-spki-list=' + frame['spki']], timeout=20000)
            report['chrome_version'] = browser.version
            contexts = []
            for actor in ('customer', 'staff'):
                context = browser.new_context(service_workers='block', accept_downloads=False,
                                              viewport={'width': 1280, 'height': 900}, locale='ru-RU')
                need(context.cookies() == [], 'CONTEXT_NOT_EMPTY')
                context.set_default_timeout(12000)
                def guard(route, actor=actor):
                    parsed = urlsplit(route.request.url)
                    if parsed.scheme == 'https' and parsed.hostname == HOST and parsed.port in (None, 443):
                        route.continue_()
                    else:
                        report['external_page_requests_blocked'][actor] += 1
                        route.abort('blockedbyclient')
                context.route('**/*', guard)
                contexts.append(context)
            customer, staff = contexts
            need(customer is not staff, 'CONTEXTS_NOT_DISTINCT')
            report['separate_fresh_browser_contexts'] = True
            cp, sp = customer.new_page(), staff.new_page()
            page_observer(cp, 'customer', report)
            page_observer(sp, 'staff', report)
            customer_ok = customer_login(cp, frame, report)
            order = customer_order(cp, frame, report, customer_ok)
            # A blocked P55 UI order never prevents the independent staff login.
            staff_ok = staff_login(sp, frame, report)
            staff_order(sp, report, staff_ok, order)
            report['customer_native_login'] = 'PASS' if customer_ok else 'BLOCKED'
            report['staff_native_login'] = 'PASS' if staff_ok else 'BLOCKED'
            report['order'] = order
            report['status'] = 'PASS' if all(row['status'] == 'PASS' for row in report['steps']) else 'BLOCKED'
            report['phase'] = 'COMPLETE'
            customer.close(); staff.close(); browser.close()
            customer = staff = browser = None
    finally:
        for item in (customer, staff, browser):
            if item is not None:
                try: item.close()
                except Exception: pass
        tunnel.shutdown(); tunnel.server_close(); worker.join(timeout=3)
        report['closed_browser_transport'] = {'kind': 'CONNECT_PROXY_TO_FIXED_OWNED_IPV4_LOOPBACK',
            'accepted_connects': tunnel.accepted, 'denied_connects': tunnel.denied,
            'forwarded_nonloopback': tunnel.forwarded_nonloopback, 'synthetic_origin_only': True,
            'private_tls_spki_pinned': True, 'service_workers_blocked': True,
            'os_kernel_browser_egress_filter_claimed': False}


def main():
    report = {'schema': 'viksale.qa746.browser-flow/v1', 'status': 'BLOCKED', 'phase': 'READY',
              'started_at_utc': now(), 'environment': 'OWNED_WINDOWS_CHROME_TO_FRESH_WSL_LOOPBACK',
              'steps': [], 'http_observations': [], 'http_observations_truncated': False,
              'observer_shape_rejections': 0, 'browser_script_error_counts': {'customer': 0, 'staff': 0},
              'external_page_requests_blocked': {'customer': 0, 'staff': 0},
              'otp_password_cookie_or_session_values_exported': False, 'seeded_sessions': False,
              'direct_api_test_bypass': False, 'native_dispatch_modified': False, 'timeweb_requests': 0,
              'real_payment_requests': 0, 'prior_concurrency_or_board_suite_repeated': False}
    frame = None
    try:
        frame = ipc_read()
        run(frame, report)
    except Exception as error:
        report['reason'] = str(error) if isinstance(error, Stop) else 'BROWSER_RUNTIME_BLOCKED'
        report['exception_class'] = type(error).__name__
        report['minimum_next_step'] = 'Provide the exact missing owned-browser/runtime dependency or repair the failed safe READY/preflight contract; do not use external sites.'
    finally:
        frame = None
        expected = [
            'CUSTOMER_NATIVE_LOGIN_FORM', 'CUSTOMER_CLOSED_MAIL_PRECONDITION',
            'CUSTOMER_NATIVE_CODE_SEND', 'CUSTOMER_NATIVE_CODE_CHECK_AND_SESSION',
            'P55_NATIVE_STOREFRONT_AFTER_LOGIN', 'P55_NATIVE_PRODUCT_ADD_TO_CART',
            'P55_NATIVE_CART_AND_QUOTE', 'P55_NATIVE_COD_CHECKOUT', 'P55_NATIVE_CHECKOUT_CONFIRMATION', 'P55_NATIVE_ORDER_VISIBLE',
            'STAFF_NATIVE_LOGIN_FORM', 'STAFF_CLOSED_MAIL_PRECONDITION',
            'STAFF_NATIVE_PASSWORD_AND_CODE_SEND', 'STAFF_NATIVE_CODE_CHECK_AND_SESSION',
            'P59_NATIVE_SHOP_SCREEN', 'P55_P59_SAME_ORDER_NUMBER_AND_STATUS']
        present = {row['step'] for row in report['steps']}
        for name in expected:
            if name not in present:
                report['steps'].append({'step': name, 'status': 'BLOCKED', 'attempted': False,
                    'reason': 'UPSTREAM_DEPENDENCY_NOT_SATISFIED',
                    'minimum_next_step': 'Resolve the first preceding failed step in this actor chain; preserve independent actor results and do not bypass native UI/auth.',
                    'finished_at_utc': now()})
        order_index = {name: index for index, name in enumerate(expected)}
        report['steps'].sort(key=lambda row: order_index[row['step']])
        report['step_counts'] = {'PASS': sum(row['status'] == 'PASS' for row in report['steps']),
                               'BLOCKED': sum(row['status'] == 'BLOCKED' for row in report['steps'])}
        report['finished_at_utc'] = now()
        emit({'event': 'BROWSER_STOPPED', 'report': report})
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
