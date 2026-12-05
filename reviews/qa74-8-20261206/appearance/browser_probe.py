"""Read-only P59 settled-layout probe for an existing owned W3C session.

No browser/package installation, login, cookies, direct application API calls,
application edits, CSS injection, or theme changes are performed.  The caller
supplies command(method, session_relative_path, payload) -> unpacked W3C value
and may supply its verified viewport_setter(width, height).  A ChromeDriver
responsive-viewport setter is not a physical mobile-device test.

Only masked PNGs are written.  The unmasked W3C screenshot stays in memory.
The original QA74-7 source and evidence must remain read-only.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit


BASELINE_COMMIT = "2bf5173aaf7e85de7754b29c79cacfb7645771a2"
BASELINE_CANDIDATE = "8f5550de9cd5febf6294c4b96cbfdabafa361936d32aba55a2d37537951123b9"
ORDERS_URL = "/admin2/?s=shop_orders"
EXPECTED_CSS = (
    "/admin2/assets/vs-dash.min.css",
    "/admin2/assets/vs-dash-acc.css",
    "/admin2/assets/vs-dash-receipts.css",
    "/admin2/assets/vs-dash-rates-expiry.css",
    "/admin2/assets/vs-dash-anim.min.css",
    "/admin2/assets/vs-dash-kit.min.css",
    "/admin2/assets/vs-dash-vip.min.css",
    "/admin2/assets/vs-dash-docs.min.css",
    "/admin2/assets/vs-dash-shop.min.css",
    "/admin2/assets/vs-dash-shopmoney.css",
    "/css/vs-suggest.min.css",
    "/css/vs-pick.min.css",
    "/css/vs-catpick.min.css",
    "/admin2/assets/vs-dash-dicts.min.css",
    "/admin2/assets/vs-dash-business.min.css",
    "/admin2/assets/vs-dash-suggest.min.css",
    "/admin2/assets/vs-dash-citysuggest.min.css",
    "/css/vs-travel.min.css",
)


SHARED_JS = r"""
function safeNumber(x) { return Number.isFinite(x) ? Math.round(x * 1000) / 1000 : null; }
function box(el) {
  if (!el) return null;
  const b = el.getBoundingClientRect();
  return Object.fromEntries(['left','top','right','bottom','width','height'].map(k => [k,safeNumber(b[k])]));
}
function intersect(a,b) {
  if (!a || !b) return {width:0,height:0,area:0};
  const w=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left));
  const h=Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
  return {width:safeNumber(w),height:safeNumber(h),area:safeNumber(w*h)};
}
function clipped(a) {
  if (!a) return null;
  return {left:Math.max(a.left,0),top:Math.max(a.top,0),
    right:Math.max(0,Math.min(a.right,innerWidth)),bottom:Math.max(0,Math.min(a.bottom,innerHeight))};
}
function readiness(cfg) {
  const root=document.querySelector('[data-vd-root]');
  const list=document.querySelector('#vdContent .vds-list');
  const tbody=list && list.querySelector('.vd-tw > table.vd-table > tbody');
  const resource=performance.getEntriesByType('resource');
  const css=[]; let external=0,unexpected=0;
  for (const link of document.querySelectorAll('link[rel~="stylesheet"]')) {
    const url=new URL(link.href,location.href);
    if(url.origin!==cfg.origin){external++;continue;}
    if(!cfg.css.includes(url.pathname)){unexpected++;continue;}
    let rules=null,readable=false,exception=null;
    try { if(link.sheet){rules=link.sheet.cssRules.length;readable=true;} }
    catch(e){exception=e && e.name==='SecurityError'?'SecurityError':'CSSOM_ERROR';}
    const complete=resource.some(r=>r.name===link.href && r.responseEnd>0);
    css.push({path:url.pathname,sheet:!!link.sheet,rules,readable,
      disabled:!!link.disabled,resource_finished:complete,exception});
  }
  const exact=css.length===cfg.css.length && cfg.css.every(p=>css.filter(x=>x.path===p).length===1);
  const cssReady=exact && !external && !unexpected && css.every(x=>x.readable && x.rules>0 && !x.disabled && x.resource_finished);
  const loader=!!list && [...list.querySelectorAll('p.vd-mute')].some(x=>x.textContent.trim()==='Загружаем…');
  const error=!!list && !!list.querySelector('.vd-note--bad,.vd-note--info');
  const empty=!!tbody && !!tbody.querySelector('.vds-empty');
  const rows=tbody ? tbody.querySelectorAll('tr[tabindex="0"]').length : 0;
  const active=!!document.querySelector('a.vd-item[data-key="shop_orders"][aria-current="page"]');
  let nativeApi=false,nativeApiPath=null;
  try {if(root){const u=new URL(root.getAttribute('data-shop-api'),location.href);
    nativeApi=u.origin===cfg.origin && cfg.native_shop_api_paths.includes(u.pathname);
    if(nativeApi)nativeApiPath=u.pathname;}}catch(e){}
  const apiTiming=resource.filter(r=>{try {const u=new URL(r.name);return u.origin===cfg.origin && u.pathname===nativeApiPath && u.searchParams.get('action')==='orders' && r.responseEnd>0;}catch(e){return false;}});
  const ordersReady=active && nativeApi && apiTiming.length>0 && !!tbody && (rows>0 || empty) && !loader && !error;
  const fontsReady=!document.fonts || document.fonts.status==='loaded';
  const complete=document.readyState==='complete';
  return {ready:location.origin===cfg.origin && complete && fontsReady && cssReady && ordersReady,
    origin_matches:location.origin===cfg.origin,document_complete:complete,fonts_ready:fontsReady,
    orders:{active_menu:active,native_api_attribute:nativeApi,native_api_path:nativeApiPath,table_present:!!tbody,
      row_count:rows,empty_state:empty,loader_present:loader,error_box_present:error,
      completed_native_orders_resource_count:apiTiming.length,ready:ordersReady},
    stylesheets:{expected:cfg.css.length,matched:css.length,external_count:external,
      unexpected_count:unexpected,exact_membership:exact,ready:cssReady,items:css}};
}
function geometry() {
  const root=document.querySelector('[data-vd-root]');
  const selectors={root:'[data-vd-root]',app:'.vd-app',sidebar:'#vdSide',scrim:'.vd-scrim',
    main:'.vd-main',top:'#vdTop',content:'#vdContent',list:'#vdContent .vds-list',
    table_wrapper:'#vdContent .vds-list .vd-tw',table:'#vdContent .vds-list table.vd-table'};
  const rects={};for(const [k,s] of Object.entries(selectors))rects[k]=box(document.querySelector(s));
  const side=document.querySelector('#vdSide'),wrap=document.querySelector(selectors.table_wrapper);
  const s=side?getComputedStyle(side):null;
  const viewport={left:0,top:0,right:innerWidth,bottom:innerHeight};
  const sideVisible=intersect(rects.sidebar,viewport);
  const overlap=intersect(clipped(rects.sidebar),clipped(rects.content));
  const samples=[];
  if(rects.content){
    const c=clipped(rects.content);
    if(c.right>c.left && c.bottom>c.top)for(const fx of [.02,.15,.5])for(const fy of [.1,.5,.9]){
      const x=c.left+(c.right-c.left)*fx,y=c.top+(c.bottom-c.top)*fy;
      const hit=document.elementFromPoint(x,y);
      samples.push({x:safeNumber(x),y:safeNumber(y),sidebar:!!hit && !!hit.closest('#vdSide'),scrim:!!hit && !!hit.closest('.vd-scrim')});
    }
  }
  return {viewport:{width:innerWidth,height:innerHeight,device_pixel_ratio:devicePixelRatio},
    menu_open:!!root && root.classList.contains('is-menu'),rects,
    sidebar:{position:s?s.position:null,transform:s?s.transform:null,
      transition_property:s?s.transitionProperty:null,transition_duration:s?s.transitionDuration:null,
      visible_intersection:sideVisible,content_overlap:overlap},
    occlusion_samples:samples,document_overflow_x:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth),
    table_scroll:wrap?{client_width:wrap.clientWidth,scroll_width:wrap.scrollWidth,
      overflow_x:Math.max(0,wrap.scrollWidth-wrap.clientWidth),overflow_style:getComputedStyle(wrap).overflowX}:null,
    reduced_motion:matchMedia('(prefers-reduced-motion: reduce)').matches,
    scroll:{x:scrollX,y:scrollY}};
}
function palette() {
  const root=document.querySelector('[data-vd-root]'),side=document.querySelector('#vdSide');
  const active=document.querySelector('a.vd-item[data-key="shop_orders"][aria-current="page"]');
  const vars={};if(root)for(const k of ['--acc','--focus','--bg','--s0','--cta','--ok'])vars[k]=getComputedStyle(root).getPropertyValue(k).trim().slice(0,180);
  return {theme:['dark','light'].includes(document.documentElement.dataset.theme)?document.documentElement.dataset.theme:'OTHER_OR_ABSENT',
    vars,sidebar_background:side?getComputedStyle(side).backgroundColor:null,
    active_color:active?getComputedStyle(active).color:null,
    active_background:active?getComputedStyle(active).backgroundColor:null};
}
"""


SETTLE_JS = SHARED_JS + r"""
const cfg=arguments[0],done=arguments[arguments.length-1],started=performance.now();
const root=document.querySelector('[data-vd-root]');
let finished=false,frames=0,stable=0,previous=null,completionCount=0,cancelCount=0;
let ignoredInfinite=0,finitePeak=0,infiniteLayout=0,cssEnd=0,cssCancel=0;
const seen=new WeakSet(),trace=[];
const layoutProps=/^(transform|translate|scale|rotate|width|height|minWidth|maxWidth|minHeight|maxHeight|left|right|top|bottom|inset|margin.*|padding.*|grid.*|flex.*|position|fontSize|lineHeight|clipPath)$/;
const onEnd=()=>cssEnd++,onCancel=()=>cssCancel++;
if(root){root.addEventListener('transitionend',onEnd,true);root.addEventListener('animationend',onEnd,true);
  root.addEventListener('transitioncancel',onCancel,true);root.addEventListener('animationcancel',onCancel,true);}
