"""QA74-10 guest favicon probe. Python stdlib; existing QA748 W3C Browser.

No login, OTP, role/policy change, application edit or root favicon alias.
During this function this probe is the sole performance-log consumer. Raw
HTML/network bodies stay in memory; the written receipt contains projections.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit

ORIGIN = 'https://qa746-shop.example.test'
PAGE_PATH = '/market/'
ICON_PATH = '/assets/img/favicon/favicon.ico'
ICON_BYTES = 7522
ICON_SHA256 = 'f9a081176f7c245f16c6ac63ff03251200c8d2417908968c0bb976018d901684'
CANDIDATE_SHA256 = 'b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71'
ICON_MIMES = frozenset(('image/vnd.microsoft.icon', 'image/x-icon'))
NET_ERRORS = ('ERR_PROXY_CONNECTION_FAILED', 'ERR_TUNNEL_CONNECTION_FAILED',
              'ERR_CONNECTION_CLOSED', 'ERR_CONNECTION_RESET', 'ERR_CONNECTION_REFUSED',
              'ERR_TIMED_OUT', 'ERR_NAME_NOT_RESOLVED', 'ERR_CERT_AUTHORITY_INVALID',
              'ERR_CERT_COMMON_NAME_INVALID', 'ERR_SSL_PROTOCOL_ERROR',
              'ERR_NETWORK_CHANGED', 'ERR_INTERNET_DISCONNECTED', 'ERR_ABORTED')
INITIATORS = frozenset(('parser', 'script', 'other', 'preload', 'preflight', 'signedExchange'))
RESOURCE_TYPES = frozenset(('Document', 'Image', 'Other', 'Fetch', 'XHR'))


class ProbeStop(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def need(condition, code):
    if not condition:
        raise ProbeStop(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def mime(value):
    value = value if isinstance(value, str) else ''
    return value.split(';', 1)[0].strip().lower()


def content_type(headers):
    value = next((v for k, v in (headers or {}).items() if k.lower() == 'content-type'), None)
    if value is None:
        return None
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9/;= ._+-]{1,120}', value) else 'UNEXPECTED_CONTENT_TYPE'


def local_path(url):
    try:
        u = urlsplit(url)
        if u.scheme != 'https' or u.netloc != 'qa746-shop.example.test' or u.query or u.fragment:
            return None
        return u.path if u.path in (PAGE_PATH, ICON_PATH, '/favicon.ico') else None
    except (ValueError, TypeError):
        return None


class HeadIcons(HTMLParser):
    """Project only native head icon links; never preserve HTML or other attrs."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.links = []
        self.base_present = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'head':
            self.in_head = True
        if not self.in_head:
            return
        if tag.lower() == 'base':
            self.base_present = True
        a = dict(attrs)
        if tag.lower() == 'link' and 'icon' in (a.get('rel') or '').lower().split():
            href = a.get('href') or ''
            absolute = urljoin(ORIGIN + PAGE_PATH, href)
            canonical = local_path(absolute) == ICON_PATH
            self.links.append({'canonical': canonical,
                               'href': href if canonical and href in (ICON_PATH, ORIGIN + ICON_PATH) else 'UNEXPECTED',
                               'resolved_path': ICON_PATH if canonical else 'UNEXPECTED',
                               'sizes': a.get('sizes') if a.get('sizes') == '48x48' else 'UNEXPECTED'})

    def handle_endtag(self, tag):
        if tag.lower() == 'head':
            self.in_head = False


DOM_LINK = r'''
const origin=arguments[0], page=arguments[1], icon=arguments[2];
const links=Array.from(document.querySelectorAll('head link[rel]'))
  .filter(e=>e.rel.toLowerCase().split(/\s+/).includes('icon'));
return {ready:document.readyState,origin_matches:location.origin===origin,
 path_matches:location.pathname===page,query_empty:!location.search,fragment_empty:!location.hash,
 native_root:!!document.querySelector('#vss[data-api="/api/v7/shop/"]'),
 icon_link_count:links.length,links:links.slice(0,8).map(e=>{
  let u;try{u=new URL(e.href);}catch{return {canonical:false};}
  const canonical=u.origin===origin&&u.pathname===icon&&!u.search&&!u.hash;
  const raw=e.getAttribute('href')||'';
  return {canonical,href:canonical&&[icon,origin+icon].includes(raw)?raw:'UNEXPECTED',
   resolved_path:canonical?icon:'UNEXPECTED',sizes:e.getAttribute('sizes')==='48x48'?'48x48':'UNEXPECTED'};
 })};
'''

