"""QA74-12 ACT: observe existing native event -> SQL -> P59 response -> widgets.

Called only after root's immutable customer_login and staff_login helpers.
No authentication/session injection, native-function call, SQL write, fetch,
UA override, clock patch, cache clear, fixed sleep or full-suite repetition.
"""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

CANDIDATE_COMMIT = '869d56919c50f5c4c6a6ab443ed977cff8d6d767'
CANDIDATE_TREE = 'b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71'
API = '/admin2/api/dash'
EXCLUDED_UA = re.compile(r'bot|crawl|spider|slurp|headless|curl|wget|python|monitor|preview', re.I)
PINS = {
    'bootstrap.php': 'bd2e682af2a5d2f3923d5d9a2d6b72b39fadf4e50852eeb18b301ee5306b3ea3',
    'index.php': '3c5bf4e7507b0663473fa7c6bbae3f634740cfdd5cb884b19dcda9e8c4f0b21a',
    'lib/dash/VsDash.php': 'e54b5613f649841abcfcf986155163178a2f4d3f56dd017a0c58068746845571',
    'lib/dash/config59.php': 'c77bb9248add8906940a8069303c1735ab8d33625f1709789ec79a09b5699204',
    'lib/dash/VsDashAccess.php': '4ea9e43cf979426e64b31873b3dc0d35a45161e2c84b0982c2335e1543b11b18',
    'api/v7/admin-dash.php': '6137750eeba161ea53769ac4a7a90c040645ff1582e320218ad0dca195e5c9f0',
    'admin2/index.php': '8e1259ecb899fa268e46ed30f546e54c3f47299b0e1310f983b0b7b5ca6d23e0',
    'admin2/_layout.php': 'db2f089bbcd7d50dbf446c8104f5de2ab4c7e8596f203c046559b9449d25d697',
    'admin2/assets/vs-dash.min.js': 'c9382ff4980ac7e5cd8d06a637bb8fe7a4c3411a8372da4cc7d6b79016961d23',
}
OTHER_UNAVAILABLE = ('ads_today', 'ads_moder', 'orders_today', 'ads_by_hour', 'clicks',
                     'avg_time_sec', 'suspicious', 'problems')