function finish(status,reason,last){
  if(finished)return;finished=true;clearTimeout(timer);
  if(root){root.removeEventListener('transitionend',onEnd,true);root.removeEventListener('animationend',onEnd,true);
    root.removeEventListener('transitioncancel',onCancel,true);root.removeEventListener('animationcancel',onCancel,true);}
  done({status,reason,elapsed_ms:safeNumber(performance.now()-started),frames,stable_frames:stable,
    animations:{finite_peak:finitePeak,finished_promises:completionCount,cancelled_promises:cancelCount,
      completed_css_events:cssEnd,cancelled_css_events:cssCancel,ignored_infinite_decorative:ignoredInfinite,
      infinite_layout:infiniteLayout},trace,last:last||{readiness:readiness(cfg),geometry:geometry()}});
}
const timer=setTimeout(()=>finish('BLOCKED','SETTLE_DEADLINE'),cfg.timeout_ms);
function equalGeometry(a,b){
  if(!a || !b || a.menu_open!==b.menu_open || a.viewport.width!==b.viewport.width || a.viewport.height!==b.viewport.height)return false;
  for(const key of Object.keys(b.rects)){
    if(!!a.rects[key]!==!!b.rects[key])return false;
    if(b.rects[key])for(const p of ['left','top','right','bottom','width','height'])if(Math.abs(a.rects[key][p]-b.rects[key][p])>cfg.geometry_epsilon)return false;
  }
  return a.document_overflow_x===b.document_overflow_x && JSON.stringify(a.table_scroll)===JSON.stringify(b.table_scroll) && a.sidebar.transform===b.sidebar.transform && a.scroll.x===b.scroll.x && a.scroll.y===b.scroll.y;
}
function frame(){
  if(finished)return;frames++;
  try{
    const r=readiness(cfg),g=geometry();let active=0,decorative=0,unbounded=0;
    if(!root || !root.getAnimations){finish('BLOCKED','WEB_ANIMATIONS_UNAVAILABLE',{readiness:r,geometry:g});return;}
    for(const animation of root.getAnimations({subtree:true})){
      if(animation.playState==='finished' || animation.playState==='idle')continue;
      const timing=animation.effect?animation.effect.getComputedTiming():null;
      const isInfinite=timing && (!Number.isFinite(timing.endTime) || timing.iterations===Infinity);
      if(isInfinite){
        const keys=animation.effect?animation.effect.getKeyframes():[];
        const affectsLayout=keys.some(k=>Object.keys(k).some(p=>layoutProps.test(p)));
        if(affectsLayout)unbounded++;else decorative++;
        continue;
      }
      active++;
      if(!seen.has(animation)){seen.add(animation);animation.finished.then(()=>completionCount++,()=>cancelCount++);}
    }
    finitePeak=Math.max(finitePeak,active);ignoredInfinite=Math.max(ignoredInfinite,decorative);
    infiniteLayout=Math.max(infiniteLayout,unbounded);
    if(trace.length<8 || (active===0 && previous && previous.sidebar.transform!==g.sidebar.transform)){
      if(trace.length<12)trace.push({frame:frames,ms:safeNumber(performance.now()-started),finite_active:active,
        sidebar_left:g.rects.sidebar?g.rects.sidebar.left:null,sidebar_right:g.rects.sidebar?g.rects.sidebar.right:null,
        sidebar_transform:g.sidebar.transform,ready:r.ready});
    }
    if(unbounded){finish('BLOCKED','INFINITE_LAYOUT_ANIMATION',{readiness:r,geometry:g});return;}
    if(r.ready && active===0 && equalGeometry(previous,g))stable++;else stable=0;
    previous=g;
    if(stable>=cfg.stable_frames){finish('PASS','NATIVE_LIST_CSS_FINISHED_ANIMATIONS_AND_STABLE_GEOMETRY',{readiness:r,geometry:g});return;}
    requestAnimationFrame(frame);
  }catch(e){finish('BLOCKED','PROBE_EXECUTION_ERROR');}
}
requestAnimationFrame(frame);
"""


SNAPSHOT_JS = SHARED_JS + r"""
const cfg=arguments[0];
const rects=[],seen=new Set();let nodes=0,overflow=false;
function add(e){
  if(!e || seen.has(e))return;seen.add(e);const b=box(e);
  if(!b || b.width<=0 || b.height<=0 || b.right<=0 || b.bottom<=0 || b.left>=innerWidth || b.top>=innerHeight)return;
  if(rects.length>=150){overflow=true;return;}
  rects.push(b);
}
for(const e of document.querySelectorAll('input,textarea,[contenteditable="true"],a[href^="mailto:"],a[href^="tel:"],footer,[data-contact],[data-contacts],.vd-me,.vd-user,.vd-side__bottom'))add(e);
const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){
  if(++nodes>15000){overflow=true;break;}
  const n=walker.currentNode,e=n.parentElement;if(!e || ['SCRIPT','STYLE','NOSCRIPT'].includes(e.tagName))continue;
  if(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|(?:\+?7|8)[\s(.-]*\d{3}[\s).-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}/i.test(n.nodeValue||''))add(e);
}
return {readiness:readiness(cfg),geometry:geometry(),palette:palette(),
  privacy:{rectangles:rects,rectangles_count:rects.length,scan_overflow:overflow}};