FETCH_EXACT_ICON = r'''
const origin=arguments[0],page=arguments[1],icon=arguments[2],limit=arguments[3];
const done=arguments[arguments.length-1];
if(location.origin!==origin||location.pathname!==page||location.search||location.hash){done({error:'DOCUMENT_CHANGED'});return;}
const icons=Array.from(document.querySelectorAll('head link[rel]'))
 .filter(e=>e.rel.toLowerCase().split(/\s+/).includes('icon'));
if(icons.length!==1||icons[0].href!==origin+icon){done({error:'ICON_LINK_CHANGED'});return;}
// Diagnostic request of the real native link; no new DOM node or link mutation.
fetch(icons[0].href,{method:'GET',mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error'})
 .then(async r=>{
  const raw=await r.arrayBuffer();
  if(raw.byteLength>limit){done({error:'BODY_BOUND',status:r.status});return;}
  const d=await crypto.subtle.digest('SHA-256',raw);
  const digest=Array.from(new Uint8Array(d),x=>x.toString(16).padStart(2,'0')).join('');
  const ct=r.headers.get('content-type');
  done({status:r.status,url_matches:r.url===origin+icon,redirected:r.redirected,
   content_type:ct&&/^[A-Za-z0-9/;= ._+-]{1,120}$/.test(ct)?ct:null,
   body_bytes:raw.byteLength,body_sha256:digest});
 }).catch(()=>done({error:'BROWSER_FETCH_FAILED'}));
'''


