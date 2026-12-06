"""QA74-17 native draft -> one publication -> existing ADSRC hook -> P59.

Browser POSTs retain native session, CSRF, Origin, validation and ownership.
SQL is SELECT-only. Existing capture protections are reused for the exact
synthetic suspicious-source card; no DOM text, image or application edit.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from photo_support import multipart as photo_multipart, correlate as photo_correlate

CANDIDATE_COMMIT = '869d56919c50f5c4c6a6ab443ed977cff8d6d767'
CANDIDATE_TREE = 'b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71'
API = '/admin2/api/dash'
UID = 32002
CATEGORY = 741302
CITY = 741502
MASKED_NAME = 'Покупатель Т.'
CARD_TITLE = 'Много объявлений с одной сети или одного аккаунта'
TILES = {'source-card': CARD_TITLE}
PINS = {
    'bootstrap.php': 'bd2e682af2a5d2f3923d5d9a2d6b72b39fadf4e50852eeb18b301ee5306b3ea3',
    'index.php': '3c5bf4e7507b0663473fa7c6bbae3f634740cfdd5cb884b19dcda9e8c4f0b21a',
    'api/v7/_lk_common.php': '78ac37139fbe22f6cd71710d7811831b1bc0c39b1918e1783df9e1efecdb5b8e',
    'lib/dash/VsDash.php': 'e54b5613f649841abcfcf986155163178a2f4d3f56dd017a0c58068746845571',
    'lib/dash/config59.php': 'c77bb9248add8906940a8069303c1735ab8d33625f1709789ec79a09b5699204',
    'api/v7/admin-dash.php': '6137750eeba161ea53769ac4a7a90c040645ff1582e320218ad0dca195e5c9f0',
    'admin2/assets/vs-dash.min.js': 'c9382ff4980ac7e5cd8d06a637bb8fe7a4c3411a8372da4cc7d6b79016961d23',
}
PUBLICATION_INCLUDES = (
    'index.php', 'bootstrap.php', 'api/v7/_lk_common.php', 'lib/listings/VsListingRuntime.php',
    'api/v7/lk-addad.php', 'lib/listings/VsListingForm.php', 'lib/listings/VsListingPublish.php',
    'api/v7/lk-addad-legacy-lib.php', 'api/v7/lk-location.php', 'lib/VsCitySuggest.php',
    'lib/dash/VsDash.php', 'lib/dash/config59.php',
)
DRAFT_DATA = {
    'category_id': CATEGORY,
    'title': 'QA7417 Синтетический товар',
    'description': 'QA7417 Синтетическое объявление для единственной изолированной проверки.',
    'price': 100, 'cond': 'used', 'contact': 'chat', 'photos': [], 'consent': True,
    'location': {'mode': 'goods', 'city': 'QA7415 Тестоград',
                 'address': 'ул. Тестовая, 1', 'visibility': 'area'},
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


class BusinessMismatch(RuntimeError):
    """A completed native operation produced a measured semantic mismatch."""

    def __init__(self, reason, comparison=None):
        super().__init__(reason)
        self.comparison = comparison


def _business(ok, reason, comparison=None):
    if not ok:
        raise BusinessMismatch(reason, comparison)


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _label(error):
    value = str(error)
    return value if isinstance(error, RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}', value) else 'ADSRC_BOUNDED_PROBE_FAILURE'


def _select(runtime, database, sql):
    _need(sql.lstrip().startswith('SELECT ') and ';' not in sql, 'ADSRC_READ_ONLY_SQL_CONTRACT')
    try:
        value = runtime.admin(sql, database=database)
    except Exception:
        raise RuntimeError('ADSRC_SYNTHETIC_SQL_READ_FAILED') from None
    _need(isinstance(value, str) and len(value) < 32768, 'ADSRC_SQL_RESPONSE_BOUND')
    return value


def _counts(runtime, database):
    sql = """SELECT UNIX_TIMESTAMP(),DATE_FORMAT(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00'),'%Y-%m-%d'),
      (SELECT COUNT(*) FROM ads),(SELECT COUNT(*) FROM vs_addad_drafts),
      (SELECT COUNT(*) FROM vs_listing_ext),(SELECT COUNT(*) FROM vs_dash_ad_src),
      (SELECT COUNT(*) FROM vs_consents WHERE type='publication'),
      (SELECT COUNT(*) FROM vs_dash_ad_src WHERE created_at>=CONVERT_TZ(DATE(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00')),'+03:00','+00:00'))"""
    cols = _select(runtime, database, sql).strip().split('\t')
    _need(len(cols) == 8 and re.fullmatch(r'\d{4}-\d{2}-\d{2}', cols[1]) is not None
          and all(x.isdigit() for i, x in enumerate(cols) if i != 1), 'ADSRC_SAFE_COUNT_SHAPE')
    keys = ('server_unix', 'moscow_day', 'ads', 'drafts', 'ext', 'source_rows', 'publication_consents', 'source_today')
    return dict(zip(keys, [x if i == 1 else int(x) for i, x in enumerate(cols)]))


def _groups(runtime, database):
    day = "CONVERT_TZ(DATE(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00')),'+03:00','+00:00')"
    users = _select(runtime, database,
        'SELECT user_id,COUNT(*) n FROM vs_dash_ad_src WHERE created_at>=' + day +
        ' GROUP BY user_id HAVING n>=0 ORDER BY n DESC LIMIT 5').strip().splitlines()
    nets = _select(runtime, database,
        "SELECT LOWER(LEFT(HEX(net_h),4)),COUNT(*) n,COUNT(DISTINCT user_id),MIN(OCTET_LENGTH(net_h)) "
        'FROM vs_dash_ad_src WHERE created_at>=' + day +
        ' GROUP BY net_h HAVING n>=0 ORDER BY n DESC LIMIT 5').strip().splitlines()
    _business(len(users) == len(nets) == 1, 'ADSRC_EXACT_ONE_UID_AND_NETWORK_GROUP',
              {'expected_uid_groups': 1, 'actual_uid_groups': len(users),
               'expected_network_groups': 1, 'actual_network_groups': len(nets)})
    u = users[0].split('\t')
    n = nets[0].split('\t')
    _business(u == ['32002', '1'] and len(n) == 4 and re.fullmatch(r'[0-9a-f]{4}', n[0]) is not None
          and n[1:] == ['1', '1', '8'], 'ADSRC_SAFE_GROUP_SHAPE')
    return {'uid': {'kind': 'uid', 'uid': UID, 'n': 1, 'name': MASKED_NAME},
            'network': {'kind': 'net', 'net': n[0] + '…', 'n': 1, 'accounts': 1},
            'network_hash_bytes': 8, 'network_hash_exported': False,
            'prefix_scope': 'NATIVE_FOUR_HEX_SYNTHETIC_DISPLAY_ONLY', 'effective_minimum': 0}


def _correlation(runtime, database, draft_id, ad_id):
    _need(type(draft_id) is int and 0 < draft_id < 2 ** 53
          and type(ad_id) is int and 0 < ad_id < 2 ** 53, 'ADSRC_NATIVE_ID_SHAPE')
    sql = f"""SELECT a.id,a.user_id,a.category_id,a.city_id,a.loc_city_id,a.status,a.hidden,
      a.published_at IS NULL,a.expires_at IS NULL,a.social_ok,a.social_ok_at IS NULL,a.unpublished_at IS NULL,
      s.ad_id,s.user_id,OCTET_LENGTH(s.net_h),UNIX_TIMESTAMP(s.created_at),UNIX_TIMESTAMP(a.created_at),
      d.id,d.user_id,d.listing_id,JSON_UNQUOTE(JSON_EXTRACT(d.data,'$._vs_form.state')),
      JSON_UNQUOTE(JSON_EXTRACT(d.data,'$._vs_form.edited')),e.listing_id,e.user_id,e.seller_kind,e.limit_key,
      e.placement_source,e.first_published_at IS NULL,a.loc_visibility,a.loc_service,
      a.loc_lat IS NULL,a.loc_lng IS NULL,a.loc_pub_lat IS NULL,a.loc_pub_lng IS NULL,
      a.loc_address_id IS NULL,a.loc_zones='[]',
      (SELECT COUNT(*) FROM vs_consents WHERE user_id=32002 AND type='publication' AND action='given' AND doc_version='2026-10-10'),
      (SELECT COUNT(*) FROM users WHERE id=32002 AND name=CONVERT(0xd09fd0bed0bad183d0bfd0b0d182d0b5d0bbd18c20d0a2d0b5d181d182 USING utf8mb4) AND account_type='private' AND status='active' AND email_verified_at IS NOT NULL)
      FROM ads a JOIN vs_dash_ad_src s ON s.ad_id=a.id JOIN vs_addad_drafts d ON d.listing_id=a.id
      JOIN vs_listing_ext e ON e.listing_id=a.id WHERE a.id={ad_id} AND d.id={draft_id}"""
    rows = _select(runtime, database, sql).strip().splitlines()
    _business(len(rows) == 1, 'ADSRC_NATIVE_ROW_CORRELATION_CARDINALITY',
              {'expected_rows': 1, 'actual_rows': len(rows), 'draft_id': draft_id, 'ad_id': ad_id})
    values = rows[0].split('\t')
    expected = [str(ad_id), '32002', '741302', '741502', '741502', 'moderation', '1',
                '1', '1', '0', '1', '1', str(ad_id), '32002', '8']
    tail = [str(draft_id), '32002', str(ad_id), 'submitted', 'false', str(ad_id), '32002',
            'own', 'standard', 'free', '1', 'area', 'none', '1', '1', '1', '1', '1', '1', '1', '1']
    fields = ['ad_id', 'ad_user_id', 'category_id', 'city_id', 'loc_city_id', 'status', 'hidden',
              'published_at_is_null', 'expires_at_is_null', 'social_ok', 'social_ok_at_is_null',
              'unpublished_at_is_null', 'source_ad_id', 'source_user_id', 'source_hash_bytes',
              'source_created_unix', 'ad_created_unix', 'draft_id', 'draft_user_id', 'draft_listing_id',
              'draft_state', 'draft_edited', 'ext_listing_id', 'ext_user_id', 'seller_kind', 'limit_key',
              'placement_source', 'first_published_at_is_null', 'loc_visibility', 'loc_service',
              'loc_lat_is_null', 'loc_lng_is_null', 'loc_pub_lat_is_null', 'loc_pub_lng_is_null',
              'loc_address_id_is_null', 'loc_zones_empty_array', 'publication_consents', 'seller_fixture_matches']
    wanted = expected + ['DIGIT_UNIX_TIMESTAMP', 'DIGIT_UNIX_TIMESTAMP'] + tail
    allowed_words = {'NULL', 'moderation', 'active', 'published', 'draft', 'blocked', 'archived', 'deleted',
                     'submitted', 'false', 'true', 'own', 'company', 'shop', 'standard', 'free', 'paid',
                     'area', 'none', 'precise'}
    changes = []
    for i, field in enumerate(fields):
        actual = values[i] if i < len(values) else None
        matches = isinstance(actual, str) and actual.isdigit() if i in (15, 16) else actual == wanted[i]
        if not matches:
            safe = isinstance(actual, str) and (re.fullmatch(r'[0-9]{1,18}', actual) is not None or actual in allowed_words)
            changes.append({'field': field, 'expected': wanted[i], 'actual': actual if safe else None,
                            'actual_redacted': actual is not None and not safe})
    _business(len(values) == 38 and not changes, 'ADSRC_NATIVE_ROW_RELATION_OR_MODERATION_CONTRACT',
              {'expected_columns': 38, 'actual_columns': len(values), 'changed_fields': changes})
    return {'ad_id': ad_id, 'user_id': UID, 'draft_id': draft_id,
            'source_ad_id': ad_id, 'source_user_id': UID, 'source_created_unix': int(values[15]),
            'ad_created_unix': int(values[16]), 'status': 'moderation', 'hidden': True,
            'published_at_is_null': True, 'expires_at_is_null': True,
            'moderation_approval': False, 'draft_state': 'submitted', 'edited': False,
            'category_id': CATEGORY, 'city_id': CITY, 'legal_version': '2026-10-10',
            'publication_consents': 1, 'owned_ext': True, 'native_location_contract': True,
            'precise_or_saved_location_used': False, 'photos_used': True}


HTTP_ACTION = r"""
const path=arguments[0],payload=arguments[1],done=arguments[arguments.length-1];
const allowed=['/api/v7/lk/addad/schema?category_id=741302','/api/v7/lk/addad/photo','/api/v7/lk/addad/draft','/api/v7/lk/addad/publish'];
if(!allowed.includes(path)||location.protocol!=='https:'){done({http:0,reason:'LOCAL_NATIVE_ROUTE_SCOPE'});return;}
const options={method:payload===null?'GET':'POST',credentials:'same-origin',headers:{Accept:'application/json'}};
if(payload!==null){
 const token=document.querySelector('meta[name="csrf-token"]')?.content||window.VS_CSRF||'';
 if(!/^[a-f0-9]{64}$/.test(token)){done({http:0,reason:'NATIVE_CSRF_NOT_AVAILABLE'});return;}
 options.headers['X-CSRF-Token']=token;
 if(path.endsWith('/photo')){
  if(payload?.bytes!==263||payload?.sha256!=='2f8dd57c231cea8c46fa61bb624c55ded856fe76ed25b692e9bb83ae96f5bc87'||payload?.content_type!=='multipart/form-data; boundary=----qa7419-photo-00000001'){done({http:0,reason:'PHOTO_MULTIPART_PIN'});return;}
  const body=Uint8Array.from(atob(payload.base64),c=>c.charCodeAt(0));
  if(body.byteLength!==263){done({http:0,reason:'PHOTO_MULTIPART_LENGTH'});return;}
  options.headers['Content-Type']=payload.content_type;options.body=new Blob([body],{type:payload.content_type});
 }else{options.headers['Content-Type']='application/json';options.body=JSON.stringify(payload);}
}
fetch(path,options).then(async response=>{
 const mime=response.headers.get('content-type')||'';let value=null;
 try{value=await response.json();}catch{}
 const result={http:response.status,mime_json:mime.includes('application/json'),no_store:(response.headers.get('cache-control')||'').includes('no-store')};
 if(!value||typeof value!=='object'||Array.isArray(value)){result.reason='NATIVE_JSON_SHAPE';done(result);return;}
 if(value.error){const reason=value.error.code;result.reason=typeof reason==='string'&&/^[A-Z0-9_]{1,60}$/.test(reason)?reason:'NATIVE_ERROR';done(result);return;}
 if(path.includes('/schema?'))result.schema={category_id:value.category?.id,kind:value.category?.kind,fields_count:Array.isArray(value.fields)?value.fields.length:null,location:value.blocks?.location};
 else if(path.endsWith('/photo'))result.photo={id:value.id,url:typeof value.url==='string'&&/^\/uploads\/ads\/new\/[a-f0-9]{32}\.webp$/.test(value.url)?value.url:null};
 else if(path.endsWith('/draft'))result.draft={id:value.id,saved_at_present:typeof value.saved_at==='string',revision_present:typeof value.draft_revision==='string'&&/^[a-f0-9]{64}$/.test(value.draft_revision)};
 else result.published={id:value.id,status:typeof value.status==='string'&&/^[a-z_]{1,24}$/.test(value.status)?value.status:null,duplicate:value.duplicate===true,duplicate_present:Object.prototype.hasOwnProperty.call(value,'duplicate'),edited:value.edited,url:value.url==='/account/ads/'?value.url:null,term_starts:value.term_starts==='after_approval'?value.term_starts:null,consent_version:value.consent_version==='2026-10-10'?value.consent_version:null};
 done(result);
}).catch(()=>done({http:0,reason:'NATIVE_BROWSER_TRANSPORT_FAILURE'}));
"""


def _http(browser, path, payload, result):
    browser.drain()
    if payload is not None:
        _need(not any(r.get('path') == path and r.get('method') == 'POST'
                      for r in result.get('native_requests', [])), 'ADSRC_MUTATION_ALREADY_ATTEMPTED')
    before = set(browser.net)
    request = {'path': path, 'method': 'GET' if payload is None else 'POST',
               'attempted': True, 'started_utc': _now(), 'retry_count': 0}
    result.setdefault('native_requests', []).append(request)
    value = browser.async_js(HTTP_ACTION, path, payload)
    request.update(finished_utc=_now(), response=value)
    _need(isinstance(value, dict) and value.get('http') == 200 and value.get('mime_json') is True
          and value.get('no_store') is True and not value.get('reason'), 'ADSRC_NATIVE_HTTP_ACTION_FAILED')
    browser.drain()
    matches = [(rid, row) for rid, row in browser.net.items() if rid not in before
               and row.get('path') == path.partition('?')[0]
               and row.get('method') == request['method'] and row.get('status') == 200
               and not row.get('failed')]
    _need(len(matches) == 1, 'ADSRC_ONE_OBSERVED_NATIVE_REQUEST')
    request['browser_request_id'] = matches[0][0]
    request['browser_observed_http'] = matches[0][1].get('status')
    return value


def _native_trace(runtime):
    raw = Path(runtime.trace_path).read_bytes()
    _need(len(raw) < 2 * 1024 * 1024, 'ADSRC_NATIVE_TRACE_BOUND')
    found = []
    for ordinal, line in enumerate(raw.splitlines()):
        row = json.loads(line)
        if row.get('event') != 'HTTP_FINISH' or row.get('path') not in (
                '/api/v7/lk/addad/photo', '/api/v7/lk/addad/draft', '/api/v7/lk/addad/publish'):
            continue
        included = row.get('included_source_paths', [])
        required = PUBLICATION_INCLUDES if row['path'].endswith('/publish') else PUBLICATION_INCLUDES[:-2]
        _need(row.get('status') == 200 and row.get('customer_authenticated') is True
              and row.get('source_pins_match') is True and row.get('unknown_includes') == 0
              and row.get('fatal_type') is None and row.get('sapi') != 'cli'
              and all(p in included for p in required), 'ADSRC_NATIVE_PUBLICATION_CALL_CHAIN')
        found.append({'trace_ordinal': ordinal, 'path': row['path'], 'status': row['status'],
                      'sapi': row['sapi'], 'php': row['php'], 'customer_authenticated': True,
                      'source_pins_match': True, 'unknown_includes': 0,
                      'included_source_paths': included, 'required_includes': list(required)})
    _need(len(found) == 3 and [x['path'] for x in found] == [
          '/api/v7/lk/addad/photo', '/api/v7/lk/addad/draft', '/api/v7/lk/addad/publish'], 'ADSRC_EXACT_THREE_NATIVE_MUTATION_REQUESTS')
    return found


def _safe_api_groups(rows, kind):
    """Project only native synthetic numeric identifiers and permitted display labels."""
    if not isinstance(rows, list) or len(rows) > 5:
        return {'valid_list': False, 'count': len(rows) if isinstance(rows, list) else None}
    safe = []
    for row in rows:
        if not isinstance(row, dict):
            safe.append({'valid_object': False})
            continue
        item = {'kind': row.get('kind') if row.get('kind') in ('uid', 'net') else None}
        for field in (('uid', 'n') if kind == 'uid' else ('n', 'accounts')):
            value = row.get(field)
            item[field] = value if type(value) is int and 0 <= value < 2 ** 53 else None
        if kind == 'uid':
            item['name'] = row.get('name') if row.get('name') == MASKED_NAME else None
            item['name_redacted'] = row.get('name') not in (None, MASKED_NAME)
        else:
            value = row.get('net')
            item['net'] = value if isinstance(value, str) and re.fullmatch(r'[0-9a-f]{4}…', value) else None
            item['network_value_redacted'] = value is not None and item['net'] is None
        safe.append(item)
    return {'valid_list': True, 'count': len(rows), 'rows': safe}


CLICK_OBSERVER = r"""
if(Object.prototype.hasOwnProperty.call(window,'__qa7417ADSRCClick'))return false;
const state={count:0,trusted:false,t:null};Object.defineProperty(window,'__qa7417ADSRCClick',{value:state,writable:false});
const listener=event=>{const target=event.target?.closest?.('a.vd-item[data-key="today"]');if(!target)return;
state.count++;state.trusted=event.isTrusted===true;state.t=performance.now();document.removeEventListener('click',listener,true);};
document.addEventListener('click',listener,true);return true;
"""
TODAY_READY = r"""
const observed=window.__qa7417ADSRCClick;
if(!observed||observed.count!==1||!observed.trusted||!document.querySelector('a.vd-item[data-key="today"][aria-current="page"]')||
 !document.querySelector('section.vd-card[aria-label="Много объявлений с одной сети или одного аккаунта"]'))return false;
return performance.getEntriesByType('resource').some(r=>{let u;try{u=new URL(r.name);}catch{return false;}
 return u.origin===location.origin&&u.pathname==='/admin2/api/dash'&&u.searchParams.get('action')==='today'&&r.startTime>=observed.t&&r.responseEnd>0;});
"""


def _today(staff, result, groups):
    staff.wait('return !!document.querySelector("a.vd-item[data-key=today]")&&!!window.VSDash;', 'ADSRC_NATIVE_TODAY_MENU')
    state = staff.js(r'''const a=document.querySelector('a.vd-item[data-key="today"]'),g=a?.closest('.vd-grp');return {api:document.querySelector('[data-vd-root]')?.getAttribute('data-api'),role:document.querySelector('[data-vd-root]')?.getAttribute('data-role'),closed:!!g&&g.classList.contains('is-closed'),group:g?.getAttribute('data-g')};''')
    _need(state.get('api') == API and state.get('role') == 'moderator', 'ADSRC_NATIVE_P59_ROLE_AND_API')
    if state.get('closed'):
        group = state.get('group')
        _need(isinstance(group, str) and re.fullmatch(r'[a-z0-9_]{1,40}', group), 'ADSRC_NATIVE_MENU_GROUP')
        staff.click('.vd-grp[data-g="' + group + '"] > .vd-grp__h')
    staff.drain()
    prior_today = [row for row in staff.net.values()
                   if row.get('path') == API and row.get('method') == 'GET' and row.get('action') == 'today']
    result['today_request_boundary'] = {'observed_before_selected_click': len(prior_today),
                                        'staff_authenticated_after_publication': True}
    _need(not prior_today, 'ADSRC_NO_TODAY_REQUEST_BEFORE_SELECTED_CLICK')
    before = set(staff.net)
    _need(staff.js(CLICK_OBSERVER) is True, 'ADSRC_NATIVE_CLICK_OBSERVER')
    staff.click('a.vd-item[data-key="today"]')
    staff.wait(TODAY_READY, 'ADSRC_NATIVE_P59_RESPONSE_AND_CARD')
    staff.drain()
    rows = [(rid, row) for rid, row in staff.net.items() if rid not in before
            and row.get('path') == API and row.get('method') == 'GET' and row.get('action') == 'today'
            and row.get('status') == 200 and row.get('finished_t') is not None and not row.get('failed')]
    _need(len(rows) == 1, 'ADSRC_SINGLE_NATIVE_TODAY_RESPONSE')
    rid, row = rows[0]
    _need(row.get('mime_type') == 'application/json', 'ADSRC_P59_JSON_MIME')
    response = staff.cdp('Network.getResponseBody', {'requestId': rid})
    raw = base64.b64decode(response['body'], validate=True) if response.get('base64Encoded') else response['body'].encode()
    _need(0 < len(raw) < 1024 * 1024, 'ADSRC_P59_RESPONSE_BOUND')
    body = json.loads(raw)
    data_status = body.get('data_status') if isinstance(body, dict) else None
    status = data_status.get('suspicious') if isinstance(data_status, dict) else None
    result['today_response'] = {'request_id': rid, 'path': API, 'method': 'GET', 'action': 'today', 'http': 200,
        'bytes': len(raw), 'sha256': _hash(raw), 'native_ui_request': True,
        'suspicious_status': status if status in ('ok', 'unavailable') else None,
        'actual_uid_groups': _safe_api_groups(body.get('sus_uid') if isinstance(body, dict) else None, 'uid'),
        'actual_network_groups': _safe_api_groups(body.get('sus_ip') if isinstance(body, dict) else None, 'net'),
        'expected_uid_groups': [groups['uid']], 'expected_network_groups': [groups['network']],
        'other_metrics_acceptance_claimed': False}
    result['today_request_boundary']['observed_total_after_response'] = sum(
        row.get('path') == API and row.get('method') == 'GET' and row.get('action') == 'today'
        for row in staff.net.values())
    _business(isinstance(body, dict) and 'error' not in body and status == 'ok',
          'ADSRC_P59_SOURCE_AVAILABLE')
    _business(body.get('sus_uid') == [groups['uid']] and body.get('sus_ip') == [groups['network']],
          'ADSRC_SQL_GROUPS_EQUAL_NATIVE_API')
    result['today_response'].update({'sus_uid': [groups['uid']], 'sus_ip': [groups['network']],
        'suspicious_group_count': 2, 'other_metrics_acceptance_claimed': False,
        'native_ads_today': body.get('ads_today') if type(body.get('ads_today')) is int else None,
        'native_ads_moder': body.get('ads_moder') if type(body.get('ads_moder')) is int else None})
    del body, raw, response
    return result['today_response']


DOM_SOURCE_CARD = r"""
const expected=arguments[0],norm=s=>String(s||'').replace(/\s+/g,' ').trim();
const cards=Array.from(document.querySelectorAll('section.vd-card')).filter(c=>c.getAttribute('aria-label')===expected.title);
if(cards.length!==1)return {status:'BLOCKED',reason:'CARD_CARDINALITY',card_count:cards.length};
const card=cards[0],rows=Array.from(card.querySelectorAll('.vd-sus'));
if(rows.length!==2)return {status:'BLOCKED',reason:'ROW_CARDINALITY',row_count:rows.length};
const wanted=[{label:'один аккаунт',caption:expected.uid_caption},{label:'одна сеть',caption:expected.net_caption}];
const output=rows.map((row,i)=>{
 const children=Array.from(row.children),kind=norm(children[0]?.textContent),caption=norm(children[1]?.textContent),value=norm(row.querySelector('b.vd-num')?.textContent);
 return {kind:kind===wanted[i].label?kind:null,caption:caption===wanted[i].caption?caption:null,value:value==='1 объявл.'?value:null,
  exact_native_fields:kind===wanted[i].label&&caption===wanted[i].caption&&value==='1 объявл.'};
});
return {status:output.every(x=>x.exact_native_fields)?'PASS':'BLOCKED',heading:card.querySelector('h2')?.textContent===expected.title?expected.title:null,
 rows:output,source_groups:2,path:location.pathname,role:document.querySelector('[data-vd-root]')?.getAttribute('data-role')};
"""


# Capture geometry/PNG guards reused from QA74-12; native synthetic card projection replaces tile projection.
CAPTURE_TOLERANCE = .25
CAPTURE_INSET = 2

CAPTURE_READ_HELPERS = r"""
const qaNorm=s=>String(s||'').replace(/\s+/g,' ').trim();
const qaExpected=window.__qa7417ExpectedCard||{};
const qaNumeric=s=>/^(?:0|[1-9][0-9]{0,8})объявл\.\|(?:0|[1-9][0-9]{0,8})объявл\.$/.test(String(s||'').replace(/[\s\u00a0\u202f]/g,''));
const qaNetworkCaption=s=>qaNorm(s).startsWith('Сеть '+qaExpected.net_prefix+' · аккаунтов: ')&&/^(?:0|[1-9][0-9]{0,8})$/.test(qaNorm(s).split(' · аккаунтов: ')[1]||'');
const qaCaption=s=>qaNorm(s).startsWith(qaExpected.uid_caption+' | ')&&qaNetworkCaption(qaNorm(s).slice((qaExpected.uid_caption+' | ').length));
const qaAllowed=new Set([qaExpected.title,'?','один аккаунт','одна сеть',qaExpected.uid_caption,qaExpected.net_caption,'1 объявл.','Показать','Профиль','Все подозрительные за сегодня']);
const qaAllowedText=s=>qaAllowed.has(qaNorm(s))||/^(?:0|[1-9][0-9]{0,8}) объявл\.$/.test(qaNorm(s))||qaNetworkCaption(s);
const qaRect=e=>{const r=e.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height};};
const qaFinite=r=>r&&['x','y','width','height'].every(k=>Number.isFinite(r[k]))&&r.x>=0&&r.y>=0&&r.x<10000&&r.y<10000&&r.width>=1&&r.width<=2000&&r.height>=1&&r.height<=1000;
const qaViewport=()=>({width:innerWidth,height:innerHeight,client_width:document.documentElement.clientWidth,client_height:document.documentElement.clientHeight,
 scroll_x:scrollX,scroll_y:scrollY,dpr:devicePixelRatio,visual_width:visualViewport?visualViewport.width:innerWidth,
 visual_height:visualViewport?visualViewport.height:innerHeight,visual_x:visualViewport?visualViewport.offsetLeft:0,
 visual_y:visualViewport?visualViewport.offsetTop:0,visual_scale:visualViewport?visualViewport.scale:1});
const qaLocate=w=>{const out={};for(const key of Object.keys(w)){const hits=Array.from(document.querySelectorAll('.vd-today section.vd-card')).filter(t=>t.getAttribute('aria-label')===w[key]);if(hits.length===1)out[key]=hits[0];}return out;};
const qaRawSafe=s=>!qaNorm(s)||qaAllowedText(s)||qaNumeric(s)||qaCaption(s);
function qaItem(tile,key,wanted){
 const empty={key,present:false,label:null,value:null,caption:null,rect:null,text_allowed:false,contents_metric_only:false,redacted_fields:[]};
 if(!tile||!tile.isConnected)return empty;
 const heading=tile.querySelector('.vd-card__h h2'),rows=Array.from(tile.querySelectorAll('.vd-sus'));
 if(!heading||rows.length!==2)return empty;
 const values=rows.map(r=>r.querySelector('b.vd-num')),captions=rows.map(r=>r.children[1]);
 if(values.some(v=>!v)||captions.some(c=>!c))return empty;
 const raw={label:qaNorm(heading.textContent),value:values.map(v=>qaNorm(v.textContent)).join(' | '),caption:captions.map(c=>qaNorm(c.textContent)).join(' | ')};
 const allowed={label:Object.values(wanted).includes(raw.label),value:qaNumeric(raw.value),caption:qaCaption(raw.caption)};
 const item={key,present:true,rect:qaRect(tile),text_allowed:Object.values(allowed).every(Boolean),contents_metric_only:true,redacted_fields:[]};
 for(const field of ['label','value','caption']){item[field]=allowed[field]?raw[field]:null;if(!allowed[field])item.redacted_fields.push(field);}
 const walker=document.createTreeWalker(tile,NodeFilter.SHOW_TEXT);
 while(walker.nextNode()){const text=qaNorm(walker.currentNode.textContent);if(text&&!qaAllowedText(text))item.contents_metric_only=false;}
 if(tile.querySelector('input,textarea,select,img,picture,canvas,video,audio,iframe,object,embed,foreignObject'))item.contents_metric_only=false;
 for(const e of [tile,...tile.querySelectorAll('*')]){
  const cs=getComputedStyle(e);if(/url\s*\(/i.test(cs.backgroundImage||''))item.contents_metric_only=false;
  for(const pseudo of ['::before','::after']){const c=getComputedStyle(e,pseudo).content;if(c&&!['none','normal','""',"''"].includes(c))item.contents_metric_only=false;}
 }
 return item;
}
function qaSnapshot(nodes,wanted){
 const tiles={};for(const key of Object.keys(wanted))tiles[key]=qaItem(nodes[key],key,wanted);
 return {tiles,viewport:qaViewport(),scope_ok:location.pathname==='/admin2/'&&location.search===''&&document.querySelector('[data-vd-root]')?.getAttribute('data-role')==='moderator',
  document_complete:document.readyState==='complete',fonts_loaded:!document.fonts||document.fonts.status==='loaded'};
}
const qaClose=(a,b)=>a&&b&&['x','y','width','height'].every(k=>Number.isFinite(a[k])&&Number.isFinite(b[k])&&Math.abs(a[k]-b[k])<.25);
const qaTextEqual=(a,b)=>a&&b&&['label','value','caption'].every(k=>a[k]===b[k]);
function qaGeometryAnimations(nodes){
 let count=0;
 for(const a of document.getAnimations()){
  if(!['running','pending'].includes(a.playState)&&!a.pending)continue;
  const target=a.effect&&a.effect.target;
  if(!target||!Object.values(nodes).some(t=>t&&(t===target||t.contains(target)||target.contains?.(t))))continue;
  let frames=[];try{frames=a.effect.getKeyframes();}catch{return 1;}
  if(frames.some(f=>Object.keys(f).some(k=>/^(?:transform|translate|scale|rotate|width|height|minWidth|maxWidth|minHeight|maxHeight|top|left|right|bottom|margin.*|padding.*|font.*|lineHeight|letterSpacing|wordSpacing|grid.*|flex.*)$/.test(k))))count++;
 }
 return count;
}
function qaPrivacy(snapshot,nodes,key,clip){
 const item=snapshot.tiles[key],tile=nodes[key],reasons=[];
 if(!snapshot.scope_ok)reasons.push('LOCATION_OR_ROLE');
 if(!item||!item.present||!item.text_allowed||!item.contents_metric_only)reasons.push('NON_METRIC_CONTENT');
 if(!qaFinite(item?.rect)||!qaFinite(clip))reasons.push('INVALID_BOUNDS');
 else{
  const r=item.rect,v=snapshot.viewport;
  if(!(clip.x>=r.x+1&&clip.y>=r.y+1&&clip.x+clip.width<=r.x+r.width-1&&clip.y+clip.height<=r.y+r.height-1))reasons.push('CLIP_OUTSIDE_METRIC_INTERIOR');
  if(!(v.dpr===1&&v.visual_scale===1&&v.visual_x===0&&v.visual_y===0&&clip.x>=v.scroll_x&&clip.y>=v.scroll_y&&clip.x+clip.width<=v.scroll_x+Math.min(v.width,v.client_width,v.visual_width)&&clip.y+clip.height<=v.scroll_y+Math.min(v.height,v.client_height,v.visual_height)))reasons.push('CLIP_OUTSIDE_EXISTING_VIEWPORT');
  if(tile){
   let collisions=0;
   for(const e of document.querySelectorAll('body *')){
    if(e===tile||tile.contains(e)||e.contains(tile))continue;
    const r=e.getBoundingClientRect();if(r.width<=0||r.height<=0)continue;
    const cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='hidden'||Number(cs.opacity)===0)continue;
    if(r.left+scrollX<clip.x+clip.width&&r.right+scrollX>clip.x&&r.top+scrollY<clip.y+clip.height&&r.bottom+scrollY>clip.y)collisions++;
   }
   if(collisions)reasons.push('UNRELATED_ELEMENT_OVERLAP');
  }
 }
 return {safe:reasons.length===0,reasons};
}
"""

LAYOUT_READY = CAPTURE_READ_HELPERS + r"""
const wanted=arguments[0],expected=arguments[1],done=arguments[arguments.length-1],nodes=qaLocate(wanted);
Object.defineProperty(window,'__qa7417ADSRCNodes',{value:nodes,configurable:true});
const began=performance.now();let ended=false,frame=0,streak=0,anchor=null,last=null,first=null,changes=0,raf=null,timer=null;
const extents={},failureFields=[];
function finish(status,reason){if(ended)return;ended=true;if(raf!==null)cancelAnimationFrame(raf);clearTimeout(timer);
 done({status,reason,elapsed_ms:performance.now()-began,observations:frame,required_stable_frames:3,stable_frames:streak,
  tolerance_css_px:.25,fixed_sleep_used:false,first,last,geometry_transition_observations:changes,
  failure_fields:failureFields,observed_rect_extents:extents});}
function tick(){if(ended)return;frame++;const s=qaSnapshot(nodes,wanted);if(!first)first=s;last=s;
 for(const k of Object.keys(wanted)){
  const t=s.tiles[k];
  for(const field of ['present','text_allowed','contents_metric_only'])if(!t[field])failureFields.push({metric:k,field,expected:true,observed:t[field]});
  if(qaFinite(t.rect)){extents[k]=extents[k]||{};for(const field of ['x','y','width','height']){
   const e=extents[k][field]||(extents[k][field]={minimum:t.rect[field],maximum:t.rect[field]});e.minimum=Math.min(e.minimum,t.rect[field]);e.maximum=Math.max(e.maximum,t.rect[field]);}}
  else failureFields.push({metric:k,field:'rect',expected:'FINITE_SCOPED_BOUNDS',observed:null});
 }
 if(!s.scope_ok)failureFields.push({metric:null,field:'scope_ok',expected:true,observed:false});
 if(failureFields.length)return finish('BLOCKED','ADSRC_CAPTURE_LAYOUT_UNSAFE');
 for(const k of Object.keys(wanted)){
  const t=s.tiles[k],e=expected[k];
  for(const field of ['label','value','caption']){
   const observed=field==='value'?t.value.replace(/[\s\u00a0\u202f]/g,''):field==='caption'?qaNorm(t.caption):t.label;
   if(observed!==e[field])failureFields.push({metric:k,field,expected:e[field],observed:t[field]});
  }
 }
 if(failureFields.length)return finish('BLOCKED','ADSRC_METRIC_CHANGED_DURING_LAYOUT_READINESS');
 const geometricallySame=anchor&&Object.keys(wanted).every(k=>qaClose(anchor.tiles[k].rect,s.tiles[k].rect))&&JSON.stringify(anchor.viewport)===JSON.stringify(s.viewport);
 const eligible=s.document_complete&&s.fonts_loaded&&qaGeometryAnimations(nodes)===0;
 if(eligible&&geometricallySame)streak++;else{if(anchor&&!geometricallySame)changes++;anchor=s;streak=eligible?1:0;}
 if(streak>=3)return finish('PASS',null);
 if(performance.now()-began>=8000)return finish('BLOCKED','ADSRC_CAPTURE_LAYOUT_NOT_STABLE');
 raf=requestAnimationFrame(tick);
}
timer=setTimeout(()=>finish('BLOCKED','ADSRC_CAPTURE_LAYOUT_NOT_STABLE'),8000);raf=requestAnimationFrame(tick);
"""

CAPTURE_BEGIN = CAPTURE_READ_HELPERS + r"""
const wanted=arguments[0],key=arguments[1],refresh=arguments[2]===true;
if(window.__qa7417ADSRCCapture)return {status:'BLOCKED',reason:'ADSRC_CAPTURE_GUARD_ALREADY_ACTIVE'};
const old=window.__qa7417ADSRCNodes||{},located=qaLocate(wanted);
const nodes=refresh?Object.fromEntries(Object.keys(wanted).map(k=>[k,old[k]?.isConnected?old[k]:located[k]])):(window.__qa7417ADSRCNodes||located),before=qaSnapshot(nodes,wanted),r=before.tiles[key]?.rect;
const clip=qaFinite(r)?{x:r.x+2,y:r.y+2,width:r.width-4,height:r.height-4}:null;
const initial=qaPrivacy(before,nodes,key,clip);
if(!initial.safe)return {status:'BLOCKED',reason:'ADSRC_CAPTURE_PRIVACY_PRECHECK',before,clip,privacy:initial};
const guard={nodes,key,wanted,clip,before,last:before,count:0,mutation_count:0,violations:new Set(),geometry_changed:false,viewport_changed:false,transient_fields:new Set(),raf:null,observer:null};
function sample(){const s=qaSnapshot(nodes,wanted);guard.count++;guard.last=s;for(const reason of qaPrivacy(s,nodes,key,clip).reasons)guard.violations.add(reason);
 if(JSON.stringify(s.viewport)!==JSON.stringify(before.viewport)){guard.viewport_changed=true;guard.violations.add('VIEWPORT_CHANGED');}
 if(!qaClose(before.tiles[key].rect,s.tiles[key].rect))guard.geometry_changed=true;
 for(const field of ['label','value','caption'])if(before.tiles[key][field]!==s.tiles[key][field])guard.transient_fields.add(field);
}
function inspect(records){guard.mutation_count+=records.length;
 for(const m of records){
  const tile=nodes[key],target=m.target.nodeType===Node.ELEMENT_NODE?m.target:m.target.parentElement;
  if(!tile||!target||!(tile===target||tile.contains(target))){guard.violations.add('OUTSIDE_MUTATION_DURING_CAPTURE');continue;}
  if(m.type==='characterData'&&!qaRawSafe(m.oldValue))guard.violations.add('UNSAFE_TRANSIENT_TEXT');
  if(m.type==='childList')for(const removed of m.removedNodes){if(!qaRawSafe(removed.textContent))guard.violations.add('UNSAFE_REMOVED_CONTENT');}
 }
 if(records.length)sample();
}
guard.observer=new MutationObserver(inspect);guard.observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,characterData:true,characterDataOldValue:true});
guard.sample=sample;guard.inspect=inspect;
function tick(){sample();guard.raf=requestAnimationFrame(tick);}guard.raf=requestAnimationFrame(tick);
Object.defineProperty(window,'__qa7417ADSRCCapture',{value:guard,configurable:true});
return {status:'PASS',before,clip,privacy:initial};
"""

CAPTURE_END = CAPTURE_READ_HELPERS + r"""
const g=window.__qa7417ADSRCCapture;if(!g)return {status:'BLOCKED',reason:'ADSRC_CAPTURE_GUARD_MISSING'};
g.inspect(g.observer.takeRecords());g.sample();g.observer.disconnect();cancelAnimationFrame(g.raf);delete window.__qa7417ADSRCCapture;
return {status:'PASS',after:g.last,observations:g.count,mutation_count:g.mutation_count,
 privacy:{safe:g.violations.size===0,reasons:Array.from(g.violations)},geometry_changed:g.geometry_changed,
 viewport_changed:g.viewport_changed,transient_changed_fields:Array.from(g.transient_fields)};
"""


def _metric_changes(before, after):
    changes = []
    for field in ('label', 'value', 'caption'):
        if before.get(field) != after.get(field):
            changes.append({'field': field, 'before': before.get(field), 'after': after.get(field),
                            'fails_strict_comparison': True})
    a, b = before.get('rect') or {}, after.get('rect') or {}
    for field in ('x', 'y', 'width', 'height'):
        av, bv = a.get(field), b.get(field)
        if av != bv:
            delta = bv - av if type(av) in (int, float) and type(bv) in (int, float) else None
            changes.append({'field': 'rect.' + field, 'before': av, 'after': bv, 'delta_css_px': delta,
                            'fails_strict_comparison': delta is None or abs(delta) >= CAPTURE_TOLERANCE})
    for field in ('present', 'text_allowed', 'contents_metric_only'):
        if field in after and after.get(field) is not True:
            changes.append({'field': field, 'before': before.get(field, True), 'after': after.get(field),
                            'fails_strict_comparison': True})
    return changes


def _png_dimensions(raw):
    _need(raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw) >= 24 and raw[12:16] == b'IHDR', 'ADSRC_SCREENSHOT_PNG')
    width, height = int.from_bytes(raw[16:20], 'big'), int.from_bytes(raw[20:24], 'big')
    _need(1 <= width <= 2000 and 1 <= height <= 1000, 'ADSRC_SCREENSHOT_PIXEL_SCOPE')
    return {'width': width, 'height': height}


def _capture_one(staff, result, destination, key, phase, reference, refresh=False):
    row = {'metric': key, 'phase': phase, 'status': 'BLOCKED', 'started_utc': _now(),
           'reference': reference, 'geometry_tolerance_css_px': CAPTURE_TOLERANCE,
           'capture_beyond_viewport': False, 'native_clip_inset_css_px': CAPTURE_INSET,
           'raw_png_persisted': False, 'raw_png_withheld': True, 'image_validation_passed': False}
    result.setdefault('capture_diagnostics', []).append(row)
    raw = None
    begin = end = None
    operation = 'CAPTURE_BEGIN'
    try:
        begin = staff.js(CAPTURE_BEGIN, TILES, key, refresh)
        row['precheck'] = begin
        before = begin.get('before', {}).get('tiles', {}).get(key, {})
        row['before'] = before
        row['reference_to_before_changes'] = _metric_changes(reference, before)
        _need(begin.get('status') == 'PASS', begin.get('reason') or 'ADSRC_CAPTURE_PRIVACY_PRECHECK')
        operation = 'PAGE_CAPTURE_SCREENSHOT'
        response = staff.cdp('Page.captureScreenshot', {'format': 'png', 'fromSurface': True,
                             'captureBeyondViewport': False, 'clip': dict(begin['clip'], scale=1)})
        operation = 'PNG_ENVELOPE_AND_CLIP_DIMENSIONS'
        encoded = response.get('data')
        _need(isinstance(encoded, str) and len(encoded) < 2 * 1024 * 1024, 'ADSRC_SCREENSHOT_BOUND')
        raw = base64.b64decode(encoded, validate=True)
        row['pixel_dimensions'] = _png_dimensions(raw)
        _need(all(abs(row['pixel_dimensions'][axis] - begin['clip'][axis]) <= 1
                  for axis in ('width', 'height')), 'ADSRC_SCREENSHOT_CLIP_DIMENSIONS')
        row['image_validation_passed'] = True
        del encoded, response
    except Exception as error:
        row['reason'] = _label(error)
        row['error_type'] = type(error).__name__
        row['failed_operation'] = operation
        # A malformed or mis-sized CDP response must never reach disk, even
        # when the subsequent DOM-only privacy check happens to pass.
        raw = None
    finally:
        if begin and begin.get('status') == 'PASS':
            try:
                end = staff.js(CAPTURE_END, TILES)
                row['postcheck'] = end
                if end.get('status') != 'PASS':
                    row.setdefault('reason', 'ADSRC_CAPTURE_GUARD_MISSING')
            except Exception as error:
                row.setdefault('reason', 'ADSRC_CAPTURE_GUARD_READ_FAILED')
                row['postcheck_error_type'] = type(error).__name__
                row['postcheck_failed_operation'] = 'CAPTURE_END'
        if end and end.get('status') == 'PASS':
            after = end['after']['tiles'][key]
            row['after'] = after
            row['before_to_after_changes'] = _metric_changes(row.get('before', {}), after)
            row['reference_to_after_changes'] = _metric_changes(reference, after)
            safe = bool(end.get('privacy', {}).get('safe')) and bool(begin.get('privacy', {}).get('safe'))
            if raw is not None and row['image_validation_passed'] and safe:
                name = 'ADSRC-' + key + '-' + phase + '.png'
                (destination / name).write_bytes(raw)
                receipt = {'file': name, 'bytes': len(raw), 'sha256': _hash(raw), 'metric': key, 'phase': phase,
                           'native_clip_only': True, 'full_page_written': False,
                           'contains_only_validated_synthetic_source_card': True, 'capture_beyond_viewport': False,
                           'diagnostic_only': True}
                row.update(raw_png_persisted=True, raw_png_withheld=False, screenshot=receipt)
                result['screenshots'].append(receipt)
            else:
                row['withholding_reason'] = 'PRIVACY_GUARD_FAILED' if row['image_validation_passed'] else 'IMAGE_VALIDATION_FAILED'
            changes = row['reference_to_before_changes'] + row['reference_to_after_changes'] + row['before_to_after_changes']
            if any(c['fails_strict_comparison'] for c in changes) or end.get('geometry_changed') or end.get('transient_changed_fields'):
                row.setdefault('reason', 'ADSRC_METRIC_CHANGED_DURING_CAPTURE')
            if end.get('viewport_changed'):
                row.setdefault('reason', 'ADSRC_VIEWPORT_CHANGED_DURING_CAPTURE')
            if not safe:
                row.setdefault('reason', 'ADSRC_CAPTURE_PRIVACY_GUARD_FAILED')
        else:
            row['withholding_reason'] = 'NO_COMPLETE_POST_CAPTURE_SAFETY_EVIDENCE'
        raw = None
        row['changed_fields'] = sorted({change['field'] for name in (
            'reference_to_before_changes', 'reference_to_after_changes', 'before_to_after_changes')
            for change in row.get(name, [])})
        row['finished_utc'] = _now()
        if not row.get('reason') and row['raw_png_persisted']:
            row['status'] = 'PASS'
    return row



def _capture_readiness_failure(staff, result, destination, readiness, expected):
    failures = readiness.get('failure_fields', [])
    key = next((f.get('metric') for f in failures if f.get('metric') in TILES), None)
    last = readiness.get('last') or {}
    tiles = last.get('tiles') or {}
    if key is None:
        key = next((k for k in TILES if tiles.get(k, {}).get('present')), 'source-card')
    item = tiles.get(key) or {}
    rect = item.get('rect') or {}
    safe_bounds = set(rect) == {'x', 'y', 'width', 'height'} and all(
        type(v) in (int, float) and math.isfinite(v) for v in rect.values())
    receipt = {'original_failure_preserved': readiness.get('reason') or 'ADSRC_CAPTURE_LAYOUT_NOT_STABLE',
               'metric': key, 'status': 'NOT_ATTEMPTED', 'readiness_repeated': False,
               'can_promote_result_to_pass': False}
    result['readiness_capture'] = receipt
    result['capture_failed_metric'] = key
    result['capture_failed_phase'] = 'layout_readiness'
    if not (safe_bounds and item.get('present') and item.get('text_allowed') and item.get('contents_metric_only')):
        receipt['withholding_reason'] = 'READINESS_HAS_NO_CONFIRMED_SAFE_METRIC_BOUNDS_AND_CONTENT'
        return receipt
    reference = dict(expected[key], rect=rect)
    before = _capture_one(staff, result, destination, key, 'readiness-before', reference, refresh=True)
    after = _capture_one(staff, result, destination, key, 'readiness-after', reference, refresh=True)
    receipt.update(status='DIAGNOSTIC_ATTEMPTED', phases=[before['status'], after['status']],
                   safe_pngs_persisted=sum(row['raw_png_persisted'] for row in (before, after)))
    if not receipt['safe_pngs_persisted']:
        receipt['withholding_reason'] = 'NATIVE_CAPTURE_PRIVACY_OR_IMAGE_VALIDATION_DID_NOT_PASS'
    return receipt


def run_adsrc_probe(customer, authenticated_staff_after_publication, runtime, database, report, out):
    """One native draft and publication, then a newly authenticated moderator."""
    _need(re.fullmatch(r'[a-z0-9_]{5,64}', database) is not None, 'ADSRC_DATABASE_SCOPE')
    destination = Path(out)
    result = {'schema': 'viksale.qa7417.adsrc.native-browser/v1', 'status': 'BLOCKED',
        'task_id': 'QA74-17', 'candidate_commit': CANDIDATE_COMMIT,
        'base_candidate_tree_sha256': CANDIDATE_TREE, 'started_at_utc': _now(),
        'steps': [], 'screenshots': [], 'native_requests': [], 'probe_sql_writes': 0,
        'manual_source_write': False, 'native_writer_called_directly': False,
        'prepared_sessions': False, 'authentication_policy_changed': False,
        'browser_form_ui_claim': False, 'native_api_submission_from_authenticated_browser': True,
        'publication_attempt_limit': 1, 'automatic_retries': 0, 'moderation_approval_claim': False,
        'ACT_repeated': False, 'GROWTH_repeated': False, 'cache_cleared_by_probe': False,
        'capture_status': 'NOT_ATTEMPTED_PRECONDITIONS_NOT_REACHED',
        'screenshot_privacy': 'EXACT_SYNTHETIC_SOURCE_CARD_ONLY_NO_RAW_IP_FULL_HMAC_OR_SECRET'}
    report['adsrc_native'] = result

    def step(name, fn):
        row = {'step': name, 'status': 'BLOCKED', 'attempted': True, 'started_utc': _now()}
        result['steps'].append(row)
        report.setdefault('steps', []).append(row)
        try:
            value = fn()
            row.update(status='PASS', facts=value)
            return value
        except Exception as error:
            row['reason'] = _label(error)
            row['error_type'] = type(error).__name__
            if isinstance(error, BusinessMismatch):
                row['status'] = 'FAIL'
                if error.comparison is not None:
                    row['comparison'] = error.comparison
                raise BusinessMismatch(row['reason'], error.comparison) from None
            raise RuntimeError(row['reason']) from None
        finally:
            row['finished_utc'] = _now()

    try:
        def preconditions():
            source_map = json.loads((Path(__file__).parent / 'SOURCE-MAP.json').read_bytes())
            pins = {**PINS, **{x['path']: x['sha256'] for x in source_map['additional_originals']}}
            _need(all(runtime.source_pins.get(k) == v for k, v in pins.items()), 'ADSRC_CHAIN_SOURCE_PINS')
            _need(report['sources']['candidate_tree_sha256'] == CANDIDATE_TREE
                  and report['source_attachment']['base_141_all_exact'] is True, 'ADSRC_BASE_PIN')
            flags = _select(runtime, database,
                "SELECT COALESCE((SELECT LOWER(CAST(v AS CHAR)) FROM vs_settings WHERE k='feature.dash.enabled'),'ABSENT'),"
                "COALESCE((SELECT LOWER(CAST(v AS CHAR)) FROM vs_settings WHERE k='feature.dash.sus_min'),'ABSENT')").strip().split('\t')
            _need(len(flags) == 2 and flags[0] in ('1', 'true', 'on', 'yes')
                  and flags[1] == 'ABSENT', 'ADSRC_EXISTING_BOOLEAN_FEATURE_CONTRACT')
            counts = _counts(runtime, database)
            _need(all(counts[k] == 0 for k in ('ads', 'drafts', 'ext', 'source_rows', 'publication_consents', 'source_today')),
                  'ADSRC_ZERO_NATIVE_EVENT_BASELINE')
            result['zero_baseline'] = counts
            return {'source_pins_verified': len(pins), 'base_141_unchanged': True,
                    'additional_originals': 8, 'zero_native_event_rows': counts,
                    'dash_enabled_native_boolean': True, 'sus_min_native_boolean': False,
                    'native_effective_minimum': 0, 'feature_values_changed': False,
                    'cache_table_present': False, 'cache_absent_fallback': 'NATIVE_VSDCACHE_CATCH_AND_COMPUTE'}
        step('ADSRC_SOURCE_PINS_AND_ZERO_EVENT_BASELINE', preconditions)

        def schema_request():
            response = _http(customer, '/api/v7/lk/addad/schema?category_id=741302', None, result)
            _need(response.get('schema') == {'category_id': CATEGORY, 'kind': 'goods', 'fields_count': 0, 'location': 'goods'},
                  'ADSRC_NATIVE_GOODS_SCHEMA')
            return response
        step('ADSRC_NATIVE_SCHEMA_THROUGH_EXISTING_ROUTE', schema_request)

        def photo_request():
            _need(_select(runtime, database, 'SELECT COUNT(*) FROM vs_addad_photos').strip() == '0',
                  'ADSRC_ZERO_PHOTO_BASELINE')
            response = _http(customer, '/api/v7/lk/addad/photo', photo_multipart(runtime), result)
            photo = response.get('photo', {})
            receipt = photo_correlate(runtime, database, photo.get('id'), photo.get('url'), select=_select, business=_business)
            _business(_select(runtime, database, 'SELECT COUNT(*) FROM vs_addad_photos').strip() == '1',
                      'ADSRC_EXACT_ONE_NATIVE_PHOTO')
            after = _counts(runtime, database)
            _business(all(after[k] == 0 for k in ('ads','drafts','ext','source_rows','publication_consents','source_today')),
                      'ADSRC_PHOTO_HAS_NOT_CREATED_LISTING_OR_SOURCE')
            result['photo_upload'] = receipt
            return {'response': response, 'owned_photo': receipt, 'automatic_retries': 0}
        step('ADSRC_ONE_NATIVE_MULTIPART_PHOTO_POST', photo_request)

        def draft_request():
            data = dict(DRAFT_DATA, photos=[{'id': result['photo_upload']['photo_id'], 'rot': 0}])
            response = _http(customer, '/api/v7/lk/addad/draft', {'data': data}, result)
            draft = response.get('draft', {})
            _business(type(draft.get('id')) is int and 0 < draft['id'] < 2 ** 53
                  and draft.get('saved_at_present') is True and draft.get('revision_present') is True,
                  'ADSRC_NATIVE_DRAFT_RESPONSE')
            draft_id = draft['id']
            row = _select(runtime, database,
                f"SELECT id,user_id,listing_id IS NULL,kind,JSON_VALID(data),JSON_UNQUOTE(JSON_EXTRACT(data,'$.category_id')) FROM vs_addad_drafts WHERE id={draft_id}").strip().split('\t')
            _business(row == [str(draft_id), '32002', '1', 'draft', '1', '741302'], 'ADSRC_NATIVE_OWNED_DRAFT')
            counts = _counts(runtime, database)
            _business(counts['drafts'] == 1 and all(counts[k] == 0 for k in ('ads', 'ext', 'source_rows', 'publication_consents', 'source_today')),
                  'ADSRC_DRAFT_HAS_NOT_PUBLISHED_OR_SEEDED_SOURCE')
            photo = result['photo_upload']
            photo_correlate(runtime, database, photo['photo_id'], photo['url'], select=_select, business=_business)
            photo_json = _select(runtime, database,
                f"SELECT JSON_LENGTH(JSON_EXTRACT(data,'$.photos')),JSON_UNQUOTE(JSON_EXTRACT(data,'$.photos[0].id')),JSON_UNQUOTE(JSON_EXTRACT(data,'$.photos[0].rot')) FROM vs_addad_drafts WHERE id={draft_id}").strip().split('\t')
            _business(photo_json == ['1',str(photo['photo_id']),'0'], 'ADSRC_DRAFT_OWNS_THE_SAME_PHOTO')
            result['draft_id'] = draft_id
            result['before_publication'] = counts
            return {'response': response, 'owned_draft_id': draft_id, 'user_id': UID,
                    'data_json_valid': True, 'photos': 1, 'photo_id': photo['photo_id'], 'location_mode': 'goods',
                    'contact': 'chat', 'publication_consent_input': True,
                    'payload_sha256': _hash(json.dumps({'data': data}, ensure_ascii=False,
                                                      separators=(',', ':')).encode()),
                    'counts': counts}
        step('ADSRC_ONE_NATIVE_DRAFT_POST', draft_request)

        def publish_request():
            response = _http(customer, '/api/v7/lk/addad/publish', {'draft_id': result['draft_id']}, result)
            published = response.get('published', {})
            result['actual_publication_response'] = published
            _business(type(published.get('id')) is int and 0 < published['id'] < 2 ** 53
                  and published.get('status') == 'moderation' and published.get('edited') is False
                  and published.get('duplicate') is False and published.get('duplicate_present') is False
                  and published.get('url') == '/account/ads/' and published.get('term_starts') == 'after_approval'
                  and published.get('consent_version') == '2026-10-10', 'ADSRC_NATIVE_NEW_MODERATION_RESPONSE')
            result['ad_id'] = published['id']
            return response
        step('ADSRC_ONE_NATIVE_PUBLICATION_POST', publish_request)

        def correlate():
            counts = _counts(runtime, database)
            before = result['before_publication']
            _need(counts['moscow_day'] == before['moscow_day'] == result['zero_baseline']['moscow_day'],
                  'ADSRC_MOSCOW_DAY_CHANGED')
            _business(all(counts[k] == 1 for k in ('ads', 'drafts', 'ext', 'source_rows', 'publication_consents', 'source_today')),
                  'ADSRC_EXACT_NATIVE_ONE_EVENT_COUNTS')
            correlation = _correlation(runtime, database, result['draft_id'], result['ad_id'])
            _business(before['server_unix'] <= correlation['ad_created_unix'] <= correlation['source_created_unix'] <= counts['server_unix'],
                  'ADSRC_CREATED_TIMES_IN_NATIVE_REQUEST_WINDOW')
            photo = result['photo_upload']
            result['photo_publication'] = photo_correlate(runtime, database, photo['photo_id'], photo['url'],
                                                        listing_id=result['ad_id'], select=_select, business=_business)
            result['native_row_correlation'] = correlation
            result['sql_groups'] = _groups(runtime, database)
            result['sql_after_publication'] = counts
            result['native_publication_trace'] = _native_trace(runtime)
            return {'counts': counts, 'row_correlation': correlation, 'groups': result['sql_groups'],
                    'request_call_chain': result['native_publication_trace'],
                    'postcommit_hook_source': 'api/v7/lk-addad.php:88-95',
                    'direct_hook_call': False, 'direct_source_insert': False}
        step('ADSRC_NATIVE_COMMITTED_ROW_SOURCE_AND_CALL_CHAIN', correlate)

        staff = authenticated_staff_after_publication()
        _need(customer is not staff and customer.private != staff.private, 'ADSRC_DISTINCT_NATIVE_PROFILES')
        step('ADSRC_NATIVE_P59_TODAY_REQUEST', lambda: _today(staff, result, result['sql_groups']))

        def dom_and_capture():
            groups = result['sql_groups']
            uid_caption = 'ID 32002 · ' + MASKED_NAME
            net_caption = 'Сеть ' + groups['network']['net'] + ' · аккаунтов: 1'
            expected = {'title': CARD_TITLE, 'uid_caption': uid_caption, 'net_caption': net_caption,
                        'net_prefix': groups['network']['net'],
                        'value': '1объявл.|1объявл.', 'caption': uid_caption + ' | ' + net_caption}
            dom = staff.js(DOM_SOURCE_CARD, expected)
            result['native_dom_card'] = dom
            _business(dom.get('status') == 'PASS' and dom.get('heading') == CARD_TITLE
                  and dom.get('role') == 'moderator' and dom.get('path') == '/admin2/', 'ADSRC_SQL_API_DOM_SEMANTIC_EQUALITY')
            _need(staff.js(r'''if(Object.prototype.hasOwnProperty.call(window,'__qa7417ExpectedCard'))return false;
Object.defineProperty(window,'__qa7417ExpectedCard',{value:Object.freeze(arguments[0]),writable:false});
const cards=Array.from(document.querySelectorAll('section.vd-card')).filter(c=>c.getAttribute('aria-label')===arguments[0].title);
if(cards.length!==1)return false;cards[0].scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});return true;''', expected) is True,
                  'ADSRC_CAPTURE_EXACT_NATIVE_CARD_SCOPE')
            ready_expected = {'source-card': {'label': CARD_TITLE, 'value': expected['value'], 'caption': expected['caption']}}
            readiness = staff.async_js(LAYOUT_READY, TILES, ready_expected)
            result['capture_readiness'] = readiness
            if readiness.get('status') != 'PASS':
                _capture_readiness_failure(staff, result, destination, readiness, ready_expected)
                result['capture_status'] = 'BLOCKED_LAYOUT_READINESS'
                raise RuntimeError(readiness.get('reason') or 'ADSRC_CAPTURE_LAYOUT_NOT_STABLE')
            reference = readiness['last']['tiles']['source-card']
            before = _capture_one(staff, result, destination, 'source-card', 'before', reference)
            after = _capture_one(staff, result, destination, 'source-card', 'after', reference, refresh=True)
            result['capture_status'] = 'PASS' if before['status'] == after['status'] == 'PASS' else 'BLOCKED'
            _need(before['status'] == after['status'] == 'PASS', 'ADSRC_NATIVE_CARD_CAPTURE_NOT_PASS')
            return {'source_groups': 2, 'uid_group_count': 1, 'network_group_count': 1,
                    'native_dom_equals_api_equals_sql': True, 'native_card_screenshots': len(result['screenshots']),
                    'geometry_tolerance_css_px': CAPTURE_TOLERANCE, 'native_dom_modified': False,
                    'synthetic_masked_name_only': True, 'native_four_hex_network_prefix_only': True}
        step('ADSRC_SQL_API_NATIVE_CARD_AND_SAFE_CAPTURE', dom_and_capture)

        def after_check():
            counts = _counts(runtime, database)
            _business(counts['moscow_day'] == result['sql_after_publication']['moscow_day']
                  and all(counts[k] == 1 for k in ('ads', 'drafts', 'ext', 'source_rows', 'publication_consents', 'source_today')),
                  'ADSRC_FINAL_NATIVE_ONE_EVENT_COUNT')
            _business(_groups(runtime, database) == result['sql_groups'], 'ADSRC_SOURCE_GROUPS_CHANGED')
            correlation = _correlation(runtime, database, result['draft_id'], result['ad_id'])
            _business(correlation == result['native_row_correlation'], 'ADSRC_NATIVE_CORRELATION_CHANGED')
            photo = result['photo_upload']
            final_photo = photo_correlate(runtime, database, photo['photo_id'], photo['url'],
                                          listing_id=result['ad_id'], select=_select, business=_business)
            _business(final_photo == result['photo_publication']
                      and _select(runtime, database, 'SELECT COUNT(*) FROM vs_addad_photos').strip() == '1',
                      'ADSRC_FINAL_PHOTO_RELATION_CHANGED')
            events = _native_trace(runtime)
            staff.drain()
            all_today = [row for row in staff.net.values()
                         if row.get('path') == API and row.get('method') == 'GET' and row.get('action') == 'today']
            result['today_request_boundary']['observed_total_after_scenario'] = len(all_today)
            _need(len(all_today) == 1, 'ADSRC_EXACT_ONE_NATIVE_TODAY_REQUEST')
            posts = [row for row in runtime.http if row.get('method') == 'POST'
                     and row.get('path') in ('/api/v7/lk/addad/photo', '/api/v7/lk/addad/draft', '/api/v7/lk/addad/publish')]
            _need(len(posts) == 3 and [row['path'] for row in posts] == [
                '/api/v7/lk/addad/photo', '/api/v7/lk/addad/draft', '/api/v7/lk/addad/publish'] and all(row.get('status') == 200 for row in posts),
                'ADSRC_SINGLE_PUBLICATION_NO_RETRY')
            result['sql_final'] = counts
            return {'counts': counts, 'native_publication_requests': 1, 'draft_requests': 1, 'photo_requests': 1,
                    'automatic_retries': 0, 'source_rows_manually_inserted': 0,
                    'call_chain_events': len(events), 'modification_or_approval_requests': 0}
        step('ADSRC_FINAL_SOURCE_IMMUTABILITY_AND_SINGLE_SUBMIT', after_check)
        result['status'] = 'PASS_NATIVE_ADSRC_TO_P59_SYNTHETIC_ONLY'
    except Exception as error:
        result['reason'] = _label(error)
        result['error_type'] = type(error).__name__
        result['status'] = 'FAIL' if isinstance(error, BusinessMismatch) else 'BLOCKED'
    finally:
        result['finished_at_utc'] = _now()
        from qa748_case_helpers import safe_report
        (destination / 'ADSRC-NATIVE-RESULT.json').write_bytes(safe_report(result))
    return result