"""


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def mask_png(png: bytes, rectangles: list[dict[str, float]], viewport: dict[str, int]) -> bytes:
    """Mask a Chrome RGB/RGBA 8-bit noninterlaced PNG using only stdlib.

    All input PNG filters are decoded; output uses filter 0.  Unsupported PNGs,
    disproportionate viewport dimensions, or incomplete data fail closed.
    """
    if len(png) > 20_000_000 or png[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("UNSUPPORTED_PNG")
    pos, header, compressed, ended = 8, None, bytearray(), False
    while pos < len(png):
        if pos + 12 > len(png):
            raise ValueError("TRUNCATED_PNG")
        length = struct.unpack(">I", png[pos:pos + 4])[0]
        kind = png[pos + 4:pos + 8]
        if length > 20_000_000 or pos + length + 12 > len(png):
            raise ValueError("TRUNCATED_PNG")
        body = png[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", png[pos + 8 + length:pos + 12 + length])[0]
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
            raise ValueError("PNG_CRC")
        if kind == b"IHDR":
            if header is not None:
                raise ValueError("DUPLICATE_PNG_HEADER")
            header = body
        elif kind == b"IDAT":
            compressed.extend(body)
        elif kind == b"IEND":
            ended = True
            break
        pos += length + 12
    if not ended or header is None or len(header) != 13:
        raise ValueError("INCOMPLETE_PNG")
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", header)
    if not 0 < width * height <= 12_000_000 or depth != 8 or color not in (2, 6) or any((compression, filtering, interlace)):
        raise ValueError("UNSUPPORTED_PNG_FORMAT")
    sx, sy = width / viewport["width"], height / viewport["height"]
    if not .5 <= sx <= 4 or abs(sx - sy) > .02:
        raise ValueError("PNG_VIEWPORT_MISMATCH")
    channels = 3 if color == 2 else 4
    stride, expected = width * channels, (width * channels + 1) * height
    decoder = zlib.decompressobj()
    raw = decoder.decompress(bytes(compressed), expected + 1)
    if len(raw) != expected or not decoder.eof or decoder.unconsumed_tail:
        raise ValueError("PNG_RAW_SIZE")
    pixels, previous = bytearray(width * height * channels), bytearray(stride)
    for y in range(height):
        offset = y * (stride + 1)
        mode, row = raw[offset], bytearray(raw[offset + 1:offset + 1 + stride])
        if mode > 4:
            raise ValueError("PNG_FILTER")
        if mode:
            for x in range(stride):
                left, up = (row[x - channels] if x >= channels else 0), previous[x]
                upper_left = previous[x - channels] if x >= channels else 0
                if mode == 1:
                    predictor = left
                elif mode == 2:
                    predictor = up
                elif mode == 3:
                    predictor = (left + up) // 2
                else:
                    p = left + up - upper_left
                    a, b, c = abs(p - left), abs(p - up), abs(p - upper_left)
                    predictor = left if a <= b and a <= c else up if b <= c else upper_left
                row[x] = (row[x] + predictor) & 255
        pixels[y * stride:(y + 1) * stride] = row
        previous = row
    for rect in rectangles:
        coords = [rect.get(k) for k in ("left", "top", "right", "bottom")]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in coords):
            raise ValueError("INVALID_PRIVACY_RECT")
        left, top, right, bottom = coords
        x0, y0 = max(0, math.floor((left - 3) * sx)), max(0, math.floor((top - 3) * sy))
        x1, y1 = min(width, math.ceil((right + 3) * sx)), min(height, math.ceil((bottom + 3) * sy))
        if x1 <= x0 or y1 <= y0:
            continue
        fill = (b"\xff\x00\xff" + (b"\xff" if channels == 4 else b"")) * (x1 - x0)
        for y in range(y0, y1):
            pixels[y * stride + x0 * channels:y * stride + x1 * channels] = fill
    output = b"".join(b"\0" + pixels[y * stride:(y + 1) * stride] for y in range(height))
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(output, 6)) + _chunk(b"IEND", b"")


def _now() -> dict[str, str]:
    instant = datetime.now(timezone.utc)
    return {"utc": instant.isoformat(), "moscow": instant.astimezone(timezone(timedelta(hours=3))).isoformat()}


def _same_layout(before: dict[str, Any], after: dict[str, Any]) -> bool:
    if before["viewport"] != after["viewport"] or before["menu_open"] != after["menu_open"]:
        return False
    if before["sidebar"]["transform"] != after["sidebar"]["transform"] or before["scroll"] != after["scroll"]:
        return False
    if before["document_overflow_x"] != after["document_overflow_x"] or before["table_scroll"] != after["table_scroll"]:
        return False
    for key, rect in before["rects"].items():
        other = after["rects"].get(key)
        if bool(rect) != bool(other):
            return False
        if rect and any(abs(rect[k] - other[k]) > .25 for k in rect):
            return False
    return True


def run_probe(
    command: Callable[[str, str, dict[str, Any] | None], Any], *, origin: str,
    output_dir: str | Path, candidate_tree_sha256: str,
    viewport_setter: Callable[[int, int], Any] | None = None,
    viewport_method: str = "W3C_WINDOW_RECT_WITH_ACTUAL_VIEWPORT_CHECK",
    timeout_ms: int = 15000,
) -> dict[str, Any]:
    """Inspect native desktop/mobile Orders on one already authenticated page.

    A root-supplied responsive viewport setter should explicitly label its
    method.  This function never authenticates, changes roles, creates orders,
    changes a theme, or contacts Timeweb.  Its PASS is scoped to the settled
    Orders layout/capture, never the missing approved visual/green reference.
    """
    url = urlsplit(origin)
    if url.scheme not in ("http", "https") or not url.netloc or url.username or url.password or url.path not in ("", "/") or url.query or url.fragment:
        raise ValueError("INVALID_SYNTHETIC_ORIGIN")
    if not re.fullmatch(r"[a-f0-9]{64}", candidate_tree_sha256):
        raise ValueError("CANDIDATE_PIN_REQUIRED")
    if not isinstance(timeout_ms, int) or not 1000 <= timeout_ms <= 30000:
        raise ValueError("BOUNDED_TIMEOUT_REQUIRED")
    origin = origin.rstrip("/")
    cfg = {"origin": origin, "css": list(EXPECTED_CSS), "timeout_ms": timeout_ms,
           "native_shop_api_paths": ["/api/v7/admin/dash-shop", "/admin2/api/dash-shop"],
           "stable_frames": 4, "geometry_epsilon": .25}
    report: dict[str, Any] = {
        "schema": "viksale.qa748.p59-settled-appearance/v1", "baseline_commit": BASELINE_COMMIT,
        "candidate_tree_sha256": candidate_tree_sha256, "started_at": _now(),
        "scope": "NATIVE_ORDERS_LOADED_CSS_FINISHED_SETTLED_DESKTOP_RESPONSIVE_VIEWPORT",
        "viewport_method": viewport_method, "physical_phone_test": False,
        "application_mutated": False, "theme_mutated": False,
        "approved_green_theme_acceptance": "BLOCKED_SOURCE_OR_REFERENCE_NOT_PINNED",
        "approved_visual_reference_acceptance": "BLOCKED_REFERENCE_NOT_PINNED",
        "viewports": [], "status": "BLOCKED",
    }
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    command("POST", "/timeouts", {"script": timeout_ms + 5000})
    initial = command("POST", "/execute/sync", {"script": "return {origin:location.origin,root:!!document.querySelector('[data-vd-root]:not([data-login])')&&!document.querySelector('[data-login]'),orders_location:location.pathname==='/admin2/'&&location.search==='?s=shop_orders'&&location.hash===''};", "args": []})
    if initial.get("origin") != origin or not initial.get("root"):
        report["reason"] = "NATIVE_AUTHENTICATED_P59_PAGE_REQUIRED"
        report["finished_at"] = _now()
        return report
    # Native login already returns to Orders. Reuse that document so an extra
    # navigation cannot interrupt its still-pending native requests. Readiness
    # below still requires completed native Orders/CSS resource timing entries.
    reuse_orders_document = initial.get("orders_location") is True
    report["navigation"] = {
        "decision": "REUSE_EXACT_NATIVE_ORDERS_DOCUMENT" if reuse_orders_document else "NATIVE_GET_ORDERS",
        "same_origin_and_guarded_root": True,
        "exact_orders_path_query_and_empty_fragment": reuse_orders_document,
        "native_get_performed": not reuse_orders_document,
        "resource_timeline_cleared": False,
    }
    if not reuse_orders_document:
        command("POST", "/url", {"url": origin + ORDERS_URL})
    for label, width, height in (("desktop", 1280, 900), ("mobile", 390, 844)):
        result: dict[str, Any] = {"label": label, "requested_viewport": {"width": width, "height": height}, "status": "BLOCKED"}
        report["viewports"].append(result)
        try:
            if viewport_setter:
                viewport_setter(width, height)
            else:
                # Window rectangles are outer dimensions; correct with observed deltas.
                for _ in range(3):
                    size = command("POST", "/execute/sync", {"script": "return {iw:innerWidth,ih:innerHeight,ow:outerWidth,oh:outerHeight};", "args": []})
                    if size["iw"] == width and size["ih"] == height:
                        break
                    command("POST", "/window/rect", {"width": width + size["ow"] - size["iw"], "height": height + size["oh"] - size["ih"]})
            settled = command("POST", "/execute/async", {"script": SETTLE_JS, "args": [cfg]})
            result["settled"] = settled
            if settled.get("status") != "PASS":
                result["reason"] = settled.get("reason", "SETTLE_FAILED")
                continue
            snap = command("POST", "/execute/sync", {"script": SNAPSHOT_JS, "args": [cfg]})
            privacy = snap.pop("privacy")
            result["snapshot"] = snap
            actual = snap["geometry"]["viewport"]
            if actual["width"] != width or actual["height"] != height:
                result["reason"] = "ACTUAL_VIEWPORT_MISMATCH"
                continue
            if not snap["readiness"]["ready"] or not _same_layout(settled["last"]["geometry"], snap["geometry"]):
                result["reason"] = "READINESS_OR_LAYOUT_CHANGED_BEFORE_CAPTURE"
                continue
            if privacy["scan_overflow"]:
                result["reason"] = "PRIVACY_SCAN_BOUND_EXCEEDED"
                continue
            encoded = command("GET", "/screenshot", None)
            if not isinstance(encoded, str) or len(encoded) > 28_000_000:
                raise ValueError("SCREENSHOT_BOUND")
            raw = base64.b64decode(encoded, validate=True)
            masked = mask_png(raw, privacy["rectangles"], actual)
            del raw, encoded
            # Recheck the real page before publishing the masked capture.
            post = command("POST", "/execute/sync", {"script": SHARED_JS + "return {readiness:readiness(arguments[0]),geometry:geometry()};", "args": [cfg]})
            result["after_capture_same_layout"] = _same_layout(snap["geometry"], post["geometry"])
            result["after_capture_ready"] = bool(post["readiness"]["ready"])
            if not result["after_capture_same_layout"] or not result["after_capture_ready"]:
                result["reason"] = "READINESS_OR_LAYOUT_CHANGED_DURING_CAPTURE"
                continue
            image_path = destination / ("P59-settled-" + label + ".png")
            image_path.write_bytes(masked)
            result["screenshot"] = {"file": image_path.name, "bytes": len(masked),
                "sha256": hashlib.sha256(masked).hexdigest(), "masked": True,
                "mask_rectangles": privacy["rectangles_count"], "mask_color": "#FF00FF",
                "unmasked_png_written": False}
            g = snap["geometry"]
            overlap = g["sidebar"]["content_overlap"]
            blocked = g["menu_open"] or (overlap["width"] > .5 and overlap["height"] > .5)
            blocked = blocked or any(x["sidebar"] or x["scrim"] for x in g["occlusion_samples"])
            blocked = blocked or g["document_overflow_x"] > 1
            result["status"] = "BLOCKED" if blocked else "PASS"
            result["reason"] = "SETTLED_LAYOUT_OVERLAP_OR_DOCUMENT_OVERFLOW" if blocked else "SETTLED_CLOSED_SIDEBAR_NO_CONTENT_OVERLAP"
            result["captured_at"] = _now()
        except Exception as exc:
            result["reason"] = "PROBE_OR_CAPTURE_ERROR"
            result["error_type"] = type(exc).__name__
    report["status"] = "PASS" if len(report["viewports"]) == 2 and all(r["status"] == "PASS" for r in report["viewports"]) else "BLOCKED"
    report["finished_at"] = _now()
    # Bounded numeric/selector evidence only; no raw HTML, API body, tokens or contacts.
    output = json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    if len(output) > 90_000:
        raise ValueError("PROBE_REPORT_BOUND")
    (destination / "P59-SETTLED-APPEARANCE.json").write_bytes(output)
    return report
