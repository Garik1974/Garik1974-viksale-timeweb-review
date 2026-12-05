"""QA747: pinned candidate, native P55/P59 logins, one COD order.

This child is launched only by the owned Windows/WSL coordinator. READY, synthetic
credentials and the two native-app OTPs use anonymous process pipes and memory.
Only the final bounded safe report may be persisted. Application sources and
native business logic are unchanged; the separately pinned dispatcher is used.
No session storage/cookie injection or API bypass. Safe readiness diagnostics only.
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
import time
from urllib.parse import parse_qs, urlsplit

HOST = 'qa746-shop.example.test'
ORIGIN = 'https://' + HOST
CUSTOMER_LOGIN = '/login?back=/market/'
STAFF_LOGIN = '/admin2/login.php?back=/admin2/?s=shop_orders'
STAFF_HOME = '/admin2/?s=shop_orders'
ORDER_PATTERN = r'VS-\d{6}-\d{5}'
CONTINUATION_ONLY = True
P59_STYLESHEET_PATHS = ['/admin2/assets/vs-dash.min.css', '/admin2/assets/vs-dash-acc.css', '/admin2/assets/vs-dash-receipts.css', '/admin2/assets/vs-dash-rates-expiry.css', '/admin2/assets/vs-dash-anim.min.css', '/admin2/assets/vs-dash-kit.min.css', '/admin2/assets/vs-dash-vip.min.css', '/admin2/assets/vs-dash-docs.min.css', '/admin2/assets/vs-dash-shop.min.css', '/admin2/assets/vs-dash-shopmoney.css', '/css/vs-suggest.min.css', '/css/vs-pick.min.css', '/css/vs-catpick.min.css', '/admin2/assets/vs-dash-dicts.min.css', '/admin2/assets/vs-dash-business.min.css', '/admin2/assets/vs-dash-suggest.min.css', '/admin2/assets/vs-dash-citysuggest.min.css', '/css/vs-travel.min.css']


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
    request_queue_size = 128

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
    allowed = {'password', 'code', 'resend', 'orders', 'order', 'today', 'badges', 'team', 'access'}
    return path, action[0] if len(action) == 1 and action[0] in allowed else None


def page_observer(page, actor, report):
    observer_start = time.monotonic()
    observed_paths = {'/market/', '/js/vs-lk-core.min.js', '/js/vs-shop.min.js',
                      '/api/v7/auth/enter/check', '/api/v7/shop/me'}
    def lifecycle(event, request=None):
        try:
            path, _ = safe_path(request.url if request is not None else page.url)
            if request is not None and path not in observed_paths and not (event == 'requestfailed' and request.resource_type == 'stylesheet'):
                return
            if len(report['readiness_lifecycle']) >= 100:
                report['readiness_lifecycle_truncated'] = True
                return
            item = {'actor': actor, 'event': event, 'path': path, 'at_utc': now(),
                    'elapsed_ms': round((time.monotonic() - observer_start) * 1000, 3),
                    'phase': report['phase']}
            if request is not None:
                item['method'] = request.method
                item['resource_type'] = request.resource_type
                if event == 'requestfailed':
                    failure = request.failure
                    item['failure_category'] = failure if isinstance(failure, str) and re.fullmatch(r'net::ERR_[A-Z0-9_]{1,60}', failure) else 'UNCLASSIFIED_REQUEST_FAILURE'
            report['readiness_lifecycle'].append(item)
        except Exception:
            report['observer_shape_rejections'] += 1
    def observe(response):
        try:
            parsed = urlsplit(response.url)
            if parsed.hostname != HOST:
                return
            path, action = safe_path(response.url)
            if len(report['http_observations']) >= 240:
                report['http_observations_truncated'] = True
                return
            report['http_observations'].append({'actor': actor, 'method': response.request.method,
                'path': path, 'action': action, 'http': response.status,
                'resource_type': response.request.resource_type})
        except Exception:
            report['observer_shape_rejections'] += 1
    page.on('response', observe)
    page.on('request', lambda request: lifecycle('request', request))
    page.on('requestfinished', lambda request: lifecycle('requestfinished', request))
    page.on('requestfailed', lambda request: lifecycle('requestfailed', request))
    page.on('domcontentloaded', lambda: lifecycle('domcontentloaded'))
    page.on('load', lambda: lifecycle('load'))
    def script_error(error):
        report['browser_script_error_counts'][actor] += 1
        if len(report['script_error_diagnostics']) >= 12:
            return
        name = getattr(error, 'name', '')
        message = getattr(error, 'message', '')
        stack = getattr(error, 'stack', '')
        item = {'actor': actor, 'at_utc': now(), 'phase': report['phase'],
                'name': name if name in {'Error', 'TypeError', 'ReferenceError', 'RangeError', 'SyntaxError', 'EvalError', 'URIError'} else 'UNCLASSIFIED_ERROR',
                'category': 'UNCLASSIFIED', 'native_symbol': None, 'property': None, 'frames': []}
        functions = {'paintCo', 'groupHtml', 'quote', 'vCart', 'vDone', 'boot', 'render', 'frame',
                     'a', 'link', 'rub', 'pid', 'jget', 'dayTxt', 'skelRows', 'E', 'I', 'IC',
                     'V.num', 'V.q', 'V.pl', 'V.rub', 'V.esc', 'V.date', 'V.safeImg'}
        missing = re.search(r'([A-Za-z_$][A-Za-z0-9_$.]{0,40}) is (?:not defined|not a function)', message)
        if missing:
            item['category'] = 'MISSING_SYMBOL' if 'not defined' in message else 'NOT_A_FUNCTION'
            item['native_symbol'] = missing.group(1) if missing.group(1) in functions else 'UNLISTED_NATIVE_SYMBOL'
        elif 'Cannot set properties of null' in message:
            item['category'] = 'NULL_PROPERTY_SET'
        elif 'Cannot read properties of null' in message:
            item['category'] = 'NULL_PROPERTY_READ'
        elif 'Cannot read properties of undefined' in message:
            item['category'] = 'UNDEFINED_PROPERTY_READ'
        prop = re.search(r"\((?:reading|setting) '([A-Za-z_][A-Za-z0-9_]{0,30})'\)", message)
        if prop:
            item['property'] = prop.group(1) if prop.group(1) in {'innerHTML','textContent','groups','q','co','items','sel','map','some','every','style','setAttribute','receiver','length','price','qty','code','name','stock','on','number','date'} else 'UNLISTED_PROPERTY'
        for path, line, column in re.findall(re.escape(ORIGIN) + r'(/(?:js|admin2/assets|assets/auth-original)/[A-Za-z0-9_.-]+)(?:\?[^\s():]*)?:(\d{1,6}):(\d{1,7})', stack)[:6]:
            item['frames'].append({'path': path, 'line': int(line), 'column': int(column)})
        report['script_error_diagnostics'].append(item)
        # No message, stack, DOM string, query, contact or raw URL is exported.
    def console_error(message):
        if message.type != 'error' or len(report['console_error_categories']) >= 20:
            return
        text = message.text
        category = ('CSS_MIME_REJECTION' if ('style' in text.lower() and 'mime' in text.lower())
                    else 'CSP_REJECTION' if ('Content Security Policy' in text or 'content security policy' in text.lower())
                    else 'CSS_PARSE_ERROR' if 'css' in text.lower() and ('parse' in text.lower() or 'syntax' in text.lower())
                    else None)
        if category:
            report['console_error_categories'].append({'actor': actor, 'at_utc': now(), 'phase': report['phase'], 'category': category})
    page.on('pageerror', script_error)
    page.on('console', console_error)


def readiness_snapshot(page, report, checkpoint):
    item = {'checkpoint': checkpoint, 'at_utc': now()}
    try:
        item['path'] = safe_path(page.url)[0]
        item['facts'] = page.evaluate('''() => {
          const root = document.getElementById('vss');
          const count = p => Array.from(document.scripts).filter(s => {
            try { return new URL(s.src).pathname === p; } catch (_) { return false; }
          }).length;
          const done = p => performance.getEntriesByType('resource').filter(e => {
            try { return new URL(e.name).pathname === p && e.responseEnd > 0; } catch (_) { return false; }
          }).length;
          return {ready_state:document.readyState, VSL_present:!!window.VSL,
            VSS_present:!!window.VSS, root_present:!!root, main_present:!!document.getElementById('vssMain'),
            core_script_elements:count('/js/vs-lk-core.min.js'), shop_script_elements:count('/js/vs-shop.min.js'),
            core_resource_completions:done('/js/vs-lk-core.min.js'), shop_resource_completions:done('/js/vs-shop.min.js')};
        }''')
    except Exception as error:
        item['observation_status'] = 'BLOCKED'
        item['exception_class'] = type(error).__name__
    report['readiness_snapshots'].append(item)
    return item


def native_dom_diagnostic(page, report, actor, checkpoint):
    item = {'actor': actor, 'checkpoint': checkpoint, 'at_utc': now()}
    try:
        item['path'] = safe_path(page.url)[0]
        item['facts'] = page.evaluate(r'''() => {
          const own = h => {try {const u=new URL(h,location.href);return u.origin===location.origin&&/^\/[A-Za-z0-9_./-]*$/.test(u.pathname)?u:null;}catch(_){return null;}};
          const version = u => {const v=u.searchParams.get('v');return v&&/^[0-9.-]{1,20}$/.test(v)?v:null;};
          const media = m => /^[A-Za-z0-9 :().,/_-]{0,100}$/.test(m)?m:'UNCLASSIFIED_MEDIA';
          const classes = e => Object.fromEntries(['vd','vds','vsl','vss','shop'].map(k=>[k,!!e&&e.classList.contains(k)]));
          const visible = e => {const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden';};
          const root=document.querySelector('#vss,[data-vd-root]'), main=document.getElementById('vssMain');
          const buttons=Array.from(document.querySelectorAll('#vss [data-act="order"]'));
          const links=Array.from(document.querySelectorAll('link[rel="stylesheet"]')).map(e=>{const u=own(e.href);return u?{path:u.pathname,version:version(u),disabled:!!e.disabled,media:media(e.media||''),sheet_present:!!e.sheet}:null;}).filter(Boolean).slice(0,40);
          const sheets=Array.from(document.styleSheets).map(e=>{const u=e.href?own(e.href):null;let n=null,err=null;try{n=e.cssRules.length;}catch(x){err=x.name==='SecurityError'?'SecurityError':'CSSOM_READ_ERROR';}return {path:u?u.pathname:null,inline:!e.href,disabled:!!e.disabled,rules:n,error:err};}).slice(0,50);
          const timing=performance.getEntriesByType('resource').filter(e=>e.initiatorType==='link').map(e=>{const u=own(e.name);return u?{path:u.pathname,response_complete:e.responseEnd>0}:null;}).filter(Boolean).slice(0,40);
          const v=window.VSL||{};
          return {ready_state:document.readyState,body_known_classes:classes(document.body),root_known_classes:classes(root),
            main_present:!!main,cart_container_present:!!document.querySelector('#vss [data-co]'),
            order_button_count:buttons.length,visible_order_buttons:buttons.filter(visible).length,
            cart_markup_present:!!document.querySelector('#vss .vss-co'),cart_group_count:document.querySelectorAll('#vss .vss-grp').length,
            summary_markup_present:!!document.querySelector('#vss .vss-sum'),
            VSL_functions:Object.fromEntries(['esc','safeUrl','safeImg','ic','num','rub','pl','date','q'].map(k=>[k,typeof v[k]==='function'])),
            stylesheet_links:links,stylesheets:sheets,stylesheet_resource_timings:timing};
        }''')
    except Exception as error:
        item['status'] = 'BLOCKED'
        item['exception_class'] = type(error).__name__
    report['native_dom_diagnostics'].append(item)


def protected_stylesheet_response(response, report):
    paths = P59_STYLESHEET_PATHS
    result = {'at_utc': now(), 'raw_html_exported': False}
    try:
        raw = response.body()
        need(len(raw) < 2 * 1024 * 1024, 'NATIVE_DOCUMENT_DIAGNOSTIC_BOUND')
        html = raw.decode('utf-8', 'replace')
        result['http'] = response.status
        result['body_bytes'] = len(raw)
        result['expected_stylesheets'] = [{'path': path, 'literal_path_occurrences': html.count(path),
            'link_tag_occurrences': len(re.findall(r'<link\b[^>]{0,800}href\s*=\s*["\x27]' + re.escape(path) + r'(?:[?"\x27])', html, re.I))} for path in paths]
        del raw, html
    except Exception as error:
        result['status'] = 'BLOCKED'
        result['exception_class'] = type(error).__name__
    report['protected_document_stylesheets'] = result


def native_home_ready(page):
    # Native vHome/response paint (source lines 78-79), without a time-based delay.
    page.locator('#vssMain #vssHelloH').wait_for(state='visible', timeout=20000)
    page.wait_for_function("""() => {
      const m=document.getElementById('vssMain'), feed=m&&m.querySelector('[data-feed]');
      return !!m && !!feed && !!feed.querySelector('.vss-grid--home') &&
        !feed.querySelector('.vss-card--sk,.vsl-skel') && !!m.querySelector('#vssHelloH');
    }""", timeout=20000)
    return page.evaluate("""() => ({
      native_home_heading:!!document.querySelector('#vssMain #vssHelloH'),
      native_home_feed_rendered:!!document.querySelector('#vssMain [data-feed] .vss-grid--home'),
      rendered_home_cards:document.querySelectorAll('#vssMain [data-feed] [data-pc]').length,
      rendered_home_categories:document.querySelectorAll('#vssMain [data-cats] a').length,
      skeleton_cards:document.querySelectorAll('#vssMain [data-feed] .vss-card--sk').length
    })""")


def native_staff_style_state(page, wait=True):
    # Native P59 CSP disallows unsafe-eval. Use the already supported read-only
    # page.evaluate path and an explicit deadline, not Playwright's string poller.
    projection = """paths => {
      const root=document.querySelector('[data-vd-root]:not([data-login])');
      const s=root?getComputedStyle(root):null;
      const core=!!root&&root.classList.contains('vd')&&!!s.getPropertyValue('--acc').trim()&&!!s.getPropertyValue('--bg').trim();
      const count=paths.filter(path=>Array.from(document.querySelectorAll('link[rel="stylesheet"]')).some(e=>{
        try {const u=new URL(e.href);return u.origin===location.origin&&u.pathname===path&&!e.disabled&&!!e.sheet&&e.sheet.cssRules.length>0;}catch(_){return false;}
      })).length;
      return {core_style_available:core,expected_stylesheet_count:paths.length,ready_stylesheet_count:count,
        stylesheet_readiness_passed:core&&count===paths.length,approved_green_theme_verified:false,
        design_reference_match_claimed:false};
    }"""
    deadline = time.monotonic() + (8 if wait else 0)
    attempts = 0
    facts = {'core_style_available': None, 'expected_stylesheet_count': len(P59_STYLESHEET_PATHS),
             'ready_stylesheet_count': None, 'stylesheet_readiness_passed': False,
             'approved_green_theme_verified': False, 'design_reference_match_claimed': False}
    while True:
        attempts += 1
        try:
            facts = page.evaluate(projection, P59_STYLESHEET_PATHS)
        except Exception as error:
            message = getattr(error, 'message', '')
            facts['readiness_error'] = ('CSP_EVALUATION_BLOCKED' if 'Content Security Policy' in message
                or 'unsafe-eval' in message else 'READONLY_EVALUATION_ERROR')
            facts['readiness_exception_class'] = type(error).__name__
            break
        if facts['stylesheet_readiness_passed'] or not wait or time.monotonic() >= deadline:
            break
        page.wait_for_timeout(min(100, max(0, (deadline - time.monotonic()) * 1000)))
    facts['bounded_wait_satisfied'] = facts['stylesheet_readiness_passed'] if wait else None
    facts['readiness_deadline_hit'] = bool(wait and not facts['stylesheet_readiness_passed'] and time.monotonic() >= deadline)
    facts['readiness_poll_count'] = attempts
    return facts


def visual_snapshot(page, report, actor, root_selector):
    # No login screenshot or DOM/theme edit. Only native root at two viewports.
    original_viewport = page.viewport_size
    result = {'actor': actor, 'status': 'PASS', 'capture_status': 'PASS',
              'rendering_status': 'PASS', 'captures': [], 'dom_or_theme_modified': False,
              'approved_green_theme_verified': False, 'design_reference_match_claimed': False}
    root = page.locator(root_selector)
    try:
        for label, width, height in [('desktop', 1280, 900), ('mobile', 390, 844)]:
            page.set_viewport_size({'width': width, 'height': height})
            page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
            root.wait_for(state='visible', timeout=5000)
            readiness = native_home_ready(page) if actor == 'P55' else native_staff_style_state(page)
            if actor == 'P59' and not readiness['stylesheet_readiness_passed']:
                result['status'] = result['rendering_status'] = 'BLOCKED'
                result['reason'] = 'NATIVE_PANEL_STYLES_NOT_READY'
            metrics = root.evaluate('''e => {
              const s=getComputedStyle(e), r=e.getBoundingClientRect();
              const b=e.querySelector('.vsl-btn--main,.vd-btn--main,.vds-btn--main,button');
              const bs=b?getComputedStyle(b):null;
              const side=e.querySelector('.vd-side'), active=e.querySelector('.vd-item[aria-current="page"]');
              const ss=side?getComputedStyle(side):null, as=active?getComputedStyle(active):null;
              const theme=document.documentElement.getAttribute('data-theme');
              const dim=document.documentElement.getAttribute('data-vd-dim');
              return {root_visible:r.width>0&&r.height>0, root_width:Math.round(r.width),
                viewport_width:innerWidth, viewport_height:innerHeight,
                document_overflow_px:Math.max(0,document.documentElement.scrollWidth-innerWidth),
                root_background:s.backgroundColor, root_color:s.color,
                primary_button_background:bs?bs.backgroundColor:null,
                primary_button_background_image:bs?bs.backgroundImage:null,
                primary_button_color:bs?bs.color:null,
                native_theme_vars:Object.fromEntries(['--acc','--bg','--s0','--cta','--ok'].map(k=>[k,s.getPropertyValue(k).trim()])),
                side_background:ss?ss.backgroundColor:null,
                active_menu_background:as?as.backgroundColor:null,
                active_menu_color:as?as.color:null,
                html_theme:['light','dark','auto'].includes(theme)?theme:null,
                html_vd_dim:['0','1','true','false'].includes(dim)?dim:null};
            }''')
            bounds = root.bounding_box()
            need(bounds is not None, 'VISUAL_ROOT_BOUNDS')
            x, y = max(0, bounds['x']), max(0, bounds['y'])
            clip = {'x': x, 'y': y, 'width': min(width - x, bounds['width']),
                    'height': min(height - y, bounds['height'])}
            need(clip['width'] > 0 and clip['height'] > 0, 'VISUAL_ROOT_IN_VIEWPORT')
            masks = [page.locator('input,textarea,[contenteditable="true"],a[href^="mailto:"],a[href^="tel:"],footer,.vss-ft,[data-contact],[data-contacts]'),
                     page.get_by_text(re.compile(r'[A-Za-z0-9._+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}|\+\d[\d ()\-]{8,}'))]
            filename = actor + '-' + label + '.png'
            target = Path.cwd() / filename
            page.screenshot(path=str(target), full_page=False, clip=clip, mask=masks, timeout=10000)
            raw = target.read_bytes()
            result['captures'].append({'file': filename, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                                       'at_utc': now(), 'viewport': label, 'metrics': metrics, 'native_readiness': readiness,
                                       'contact_inputs_footer_and_address_text_masked': True})
    except Exception as error:
        result['status'] = 'BLOCKED'
        result['capture_status'] = 'BLOCKED'
        result['reason'] = str(error) if isinstance(error, Stop) else 'NATIVE_VISUAL_CAPTURE_BLOCKED'
        result['exception_class'] = type(error).__name__
    finally:
        if original_viewport:
            page.set_viewport_size(original_viewport)
    report['visual_checks'].append(result)


def assert_quote_contract(value, frame):
    groups, totals = value.get('groups'), value.get('totals')
    need(isinstance(groups, list) and len(groups) == 1 and isinstance(totals, dict), 'P55_QUOTE_GROUP_TOTAL_SHAPE')
    group = groups[0]
    selected = [item for item in group.get('items', []) if item.get('on') is True]
    need(len(selected) == 1 and selected[0].get('pid') == frame['productId'] and selected[0].get('qty') == 1,
         'P55_QUOTE_SYNTHETIC_ITEM')
    need(totals.get('n') == 1 and all(type(totals.get(key)) in (int, float) and totals[key] >= 0
         for key in ('items_full', 'disc', 'promo', 'delivery', 'total')), 'P55_QUOTE_NUMERIC_TOTALS')
    need(type(group.get('total')) in (int, float) and group['total'] == totals['total'], 'P55_QUOTE_GROUP_TOTAL')
    need(re.fullmatch(r'[0-9a-f]{16}', value.get('quote_id', '')) is not None, 'P55_QUOTE_ID_SHAPE')
    need(not any(key.startswith('_') for key in value) and not any(key.startswith('_') for key in group), 'P55_QUOTE_PRIVATE_FIELDS')
    need(any(option.get('code') == 'on_receipt' and not option.get('soon') for option in group.get('pay_opts', [])), 'P55_QUOTE_COD_OPTION')
    need(value.get('stage') == 2, 'P55_QUOTE_STAGE_TWO')
    return {'groups': 1, 'selected_synthetic_pid': selected[0]['pid'], 'selected_quantity': 1,
            'totals': {key: totals[key] for key in ('n', 'items_full', 'disc', 'promo', 'delivery', 'total')},
            'quote_id_shape_valid': True, 'private_service_fields_absent': True, 'cod_available': True, 'stage': 2}


def bound_report(report):
    # Parent private-pipe frame cap stays 65536. Truncation is explicit.
    bound = {'max_serialized_report_bytes': 60000, 'removed_successful_static_http_rows': 0,
             'removed_other_http_rows': 0, 'removed_lifecycle_rows': 0}
    report['output_bound'] = bound
    def size():
        return len(json.dumps(report, separators=(',', ':'), ensure_ascii=True).encode())
    protected = {'/js/vs-lk-core.min.js', '/js/vs-shop.min.js'}
    while size() > 59500 and report['http_observations']:
        rows = report['http_observations']
        index = next((i for i, item in enumerate(rows) if item['http'] == 200
                      and item['resource_type'] in ('script', 'stylesheet', 'font', 'image')
                      and item['path'] not in protected), None)
        if index is None:
            index = len(rows) - 1
            bound['removed_other_http_rows'] += 1
        else:
            bound['removed_successful_static_http_rows'] += 1
        rows.pop(index)
        report['http_observations_truncated'] = True
    while size() > 59500 and report['readiness_lifecycle']:
        report['readiness_lifecycle'].pop()
        report['readiness_lifecycle_truncated'] = True
        bound['removed_lifecycle_rows'] += 1
    bound['serialized_report_bytes'] = size()
    need(size() < 60000, 'SAFE_REPORT_BOUND')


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
        readiness_snapshot(page, report, 'before_customer_native_code_check')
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
            readiness_snapshot(page, report, 'native_check_http200_before_storefront_read')
        page.wait_for_url(ORIGIN + '/market/', timeout=20000)
        value = response_json(identity.value)
        need(identity.value.status == 200 and value.get('me', {}).get('auth') is True, 'CUSTOMER_NATIVE_SESSION_NOT_AUTHENTICATED')
        readiness_snapshot(page, report, 'native_storefront_me_authenticated')
        passed(row, http=200, native_code_autosubmit=True, native_redirect='/market/',
               storefront_me_http=200, native_authenticated_session=True, seeded_session=False)
        return True
    except Exception as error:
        readiness_snapshot(page, report, 'customer_native_code_check_or_readiness_stop')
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
        readiness_snapshot(page, report, 'native_storefront_root_visible')
        home = native_home_ready(page)
        passed(row, route='/market/', native_shop_root=True, native_home=home)
        visual_snapshot(page, report, 'P55', '#vss[data-api="/api/v7/shop/"]')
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
        canonical_product_url = page.url
        canonical_product = urlsplit(canonical_product_url)
        product_route = re.fullmatch(r'/market/p/(?:[a-z0-9-]*-)?([0-9]{1,12})/', canonical_product.path)
        need(canonical_product.scheme == 'https' and canonical_product.hostname == HOST
             and canonical_product.port in (None, 443) and canonical_product.username is None
             and canonical_product.password is None and product_route is not None
             and int(product_route.group(1)) == product and not canonical_product.fragment
             and parse_qs(canonical_product.query) in ({}, {'v': ['32055']}), 'P55_CANONICAL_PRODUCT_ROUTE')
        # Native detail page uses toCart; add/data-id belongs to catalog cards.
        add = page.locator('#vss [data-act="toCart"]')
        add.wait_for(state='visible', timeout=20000)
        with page.expect_response(endpoint('/api/v7/shop/cart-set', 'POST'), timeout=20000) as added:
            add.click()
        value = response_json(added.value)
        need(added.value.status == 200 and value.get('qty') == 1, 'P55_NATIVE_CART_SET_CONTRACT')
        # Native setQty resolves after refreshCart; ACT.toCart then paintProd.
        # A cart-set response alone is not the native product UI completion.
        product_cart = page.locator('#vss .vss-buy__acts[data-pc="32055"] a[data-nav][href="/market/cart/"]')
        product_cart.wait_for(state='visible', timeout=20000)
        page.wait_for_function('''() => {
          const box=document.querySelector('#vss .vss-buy__acts[data-pc="32055"]');
          const step=box&&box.querySelector('[data-step="32055"] span');
          const link=box&&box.querySelector('a[data-nav][href="/market/cart/"]');
          return !!box&&!!step&&step.textContent.trim()==='1 шт'&&!!link&&!box.querySelector('[data-act="toCart"]');
        }''', timeout=20000)
        need(page.url == canonical_product_url, 'P55_PRODUCT_ROUTE_BEFORE_CART')
        passed(row, http=200, synthetic_product_id=product, added_quantity=1,
               ordinary_native_button=True, native_product_feedback_ready=True,
               native_product_cart_link_visible=True, native_quantity_one_visible=True,
               native_toCart_replaced=True, canonical_product_route=canonical_product.path)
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
        quote_facts = assert_quote_contract(response_json(quoted.value), frame)
        # Record the calculation independently before waiting for its native UI.
        row['observed_public_quote_contract'] = quote_facts
        page.locator('[data-act="order"]').wait_for(state='visible')
        native_dom_diagnostic(page, report, 'customer', 'cart_quote_native_controls_visible')
        passed(row, native_spa_cart_link_clicked=True, native_browser_route='/market/cart/',
               quote_http=200, native_checkout_controls=True, public_quote_contract=quote_facts)
    except Exception as error:
        native_dom_diagnostic(page, report, 'customer', 'cart_quote_native_controls_stop')
        blocked(row, str(error) if isinstance(error, Stop) else 'P55_NATIVE_CART_UI_BLOCKED',
                'Inspect the first measured native cart DOM/callback stop after UI readiness; preserve quote evidence and unchanged native source.', error)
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
        page.locator('#vssRn').fill('QA747 Buyer')
        page.locator('input[data-chg="agree"]').check()
        with page.expect_response(endpoint('/api/v7/shop/checkout', 'POST'), timeout=25000) as checkout:
            page.locator('[data-act="order"]').click()
            report['cod_checkout_executed'] = True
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
        protected_stylesheet_response(dashboard.value, report)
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
        native_dom_diagnostic(page, report, 'staff', 'native_orders_stylesheet_state')
        visual_snapshot(page, report, 'P59', '[data-vd-root]:not([data-login])')
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P59_NATIVE_SCREEN_NOT_RENDERED',
                'Resolve the exact P59 native screen/asset/read dependency; preserve the real staff login result separately.', error)
        return
    row = begin(report, 'P55_P59_SAME_ORDER_NUMBER_AND_STATUS')
    if order is None:
        blocked(row, 'P55_NATIVE_UI_ORDER_NOT_CREATED', 'Repair and separately pin the failed P55 native UI dependency, then repeat only the affected linked scenario; no synthetic precreated order substitutes for it.')
        return
    try:
        report['same_order_acceptance_attempted'] = True
        table_row = page.locator('tr').filter(has_text=order['number'])
        need(table_row.count() == 1, 'P59_EXACT_ORDER_ROW')
        with page.expect_response(endpoint('/admin2/api/dash-shop', 'GET', 'order'), timeout=20000) as opened:
            table_row.click()
        value = response_json(opened.value)
        need(opened.value.status == 200 and value.get('id') == order['number'] and value.get('status') == 'new', 'P59_NATIVE_ORDER_STATUS')
        heading = page.locator('.vds-rec__top h2')
        heading.wait_for(state='visible')
        need(heading.inner_text().strip() == 'Заказ ' + order['number'], 'P59_ORDER_HEADING')
        need('ждёт подтверждения' in page.locator('.vds-rec__top:not(.vds-noprint)').inner_text().lower(), 'P59_ORDER_STATUS_DOM')
        need('при получении' in page.locator('.vds-rec__meta').inner_text().lower(), 'P59_COD_DOM')
        need(order.get('p55_visible') is True, 'P55_VISIBLE_PROOF_REQUIRED')
        report['same_order_acceptance_executed'] = True
        passed(row, number=order['number'], p55_status='new', p59_status='new', payment='on_receipt',
               native_row_opened=True, matching_native_dom=True,
               safe_dom_assertion_sha256=hashlib.sha256((order['number'] + '|new|P59_NATIVE_CARD').encode()).hexdigest())
    except Exception as error:
        blocked(row, str(error) if isinstance(error, Stop) else 'P59_LINKED_ORDER_UI_BLOCKED',
                'Resolve exact native P59 route/card dependency and repeat only the affected UI read; do not substitute a direct-handler request.', error)


def run(frame, report):
    from playwright.sync_api import sync_playwright
    need(CONTINUATION_ONLY is True, 'CONTINUATION_SCOPE_MUST_BE_FIXED')
    need(sys.platform == 'win32' and frame.get('event') == 'READY' and frame.get('host') == HOST
         and type(frame.get('port')) is int and 1024 <= frame['port'] <= 65535
         and re.fullmatch(r'[A-Za-z0-9+/]{43}=', frame.get('spki', ''))
         and re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.invalid', frame.get('customerLogin', ''))
         and re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.invalid', frame.get('staffLogin', ''))
         and frame['customerLogin'] != frame['staffLogin']
         and isinstance(frame.get('staffPassword'), str) and 12 <= len(frame['staffPassword']) <= 72
         and re.fullmatch(r'/market/p/\d+/\?v=32055', frame.get('productPath', '')), 'BROWSER_READY_SCOPE')
    need(re.fullmatch(r'[0-9a-f]{64}', frame.get('candidate_sha256', '')) is not None, 'COMPLETE_CANDIDATE_PIN_REQUIRED')
    report['candidate_sha256'] = frame['candidate_sha256']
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
    report = {'schema': 'viksale.qa747.browser-flow/v1', 'status': 'BLOCKED', 'phase': 'READY',
              'run_scope': 'SAME_CANDIDATE_COD_ORDER_CONTINUATION_WITH_NATIVE_UI_READINESS',
              'previous_001_and_002_preserved': True, 'previous_qa_suites_repeated': False,
              'native_fast_navigation_race_repaired': False, 'previous_today_summary_repeated': False,
              'cod_checkout_executed': False, 'same_order_acceptance_attempted': False, 'same_order_acceptance_executed': False,
              'started_at_utc': now(), 'environment': 'OWNED_WINDOWS_CHROME_TO_FRESH_WSL_LOOPBACK',
              'steps': [], 'http_observations': [], 'http_observations_truncated': False,
              'observer_shape_rejections': 0, 'browser_script_error_counts': {'customer': 0, 'staff': 0},
              'readiness_lifecycle': [], 'readiness_lifecycle_truncated': False, 'readiness_snapshots': [],
              'script_error_diagnostics': [], 'console_error_categories': [], 'native_dom_diagnostics': [],
              'visual_checks': [],
              'external_page_requests_blocked': {'customer': 0, 'staff': 0},
              'otp_password_cookie_or_session_values_exported': False, 'seeded_sessions': False,
              'direct_api_test_bypass': False, 'native_dispatch_modified': True,
              'candidate_dispatcher_sha256': 'e31998e08d799a77be2d2a50d7c44435542455c0ab85c36b9cbba571e5ec9bdc',
              'native_application_javascript_modified': False, 'timeweb_requests': 0,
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
            'P55_NATIVE_CART_AND_QUOTE', 'P55_NATIVE_COD_CHECKOUT',
            'P55_NATIVE_CHECKOUT_CONFIRMATION', 'P55_NATIVE_ORDER_VISIBLE',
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
        bound_report(report)
        emit({'event': 'BROWSER_STOPPED', 'report': report})
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