TILES = {
    'online': 'Сейчас на сайте',
    'guests': 'Гостей без регистрации',
    'users_in_today': 'Зашли в кабинет',
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _need(ok, code):
    if not ok:
        raise RuntimeError(code)


def _hash(raw):
    return hashlib.sha256(raw).hexdigest()


def _label(error):
    value = str(error)
    return value if isinstance(error, RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}', value) else 'ACT_BOUNDED_PROBE_FAILURE'


def _sql_counts(runtime, database):
    # Scalar subqueries share this statement's server clock/day. No row key,
    # HMAC, session ID, salt, address or credential enters the projection.
    sql = """SELECT UNIX_TIMESTAMP(),DATE_FORMAT(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00'),'%Y-%m-%d'),
      (SELECT COUNT(*) FROM vs_dash_online WHERE last_seen>UNIX_TIMESTAMP()-300),
      (SELECT COUNT(*) FROM vs_dash_online WHERE last_seen>UNIX_TIMESTAMP()-300 AND is_user=0),
      (SELECT COUNT(*) FROM vs_dash_online WHERE last_seen>UNIX_TIMESTAMP()-300 AND is_user=1),
      (SELECT COUNT(*) FROM vs_dash_seen_day WHERE day=DATE(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00'))),
      (SELECT COUNT(*) FROM vs_dash_seen_day WHERE day=DATE(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00')) AND user_id=32002),
      (SELECT COUNT(*) FROM vs_dash_seen_day WHERE day=DATE(CONVERT_TZ(UTC_TIMESTAMP(),'+00:00','+03:00')) AND user_id<>32002),
      (SELECT COUNT(*) FROM vs_dash_online),(SELECT COUNT(*) FROM vs_dash_seen_day)"""
    try:
        raw = runtime.admin(sql, database=database)
    except Exception:
        raise RuntimeError('ACT_SYNTHETIC_SQL_READ_FAILED') from None
    cols = str(raw).strip().split('\t')
    _need(len(cols) == 10 and re.fullmatch(r'\d{4}-\d{2}-\d{2}', cols[1]) is not None, 'ACT_SQL_PROJECTION_SHAPE')
    _need(all(re.fullmatch(r'[0-9]{1,12}', x) for i, x in enumerate(cols) if i != 1), 'ACT_SQL_PROJECTION_TYPES')
    keys = ('server_unix', 'moscow_day', 'total', 'guests', 'users', 'seen_today',
            'seen_customer', 'seen_other', 'all_online_rows', 'all_seen_rows')
    return dict(zip(keys, [x if i == 1 else int(x) for i, x in enumerate(cols)]))


def _public_events(runtime):
    raw = Path(runtime.trace_path).read_bytes()
    _need(len(raw) <= 2 * 1024 * 1024, 'ACT_NATIVE_TRACE_BOUND')
    events = [json.loads(line) for line in raw.splitlines()]
    found = []
    for ordinal, row in enumerate(events):
        if (row.get('event') == 'HTTP_FINISH' and row.get('path') == '/market/'
                and row.get('status') == 200 and row.get('customer_authenticated') is True):
            included = row.get('included_source_paths', [])
            required = ('index.php', 'bootstrap.php', 'lib/dash/VsDash.php', 'lib/dash/config59.php')
            _need(all(x in included for x in required), 'ACT_PUBLIC_NATIVE_INCLUDES')
            _need(row.get('source_pins_match') is True and row.get('unknown_includes') == 0
                  and row.get('fatal_type') is None and row.get('sapi') != 'cli', 'ACT_PUBLIC_NATIVE_SOURCE_GUARD')
            found.append({'trace_ordinal': ordinal, 'path': '/market/', 'status': 200,
                          'customer_authenticated': True, 'sapi': row.get('sapi'),
                          'source_pins_match': True, 'required_includes': list(required)})
    return found


def _state_projection(body):
    _need(isinstance(body, dict) and 'error' not in body, 'ACT_TODAY_NATIVE_BODY')
    online = body.get('online')
    states = body.get('data_status')
    _need(isinstance(online, dict) and isinstance(states, dict), 'ACT_TODAY_CONTRACT')
    _need(all(type(online.get(k)) is int and online[k] >= 0 for k in ('total', 'guests', 'users')),
          'ACT_TODAY_ONLINE_INTEGER_CONTRACT')
    _need(type(body.get('users_in_today')) is int and body['users_in_today'] >= 0,
          'ACT_TODAY_SEEN_INTEGER_CONTRACT')
    _need(states.get('online') == 'ok' and states.get('users_in_today') == 'ok', 'ACT_TODAY_ACT_STATUS')
    _need(all(states.get(k) == 'unavailable' for k in OTHER_UNAVAILABLE), 'ACT_OTHER_EIGHT_UNAVAILABLE')
    _need(states.get('reg_today') == 'ok', 'ACT_PREVIOUS_REG_TODAY_STATUS_PRESERVED')
    _need(all(body.get(k) is None for k in ('ads_today', 'ads_moder', 'orders_today', 'ads_by_hour', 'avg_time_sec')),
          'ACT_OTHER_NULLS_PRESERVED')
    _need(isinstance(body.get('clicks'), dict) and body['clicks'].get('total') is None,
          'ACT_CLICK_UNAVAILABLE_NOT_ZERO')
    return {'online': {k: online[k] for k in ('total', 'guests', 'users')},
            'users_in_today': body['users_in_today'],
            'data_status': {k: states[k] for k in ('online', 'users_in_today', 'reg_today', *OTHER_UNAVAILABLE)},
            'other_unavailable_count': 8, 'other_numeric_nulls_preserved': True}


CLICK_OBSERVER = r"""
if (Object.prototype.hasOwnProperty.call(window,'__qa7411ACTClick')) return false;
const state={count:0,trusted:false,t:null};
Object.defineProperty(window,'__qa7411ACTClick',{value:state,writable:false});
const onClick=function(event){
  const target=event.target&&event.target.closest&&event.target.closest('a.vd-item[data-key="today"]');
  if(!target)return;
  state.count++;state.trusted=event.isTrusted===true;state.t=performance.now();
  document.removeEventListener('click',onClick,true);
};
document.addEventListener('click',onClick,true);return true;
"""

TODAY_READY = r"""
const obs=window.__qa7411ACTClick;
const active=document.querySelector('a.vd-item[data-key="today"][aria-current="page"]');
const box=document.querySelector('.vd-today .vd-tiles');
if(!obs||obs.count!==1||!active||!box)return false;
const names=Array.from(box.querySelectorAll('.vd-tile__l')).map(e=>e.textContent.replace(/\s+/g,' ').trim());
if(!['Сейчас на сайте','Гостей без регистрации','Зашли в кабинет'].every(x=>names.includes(x)))return false;
return performance.getEntriesByType('resource').some(r=>{
  let u;try{u=new URL(r.name);}catch{return false;}
  return u.origin===location.origin&&u.pathname==='/admin2/api/dash'&&u.searchParams.get('action')==='today'&&r.startTime>=obs.t&&r.responseEnd>0;
});
"""

DOM_PROJECTION = r"""
const wanted=arguments[0], found={};
for(const tile of document.querySelectorAll('.vd-today .vd-tiles .vd-tile')){
  const label=tile.querySelector('.vd-tile__l'),value=tile.querySelector('.vd-tile__v'),caption=tile.querySelector('.vd-tile__s');
  if(!label||!value)continue;
  const name=label.textContent.replace(/\s+/g,' ').trim();
  const key=Object.keys(wanted).find(k=>wanted[k]===name);if(!key)continue;
  const r=tile.getBoundingClientRect();
  found[key]={label:name,value:value.textContent.trim(),caption:caption?caption.textContent.trim():'',
    rect:{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height}};
}
const obs=window.__qa7411ACTClick;
return {tiles:found,click:obs?{count:obs.count,trusted:obs.trusted,t:obs.t}:null,
  path:location.pathname,search:location.search,devicePixelRatio:devicePixelRatio,
  metric_scope_only:true,root_role:(document.querySelector('[data-vd-root]')||{}).dataset?.role||null};
"""


# QA74-12 capture-only helpers. Native DOM, viewport and application state remain unchanged.
CAPTURE_TOLERANCE = .25
CAPTURE_INSET = 2

CAPTURE_READ_HELPERS = r"""
const qaNorm=s=>String(s||'').replace(/\s+/g,' ').trim();
const qaNumeric=s=>/^(?:0|[1-9][0-9]{0,8})$/.test(String(s||'').replace(/[\s\u00a0\u202f]/g,''));
const qaCaption=s=>s==='за последние 5 минут'||s==='зарегистрированные, сегодня'||/^гостей (?:0|[1-9][0-9]{0,8}) · вошедших (?:0|[1-9][0-9]{0,8})$/.test(qaNorm(s));
const qaRect=e=>{const r=e.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height};};
const qaFinite=r=>r&&['x','y','width','height'].every(k=>Number.isFinite(r[k]))&&r.x>=0&&r.y>=0&&r.x<10000&&r.y<10000&&r.width>=1&&r.width<=2000&&r.height>=1&&r.height<=1000;
const qaViewport=()=>({width:innerWidth,height:innerHeight,client_width:document.documentElement.clientWidth,client_height:document.documentElement.clientHeight,
 scroll_x:scrollX,scroll_y:scrollY,dpr:devicePixelRatio,visual_width:visualViewport?visualViewport.width:innerWidth,
 visual_height:visualViewport?visualViewport.height:innerHeight,visual_x:visualViewport?visualViewport.offsetLeft:0,
 visual_y:visualViewport?visualViewport.offsetTop:0,visual_scale:visualViewport?visualViewport.scale:1});
const qaLocate=w=>{const out={};for(const key of Object.keys(w)){const hits=Array.from(document.querySelectorAll('.vd-today .vd-tiles .vd-tile')).filter(t=>qaNorm(t.querySelector('.vd-tile__l')?.textContent)===w[key]);if(hits.length===1)out[key]=hits[0];}return out;};
const qaRawSafe=s=>!qaNorm(s)||Object.values(arguments[0]).includes(qaNorm(s))||qaNumeric(s)||qaCaption(s);
function qaItem(tile,key,wanted){
 const empty={key,present:false,label:null,value:null,caption:null,rect:null,text_allowed:false,contents_metric_only:false,redacted_fields:[]};
 if(!tile||!tile.isConnected)return empty;
 const label=tile.querySelector('.vd-tile__l'),value=tile.querySelector('.vd-tile__v'),caption=tile.querySelector('.vd-tile__s');
 if(!label||!value||!caption)return empty;
 const raw={label:qaNorm(label.textContent),value:value.textContent.trim(),caption:caption.textContent.trim()};
 const allowed={label:Object.values(wanted).includes(raw.label),value:qaNumeric(raw.value),caption:qaCaption(raw.caption)};
 const item={key,present:true,rect:qaRect(tile),text_allowed:Object.values(allowed).every(Boolean),contents_metric_only:true,redacted_fields:[]};
 for(const field of ['label','value','caption']){item[field]=allowed[field]?raw[field]:null;if(!allowed[field])item.redacted_fields.push(field);}
 const leaves=[label,value,caption],walker=document.createTreeWalker(tile,NodeFilter.SHOW_TEXT);
 while(walker.nextNode()){const n=walker.currentNode;if(qaNorm(n.textContent)&&!leaves.some(e=>e.contains(n)))item.contents_metric_only=false;}
 if(tile.querySelector('input,textarea,select,img,picture,canvas,video,audio,iframe,object,embed,foreignObject'))item.contents_metric_only=false;
 for(const e of [tile,...tile.querySelectorAll('*')]){
  const cs=getComputedStyle(e);
  if(/url\s*\(/i.test(cs.backgroundImage||''))item.contents_metric_only=false;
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
Object.defineProperty(window,'__qa7412ACTNodes',{value:nodes,configurable:true});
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
 if(failureFields.length)return finish('BLOCKED','ACT_CAPTURE_LAYOUT_UNSAFE');
 for(const k of Object.keys(wanted)){
  const t=s.tiles[k],e=expected[k];
  for(const field of ['label','value','caption']){
   const observed=field==='value'?t.value.replace(/[\s\u00a0\u202f]/g,''):field==='caption'?qaNorm(t.caption):t.label;
   if(observed!==e[field])failureFields.push({metric:k,field,expected:e[field],observed:t[field]});
  }
 }
 if(failureFields.length)return finish('BLOCKED','ACT_METRIC_CHANGED_DURING_LAYOUT_READINESS');
 const geometricallySame=anchor&&Object.keys(wanted).every(k=>qaClose(anchor.tiles[k].rect,s.tiles[k].rect))&&JSON.stringify(anchor.viewport)===JSON.stringify(s.viewport);
 const eligible=s.document_complete&&s.fonts_loaded&&qaGeometryAnimations(nodes)===0;
 if(eligible&&geometricallySame)streak++;else{if(anchor&&!geometricallySame)changes++;anchor=s;streak=eligible?1:0;}
 if(streak>=3)return finish('PASS',null);
 if(performance.now()-began>=8000)return finish('BLOCKED','ACT_CAPTURE_LAYOUT_NOT_STABLE');
 raf=requestAnimationFrame(tick);
}
timer=setTimeout(()=>finish('BLOCKED','ACT_CAPTURE_LAYOUT_NOT_STABLE'),8000);raf=requestAnimationFrame(tick);
"""

CAPTURE_BEGIN = CAPTURE_READ_HELPERS + r"""
const wanted=arguments[0],key=arguments[1],refresh=arguments[2]===true;
if(window.__qa7412ACTCapture)return {status:'BLOCKED',reason:'ACT_CAPTURE_GUARD_ALREADY_ACTIVE'};
const old=window.__qa7412ACTNodes||{},located=qaLocate(wanted);
const nodes=refresh?Object.fromEntries(Object.keys(wanted).map(k=>[k,old[k]?.isConnected?old[k]:located[k]])):(window.__qa7412ACTNodes||located),before=qaSnapshot(nodes,wanted),r=before.tiles[key]?.rect;
const clip=qaFinite(r)?{x:r.x+2,y:r.y+2,width:r.width-4,height:r.height-4}:null;
const initial=qaPrivacy(before,nodes,key,clip);
if(!initial.safe)return {status:'BLOCKED',reason:'ACT_CAPTURE_PRIVACY_PRECHECK',before,clip,privacy:initial};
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
Object.defineProperty(window,'__qa7412ACTCapture',{value:guard,configurable:true});
return {status:'PASS',before,clip,privacy:initial};
"""

CAPTURE_END = CAPTURE_READ_HELPERS + r"""
const g=window.__qa7412ACTCapture;if(!g)return {status:'BLOCKED',reason:'ACT_CAPTURE_GUARD_MISSING'};
g.inspect(g.observer.takeRecords());g.sample();g.observer.disconnect();cancelAnimationFrame(g.raf);delete window.__qa7412ACTCapture;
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
    _need(raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw) >= 24 and raw[12:16] == b'IHDR', 'ACT_SCREENSHOT_PNG')
    width, height = int.from_bytes(raw[16:20], 'big'), int.from_bytes(raw[20:24], 'big')
    _need(1 <= width <= 2000 and 1 <= height <= 1000, 'ACT_SCREENSHOT_PIXEL_SCOPE')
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
        _need(begin.get('status') == 'PASS', begin.get('reason') or 'ACT_CAPTURE_PRIVACY_PRECHECK')
        operation = 'PAGE_CAPTURE_SCREENSHOT'
        response = staff.cdp('Page.captureScreenshot', {'format': 'png', 'fromSurface': True,
                             'captureBeyondViewport': False, 'clip': dict(begin['clip'], scale=1)})
        operation = 'PNG_ENVELOPE_AND_CLIP_DIMENSIONS'
        encoded = response.get('data')
        _need(isinstance(encoded, str) and len(encoded) < 2 * 1024 * 1024, 'ACT_SCREENSHOT_BOUND')
        raw = base64.b64decode(encoded, validate=True)
        row['pixel_dimensions'] = _png_dimensions(raw)
        _need(all(abs(row['pixel_dimensions'][axis] - begin['clip'][axis]) <= 1
                  for axis in ('width', 'height')), 'ACT_SCREENSHOT_CLIP_DIMENSIONS')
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
                    row.setdefault('reason', 'ACT_CAPTURE_GUARD_MISSING')
            except Exception as error:
                row.setdefault('reason', 'ACT_CAPTURE_GUARD_READ_FAILED')
                row['postcheck_error_type'] = type(error).__name__
                row['postcheck_failed_operation'] = 'CAPTURE_END'
        if end and end.get('status') == 'PASS':
            after = end['after']['tiles'][key]
            row['after'] = after
            row['before_to_after_changes'] = _metric_changes(row.get('before', {}), after)
            row['reference_to_after_changes'] = _metric_changes(reference, after)
            safe = bool(end.get('privacy', {}).get('safe')) and bool(begin.get('privacy', {}).get('safe'))
            if raw is not None and row['image_validation_passed'] and safe:
                name = 'ACT-P59-' + key + '-' + phase + '.png'
                (destination / name).write_bytes(raw)
                receipt = {'file': name, 'bytes': len(raw), 'sha256': _hash(raw), 'metric': key, 'phase': phase,
                           'native_clip_only': True, 'full_page_written': False,
                           'contains_only_validated_metric_tile': True, 'capture_beyond_viewport': False,
                           'diagnostic_only': True}
                row.update(raw_png_persisted=True, raw_png_withheld=False, screenshot=receipt)
                result['screenshots'].append(receipt)
            else:
                row['withholding_reason'] = 'PRIVACY_GUARD_FAILED' if row['image_validation_passed'] else 'IMAGE_VALIDATION_FAILED'
            changes = row['reference_to_before_changes'] + row['reference_to_after_changes'] + row['before_to_after_changes']
            if any(c['fails_strict_comparison'] for c in changes) or end.get('geometry_changed') or end.get('transient_changed_fields'):
                row.setdefault('reason', 'ACT_METRIC_CHANGED_DURING_CAPTURE')
            if end.get('viewport_changed'):
                row.setdefault('reason', 'ACT_VIEWPORT_CHANGED_DURING_CAPTURE')
            if not safe:
                row.setdefault('reason', 'ACT_CAPTURE_PRIVACY_GUARD_FAILED')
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
        key = next((k for k in TILES if tiles.get(k, {}).get('present')), 'online')
    item = tiles.get(key) or {}
    rect = item.get('rect') or {}
    safe_bounds = set(rect) == {'x', 'y', 'width', 'height'} and all(
        type(v) in (int, float) and math.isfinite(v) for v in rect.values())
    receipt = {'original_failure_preserved': readiness.get('reason') or 'ACT_CAPTURE_LAYOUT_NOT_STABLE',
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


def run_act_probe(customer, staff, runtime, database, report, out):
    """Return safe result; append ACT steps; persist result even on failure.

    Required root preconditions: unchanged QA748 fixture and 2 exact ACT CREATEs
    in one new isolated DB, zero ACT rows before normal customer/staff logins,
    existing headed Chrome with no UA override, separate browser profiles.
    Root retains native-source, mail, isolation, teardown and access receipts.
    """
    _need(re.fullmatch(r'[a-z0-9_]{5,64}', database) is not None, 'ACT_DATABASE_NAME_SCOPE')
    destination = Path(out)
    destination.mkdir(parents=True, exist_ok=True)
    result = {'schema': 'viksale.qa7411.act.native-browser/v1', 'status': 'BLOCKED',
              'candidate_commit': CANDIDATE_COMMIT, 'candidate_tree_sha256': CANDIDATE_TREE,
              'started_at_utc': _now(), 'steps': [], 'screenshots': [], 'task_id': 'QA74-12',
              'scope': 'NATIVE_PUBLIC_CUSTOMER_EVENT_TO_AUTHORIZED_P59_TODAY_WIDGETS',
              'manual_source_write': False, 'session_injection': False, 'native_function_called_directly': False,
              'probe_sql_writes': 0, 'probe_fetch_calls': 0, 'probe_ua_overrides': 0,
              'fixed_sleeps': 0, 'application_cache_cleared': False, 'default_device_policy_claim': False}
    report['act_native'] = result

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
            raise RuntimeError(row['reason']) from None
        finally:
            row['finished_utc'] = _now()

    try:
        def inputs():
            _need(customer is not staff and customer.private != staff.private, 'ACT_DISTINCT_BROWSER_PROFILES')
            _need(all(runtime.source_pins.get(k) == v for k, v in PINS.items()), 'ACT_RUNTIME_CHAIN_SOURCE_PINS')
            agents = []
            for name, browser in (('customer', customer), ('staff', staff)):
                ua = browser.js('return navigator.userAgent;')
                _need(isinstance(ua, str) and 1 <= len(ua) <= 300 and not EXCLUDED_UA.search(ua), 'ACT_NATIVE_UA_FILTER_INPUT')
                agents.append({'actor': name, 'user_agent': ua, 'native_exclusion_match': False})
            return {'separate_profiles': True, 'chain_source_pins': len(PINS), 'browser_inputs': agents,
                    'headed_process_and_no_override_attestation': 'ROOT_ENVIRONMENT_RECEIPT_REQUIRED'}
        step('ACT_PINNED_SOURCES_AND_NATIVE_BROWSER_INPUTS', inputs)

        def event_and_sql():
            events = _public_events(runtime)
            extra_get = not events
            if extra_get:
                customer.goto('/market/')
                customer.wait('return location.pathname==="/market/"&&!!window.VSS&&!!document.querySelector("#vssMain #vssHelloH");', 'ACT_PUBLIC_HTML_READY')
                customer.drain()
                events = _public_events(runtime)
            _need(bool(events), 'ACT_AUTHENTICATED_NATIVE_PUBLIC_EVENT_REQUIRED')
            counts = _sql_counts(runtime, database)
            _need(counts['users'] >= 1 and counts['total'] == counts['users'] + counts['guests'], 'ACT_NATIVE_ONLINE_WRITE')
            _need(counts['seen_customer'] == 1 and counts['seen_today'] == 1 and counts['seen_other'] == 0, 'ACT_NATIVE_SEEN_DAY_WRITE')
            result['sql_before_today'] = counts
            return {'event': events[-1], 'observed_authenticated_market_events': len(events),
                    'extra_public_get_performed': extra_get, 'sql': counts,
                    'session_rotation_guest_rows_preserved': True}
        step('ACT_NATIVE_PUBLIC_EVENT_AND_SOURCE_ROWS', event_and_sql)

        def today():
            staff.wait('return !!document.querySelector("a.vd-item[data-key=today]")&&!!window.VSDash;', 'ACT_NATIVE_TODAY_MENU')
            state = staff.js(r'''const a=document.querySelector('a.vd-item[data-key="today"]');const g=a&&a.closest('.vd-grp');return {api:document.querySelector('[data-vd-root]')?.getAttribute('data-api'),role:document.querySelector('[data-vd-root]')?.getAttribute('data-role'),closed:!!g&&g.classList.contains('is-closed'),group:g?g.getAttribute('data-g'):null};''')
            _need(state.get('api') == API and state.get('role') == 'moderator', 'ACT_NATIVE_TODAY_API_AND_ROLE')
            if state.get('closed'):
                group = state.get('group')
                _need(isinstance(group, str) and re.fullmatch(r'[a-z0-9_]{1,40}', group), 'ACT_NATIVE_MENU_GROUP')
                staff.click('.vd-grp[data-g="' + group + '"] > .vd-grp__h')
            staff.drain()
            before = set(staff.net)
            _need(staff.js(CLICK_OBSERVER) is True, 'ACT_CLICK_OBSERVER_SCOPE')
            staff.click('a.vd-item[data-key="today"]')
            staff.wait(TODAY_READY, 'ACT_NATIVE_TODAY_RENDER_AND_RESPONSE')
            staff.drain()
            rows = [(rid, row) for rid, row in staff.net.items() if rid not in before
                    and row.get('path') == API and row.get('method') == 'GET' and row.get('action') == 'today'
                    and row.get('status') == 200 and row.get('finished_t') is not None and not row.get('failed')]
            _need(len(rows) == 1, 'ACT_SINGLE_NEW_NATIVE_TODAY_RESPONSE')
            rid, row = rows[0]
            _need(row.get('mime_type') == 'application/json', 'ACT_NATIVE_TODAY_JSON_MIME')
            response = staff.cdp('Network.getResponseBody', {'requestId': rid})
            raw = base64.b64decode(response['body'], validate=True) if response.get('base64Encoded') else response['body'].encode()
            _need(0 < len(raw) < 1024 * 1024, 'ACT_TODAY_RESPONSE_BOUND')
            body = json.loads(raw)
            projected = _state_projection(body)
            result['today_response'] = {'request_id': rid, 'path': API, 'action': 'today', 'method': 'GET',
                                        'http': 200, 'mime_type': row.get('mime_type'), 'bytes': len(raw),
                                        'sha256': _hash(raw), 'native_ui_request': True, 'projection': projected}
            del body, raw, response
            return result['today_response']
        step('ACT_NATIVE_P59_TODAY_REQUEST', today)

        def compare():
            counts = _sql_counts(runtime, database)
            before = result['sql_before_today']
            _need(counts['moscow_day'] == before['moscow_day'], 'ACT_DAY_BOUNDARY_CHANGED')
            fields = ('total', 'guests', 'users', 'seen_today', 'seen_customer', 'seen_other')
            _need(all(counts[k] == before[k] for k in fields), 'ACT_SOURCE_COUNTS_CHANGED_DURING_READ')
            projection = result['today_response']['projection']
            _need(all(projection['online'][k] == counts[k] for k in ('total', 'guests', 'users'))
                  and projection['users_in_today'] == counts['seen_today'], 'ACT_SQL_API_MISMATCH')
            expected = {'online': counts['total'], 'guests': counts['guests'], 'users_in_today': counts['seen_today']}
            ready_expected = {key: {'label': title, 'value': str(expected[key]),
                              'caption': ('гостей ' + str(counts['guests']) + ' · вошедших ' + str(counts['users'])
                                          if key == 'online' else 'за последние 5 минут' if key == 'guests'
                                          else 'зарегистрированные, сегодня')} for key, title in TILES.items()}
            readiness = staff.async_js(LAYOUT_READY, TILES, ready_expected)
            result['capture_layout_readiness'] = readiness
            if readiness.get('status') != 'PASS':
                _capture_readiness_failure(staff, result, destination, readiness, ready_expected)
            _need(readiness.get('status') == 'PASS', readiness.get('reason') or 'ACT_CAPTURE_LAYOUT_NOT_STABLE')
            # This first consistency anchor is sampled only after observed layout readiness.
            # All subsequent capture comparisons retain the original strict <0.25px limit.
            dom = staff.js(DOM_PROJECTION, TILES)
            _need(dom.get('path') == '/admin2/' and dom.get('search') == '' and dom.get('root_role') == 'moderator', 'ACT_NATIVE_TODAY_LOCATION_ROLE')
            _need(dom.get('click', {}).get('count') == 1 and dom['click'].get('trusted') is True, 'ACT_TRUSTED_NATIVE_MENU_CLICK')
            expected = {'online': counts['total'], 'guests': counts['guests'], 'users_in_today': counts['seen_today']}
            _need(set(dom.get('tiles', {})) == set(TILES), 'ACT_DOM_TILE_SET')
            for key, title in TILES.items():
                item = dom['tiles'][key]
                digits = re.sub(r'[\s\u00a0\u202f]', '', item.get('value', ''))
                _need(item.get('label') == title and re.fullmatch(r'(?:0|[1-9][0-9]{0,8})', digits)
                      and int(digits) == expected[key], 'ACT_DOM_VALUE_MISMATCH')
                caption = item.get('caption', '')
                if key == 'online':
                    wanted = 'гостей ' + str(counts['guests']) + ' · вошедших ' + str(counts['users'])
                    _need(re.sub(r'[\u00a0\u202f]', ' ', caption) == wanted, 'ACT_DOM_ONLINE_CAPTION')
                else:
                    _need(caption == ('за последние 5 минут' if key == 'guests' else 'зарегистрированные, сегодня'), 'ACT_DOM_SAFE_CAPTION')
                item['numeric_value'] = int(digits)
            result['sql_after_today'] = counts
            result['metric_dom'] = dom
            return {'sql_api_dom_equal': True, 'sql': counts, 'dom': dom,
                    'other_eight_unavailable': list(OTHER_UNAVAILABLE), 'application_wide_availability_promotion': False}
        step('ACT_SQL_API_NATIVE_WIDGET_CONSISTENCY', compare)

        def capture():
            for key, item in result['metric_dom']['tiles'].items():
                before = _capture_one(staff, result, destination, key, 'before', item)
                # Always try one further safe native crop for diagnostics. A failed
                # comparison is retained and cannot be recovered into PASS.
                after = _capture_one(staff, result, destination, key, 'after', item, refresh=True)
                failed = before if before['status'] != 'PASS' else after if after['status'] != 'PASS' else None
                if failed is not None:
                    result['capture_failed_metric'] = key
                    result['capture_failed_phase'] = failed['phase']
                    raise RuntimeError(failed.get('reason') or 'ACT_SAFE_NATIVE_CAPTURE_FAILED')
                for receipt in result['screenshots']:
                    if receipt['metric'] == key:
                        receipt['diagnostic_only'] = False
            return {'captures': result['screenshots'], 'capture_diagnostics': result['capture_diagnostics'],
                    'capture_beyond_viewport': False, 'geometry_tolerance_css_px': CAPTURE_TOLERANCE,
                    'visual_reference_acceptance_claimed': False}
        step('ACT_SAFE_NATIVE_METRIC_CAPTURE', capture)

        def preservation():
            root = Path(runtime.app_root) / 'public_html'
            _need(all(_hash((root / p).read_bytes()) == expected for p, expected in PINS.items()), 'ACT_NATIVE_CHAIN_FILES_CHANGED')
            raw = runtime.admin("SELECT (SELECT v FROM vs_dash_settings WHERE k='setup_mode'),(SELECT v FROM vs_dash_settings WHERE k='sec_dev_code'),(SELECT v FROM vs_dash_settings WHERE k='sec_sms'),(SELECT role FROM vs_admin_roles WHERE admin_id=32003)", database=database)
            _need(str(raw).strip() == '0\t0\toff\tmoderator', 'ACT_APPROVED_ACCESS_FIXTURE_CHANGED')
            return {'chain_files_exact_after': len(PINS), 'setup_mode': False, 'sec_dev_code': False,
                    'sec_sms': 'off', 'role': 'moderator', 'policy_changed': False,
                    'default_device_policy_claim': False, 'full_141_file_preservation': 'ROOT_POSTCONDITION_REQUIRED'}
        step('ACT_CHAIN_AND_ACCESS_FIXTURE_PRESERVED', preservation)
        result['status'] = 'PASS_NATIVE_ACT_TO_P59_SYNTHETIC_ONLY'
        return result
    except Exception as error:
        result['reason'] = _label(error)
        raise RuntimeError(result['reason']) from None
    finally:
        result['finished_at_utc'] = _now()
        (destination / 'ACT-NATIVE-RESULT.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