class Events:
    def __init__(self, browser):
        self.browser = browser
        self.rows = {}
        self.phase = 'NATIVE_BEFORE_DIAGNOSTIC_FETCH'
        self.event_count = 0
        self.log_batches = 0
        self.other_request_count = 0
        self.non_get_request_count = 0

    def drain(self):
        logs = self.browser.command('POST', '/log', {'type': 'performance'}) or []
        need(isinstance(logs, list) and len(logs) < 10000, 'PERFORMANCE_BATCH_BOUND')
        self.event_count += len(logs)
        self.log_batches += 1
        need(self.event_count < 20000, 'PERFORMANCE_TOTAL_BOUND')
        for item in logs:
            try:
                message = json.loads(item['message'])['message']
                method = message['method']
                p = message.get('params', {})
            except (KeyError, ValueError, TypeError):
                raise ProbeStop('PERFORMANCE_EVENT_SHAPE') from None
            rid = p.get('requestId')
            if method == 'Network.requestWillBeSent':
                request = p.get('request', {})
                path = local_path(request.get('url'))
                self.non_get_request_count += int(request.get('method') != 'GET')
                if path is None:
                    self.other_request_count += 1
                    continue
                need(isinstance(rid, str) and bool(re.fullmatch(r'[A-Za-z0-9._-]{1,100}', rid)), 'REQUEST_ID_SHAPE')
                need(rid in self.rows or len(self.rows) < 20, 'TARGET_REQUEST_BOUND')
                old = self.rows.get(rid)
                initiator = (p.get('initiator') or {}).get('type')
                resource = p.get('type')
                self.rows[rid] = {'request_id': rid, 'path': path,
                    'method': request.get('method') if request.get('method') in ('GET', 'HEAD', 'POST') else 'OTHER',
                    'phase': self.phase, 'request_t': p.get('timestamp'),
                    'resource_type': resource if resource in RESOURCE_TYPES else 'OTHER_RESOURCE',
                    'initiator_type': initiator if initiator in INITIATORS else 'UNKNOWN',
                    'document_url_matches': local_path(p.get('documentURL')) == PAGE_PATH,
                    'redirect_observed': old is not None or p.get('redirectResponse') is not None}
            elif rid in self.rows and method == 'Network.responseReceived':
                r = p.get('response', {})
                self.rows[rid].update({'status': r.get('status'), 'response_t': p.get('timestamp'),
                    'response_url_matches': local_path(r.get('url')) == self.rows[rid]['path'],
                    'mime_type': mime(r.get('mimeType')) if re.fullmatch(r'[a-z0-9.+/-]{1,100}', mime(r.get('mimeType'))) else 'UNEXPECTED',
                    'content_type': content_type(r.get('headers')),
                    'from_disk_cache': bool(r.get('fromDiskCache')),
                    'from_service_worker': bool(r.get('fromServiceWorker')),
                    'from_prefetch_cache': bool(r.get('fromPrefetchCache'))})
            elif rid in self.rows and method == 'Network.loadingFinished':
                self.rows[rid].update({'finished_t': p.get('timestamp'), 'encoded_data_length': p.get('encodedDataLength')})
            elif rid in self.rows and method == 'Network.loadingFailed':
                error = str(p.get('errorText', ''))
                self.rows[rid].update({'failed': True, 'canceled': bool(p.get('canceled')),
                    'network_error': next((x for x in NET_ERRORS if x in error), 'UNCLASSIFIED')})
        return list(self.rows.values())

    def completed(self, path, automatic=False, diagnostic=False):
        rows = [r for r in self.rows.values() if r['path'] == path and r['method'] == 'GET'
                and r.get('finished_t') is not None and not r.get('failed')]
        if automatic:
            rows = [r for r in rows if r['phase'] == 'NATIVE_BEFORE_DIAGNOSTIC_FETCH'
                    and r['resource_type'] in ('Other', 'Image') and r['initiator_type'] in ('other', 'parser')]
        if diagnostic:
            rows = [r for r in rows if r['phase'] == 'DIAGNOSTIC_BROWSER_FETCH'
                    and r['resource_type'] == 'Fetch' and r['initiator_type'] == 'script']
        return sorted(rows, key=lambda x: x.get('request_t') or 0)

    def body(self, row, limit):
        value = self.browser.cdp('Network.getResponseBody', {'requestId': row['request_id']})
        need(isinstance(value, dict) and isinstance(value.get('body'), str), 'CDP_BODY_SHAPE')
        encoded = value['body']
        need(len(encoded) <= (limit * 4 // 3 + 16 if value.get('base64Encoded') else limit), 'CDP_BODY_BOUND')
        try:
            raw = base64.b64decode(encoded, validate=True) if value.get('base64Encoded') else encoded.encode('utf-8')
        except (ValueError, UnicodeError):
            raise ProbeStop('CDP_BODY_DECODE') from None
        need(len(raw) <= limit, 'CDP_BODY_BOUND')
        return raw, {'request_id': row['request_id'], 'path': row['path'], 'status': row.get('status'),
                     'content_type': row.get('content_type'), 'mime_type': row.get('mime_type'),
                     'body_bytes': len(raw), 'body_sha256': sha(raw),
                     'capture': 'CDP_NETWORK_GET_RESPONSE_BODY',
                     'base64_encoded_in_CDP': bool(value.get('base64Encoded'))}


def network_ok(row, expected_mime):
    return (row.get('status') == 200 and row.get('response_url_matches')
            and not row.get('redirect_observed') and not row.get('failed')
            and not row.get('from_disk_cache') and not row.get('from_service_worker')
            and row.get('finished_t') is not None and mime(row.get('content_type')) in expected_mime
            and row.get('mime_type') in expected_mime)


def icon_bytes_ok(value):
    return value.get('body_bytes') == ICON_BYTES and value.get('body_sha256') == ICON_SHA256


def fetch_projection(value):
    if not isinstance(value, dict):
        return {'error': 'UNEXPECTED_BROWSER_FETCH_RESULT'}
    errors = ('DOCUMENT_CHANGED', 'ICON_LINK_CHANGED', 'BODY_BOUND', 'BROWSER_FETCH_FAILED')
    if 'error' in value:
        return {'error': value['error'] if value['error'] in errors else 'UNEXPECTED_BROWSER_FETCH_RESULT',
                'status': value.get('status') if type(value.get('status')) is int else None}
    digest = value.get('body_sha256')
    return {'status': value.get('status') if type(value.get('status')) is int else None,
            'url_matches': value.get('url_matches') is True, 'redirected': value.get('redirected') is not False,
            'content_type': content_type({'content-type': value.get('content_type')}),
            'body_bytes': value.get('body_bytes') if type(value.get('body_bytes')) is int else None,
            'body_sha256': digest if isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest) else None}


def gateway_projection(runtime):
    rows = []
    for row in getattr(runtime, 'http', []):
        if row.get('path') not in (PAGE_PATH, ICON_PATH, '/favicon.ico'):
            continue
        s = row.get('static') or {}
        rows.append({'path': row.get('path'), 'method': row.get('method'), 'status': row.get('status'),
                     'dispatch': row.get('dispatch'), 'static': None if not s else {
                         'bytes': s.get('bytes'), 'sha256': s.get('sha256'), 'content_type': s.get('content_type')}})
    return rows[:40], len(rows) > 40


def run_favicon_probe(browser, runtime, report, out):
    """Return/write a bounded receipt and append four PASS/BLOCKED steps.

    Caller owns Browser/runtime lifetime, fresh guest fixture, capability and
    cleanup receipts. Caller must not drain performance logs concurrently.
    """
    receipt = {'schema': 'viksale.qa7410.favicon-browser-receipt/v1',
        'started_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'BLOCKED', 'candidate_tree_sha256': CANDIDATE_SHA256,
        'mode': 'FRESH_GUEST_HEADLESS_CHROME_EXISTING_QA748_STDLIB_WEBDRIVER',
        'native_document_path': PAGE_PATH, 'canonical_icon_path': ICON_PATH,
        'automatic_load_claim': False, 'diagnostic_browser_fetch_performed': False,
        'root_favicon_alias_created': False, 'raw_HTML_or_response_body_persisted': False,
        'probe_navigation_count': 0, 'probe_login_or_OTP_actions': 0, 'probe_DOM_or_link_mutations': 0,
        'expected_asset': {'bytes': ICON_BYTES, 'sha256': ICON_SHA256}, 'steps': []}
    stages = ['FAVICON_NATIVE_HTML_LINK', 'FAVICON_AUTOMATIC_BROWSER_REQUEST',
              'FAVICON_BROWSER_RESPONSE_BYTES', 'FAVICON_GATEWAY_CORRELATION']
    checks = {name: False for name in stages}
    reasons = {name: 'NOT_REACHED' for name in stages}
    events = Events(browser)
    current_stage = stages[0]
    try:
        browser.cdp('Network.enable', {'maxTotalBufferSize': 8 * 1024 * 1024,
                                      'maxResourceBufferSize': 1024 * 1024, 'maxPostDataSize': 0})
        browser.cdp('Network.setCacheDisabled', {'cacheDisabled': True})
        browser.cdp('Network.setBypassServiceWorker', {'bypass': True})
        discarded = browser.command('POST', '/log', {'type': 'performance'}) or []
        need(isinstance(discarded, list) and len(discarded) < 10000, 'INITIAL_LOG_BOUND')
        receipt['initial_events_discarded_before_navigation'] = len(discarded)
        browser.command('POST', '/url', {'url': ORIGIN + PAGE_PATH})
        receipt['probe_navigation_count'] = 1
        deadline = time.monotonic() + 30
        dom = None
        document = None
        while time.monotonic() < deadline:
            events.drain()
            dom = browser.js(DOM_LINK, ORIGIN, PAGE_PATH, ICON_PATH)
            documents = [r for r in events.completed(PAGE_PATH) if r['resource_type'] == 'Document']
            if documents and isinstance(dom, dict) and dom.get('ready') == 'complete':
                document = documents[-1]
                break
            time.sleep(0.05)
        need(document is not None, 'NATIVE_DOCUMENT_COMPLETION_MISSING')
        receipt['native_document_response'] = dict(document)
        receipt['native_DOM_link'] = dom
        need(network_ok(document, {'text/html'}), 'NATIVE_DOCUMENT_HTTP_OR_MIME')
        need(all(dom.get(k) for k in ('origin_matches', 'path_matches', 'query_empty', 'fragment_empty', 'native_root')), 'NATIVE_DOCUMENT_ROUTE_OR_ROOT')
        need(dom.get('icon_link_count') == 1 and len(dom.get('links', [])) == 1
             and dom['links'][0].get('canonical') and dom['links'][0].get('href') == ICON_PATH
             and dom['links'][0].get('sizes') == '48x48', 'NATIVE_DOM_ICON_LINK')
        raw, doc_body = events.body(document, 750000)
        parser = HeadIcons()
        parser.feed(raw.decode('utf-8', errors='strict'))
        parser.close()
        receipt['native_HTML_body'] = {**doc_body, 'head_icon_links': parser.links,
                                      'base_tag_present': parser.base_present}
        need(not parser.base_present and len(parser.links) == 1 and parser.links == dom['links'], 'NATIVE_HTML_DOM_LINK_MISMATCH')
        checks[stages[0]] = True
        reasons[stages[0]] = 'NATIVE_HTML_200_AND_SAME_DOM_LINK'

        current_stage = stages[1]
        deadline = time.monotonic() + 8
        automatic = None
        while True:
            events.drain()
            rows = events.completed(ICON_PATH, automatic=True)
            if rows:
                automatic = rows[-1]
                break
            if time.monotonic() >= deadline:
                break
            time.sleep(0.05)
        receipt['automatic_request'] = dict(automatic) if automatic else None
        checks[stages[1]] = automatic is not None and network_ok(automatic, ICON_MIMES)
        reasons[stages[1]] = ('AUTOMATIC_LINKED_ICON_NETWORK_COMPLETE' if checks[stages[1]]
                             else 'BLOCKED_AUTO_HTTP_OR_MIME' if automatic else 'BLOCKED_AUTO_NOT_OBSERVED_WITHIN_BOUND')
        receipt['automatic_load_claim'] = checks[stages[1]]
        receipt['automatic_wait_bound_seconds'] = 8
        receipt['automatic_request_definition'] = 'Exact canonical GET, Other/Image, initiator other/parser, captured before any diagnostic fetch; status/MIME/finished checked. No claim about browser-chrome UI pixels.'
        current_stage = stages[2]
        binary = None
        capture_unavailable = automatic is None
        if checks[stages[1]]:
            try:
                _, binary = events.body(automatic, 16384)
                receipt['automatic_response_body'] = binary
                receipt['automatic_response_body_status'] = 'PASS' if icon_bytes_ok(binary) else 'BLOCKED_SOURCE_BYTES_MISMATCH'
            except ProbeStop:
                raise
            except Exception:
                capture_unavailable = True
                receipt['automatic_response_body_status'] = 'BLOCKED_CDP_BODY_CAPTURE_UNAVAILABLE'
                receipt.setdefault('observation_limitations', []).append('Auto-request response body unavailable through CDP; any following diagnostic response is a distinct request.')
        if binary is not None:
            checks[stages[2]] = icon_bytes_ok(binary)
            reasons[stages[2]] = 'AUTOMATIC_REQUEST_CDP_BYTES_EXACT' if checks[stages[2]] else 'AUTOMATIC_REQUEST_BYTES_MISMATCH'
        elif capture_unavailable:
            events.drain()
            events.phase = 'DIAGNOSTIC_BROWSER_FETCH'
            receipt['diagnostic_browser_fetch_performed'] = True
            value = fetch_projection(browser.async_js(FETCH_EXACT_ICON, ORIGIN, PAGE_PATH, ICON_PATH, 16384))
            receipt['diagnostic_browser_fetch_result'] = value
            deadline = time.monotonic() + 5
            manual = None
            while True:
                events.drain()
                rows = events.completed(ICON_PATH, diagnostic=True)
                if rows:
                    manual = rows[-1]
                    break
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.05)
            receipt['diagnostic_request'] = dict(manual) if manual else None
            if manual is not None and network_ok(manual, ICON_MIMES):
                _, binary = events.body(manual, 16384)
                receipt['diagnostic_response_body'] = binary
                checks[stages[2]] = (icon_bytes_ok(binary) and isinstance(value, dict)
                    and value.get('status') == 200 and value.get('url_matches') and not value.get('redirected')
                    and icon_bytes_ok(value) and value.get('content_type') == binary.get('content_type'))
                reasons[stages[2]] = 'DIAGNOSTIC_BROWSER_FETCH_CDP_BYTES_EXACT' if checks[stages[2]] else 'DIAGNOSTIC_BROWSER_FETCH_BYTES_MISMATCH'
            else:
                reasons[stages[2]] = 'DIAGNOSTIC_BROWSER_FETCH_NETWORK_MISSING_OR_BAD'
        else:
            reasons[stages[2]] = 'AUTOMATIC_NETWORK_RESPONSE_NOT_VALID_FOR_BYTE_ACCEPTANCE'

        current_stage = stages[3]
        events.drain()
        # Gateway publishes its bounded row in the response writer's finally
        # block. Await that actual completion rather than race a one-shot read.
        expected_icon_rows = len(events.completed(ICON_PATH))
        deadline = time.monotonic() + 2
        while True:
            gateway, truncated = gateway_projection(runtime)
            observed_icon_rows = sum(r['path'] == ICON_PATH and r['method'] == 'GET' for r in gateway)
            if observed_icon_rows >= expected_icon_rows or truncated or time.monotonic() >= deadline:
                break
            time.sleep(0.02)
        receipt['gateway_target_rows'] = gateway
        receipt['gateway_target_rows_truncated'] = truncated
        icon_rows = [r for r in gateway if r['path'] == ICON_PATH and r['method'] == 'GET']
        checks[stages[3]] = bool(icon_rows) and len(icon_rows) >= expected_icon_rows and not truncated and all(
            r['status'] == 200 and r['dispatch'] == 'PINNED_STATIC'
            and isinstance(r['static'], dict) and r['static'].get('bytes') == ICON_BYTES
            and r['static'].get('sha256') == ICON_SHA256
            and mime(r['static'].get('content_type')) in ICON_MIMES for r in icon_rows)
        if binary is not None:
            checks[stages[3]] = checks[stages[3]] and all(r['static']['content_type'] == binary.get('content_type') for r in icon_rows)
        reasons[stages[3]] = 'GATEWAY_PINNED_STATIC_BYTES_AND_MIME_EXACT' if checks[stages[3]] else 'GATEWAY_PINNED_STATIC_RECEIPT_MISSING_OR_MISMATCH'
    except ProbeStop as error:
        reasons[current_stage] = error.code
    except Exception:
        reasons[current_stage] = 'BROWSER_OR_RECEIPT_OBSERVATION_FAILED'
    finally:
        receipt['steps'] = [{'step': name, 'status': 'PASS' if checks[name] else 'BLOCKED',
                             'reason': reasons[name]} for name in stages]
        receipt['status'] = 'PASS' if all(checks.values()) else 'BLOCKED'
        receipt['first_missing_step'] = next((s for s in receipt['steps'] if s['status'] != 'PASS'), None)
        receipt['target_network_trace'] = list(events.rows.values())
        receipt['network_capture'] = {'events_seen': events.event_count, 'batches': events.log_batches,
            'target_rows': len(events.rows), 'other_request_count': events.other_request_count,
            'non_GET_request_count': events.non_get_request_count, 'raw_logs_persisted': False,
            'sole_performance_consumer_during_probe': True}
        receipt['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
        if not receipt['automatic_load_claim']:
            receipt.setdefault('observation_limitations', []).append('Headless automatic favicon loading is not accepted without its observed network receipt. Diagnostic fetch success cannot close this gate.')
        blob = (json.dumps(receipt, ensure_ascii=False, indent=2) + '\n').encode()
        need(len(blob) < 60000, 'FAVICON_RECEIPT_BOUND')
        destination = Path(out) / 'FAVICON-BROWSER-RECEIPT.json'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(blob)
        report['favicon'] = receipt
        report.setdefault('steps', []).extend(receipt['steps'])
    return receipt
