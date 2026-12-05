"""QA748 fast native clicks. Python stdlib; no Selenium/Playwright dependency.

Entry: run_fast_navigation(command, origin=..., product_id=32055).
command(method, session_relative_path, payload) returns the unwrapped W3C value.
Root supplies a new, normally authenticated customer session and fresh DB, opens
the native product page, and records native HTTP/quote/DB facts independently.
The only input action here is one zero-pause W3C pointer action sequence. There
is no wait, response interception, injected .click(), or API call between clicks.
"""
from __future__ import annotations

import re
import time

PRODUCT_ADD = '#vss .vss-buy__acts[data-pc="32055"] [data-act="toCart"]'
CART_LINK = '#vss .vss-icons a.vss-ib[data-nav][href="/market/cart/"]'

INSTALL_OBSERVER = r"""
const origin=arguments[0], pid=arguments[1];
if(location.origin!==origin||pid!==32055||window.__qa748Race)throw new Error('RACE_SCOPE');
const main=document.getElementById('vssMain');if(!main)throw new Error('RACE_MAIN');
const state={events:[],errors:[],stale_product_render:false,cart_shell_observed:false,
 native_add_callback_observed:false,native_add_callback_at:null,start:performance.now()};
const kind=()=>location.pathname==='/market/cart/'?'cart':/^\/market\/p\//.test(location.pathname)?'product':'other';
const feed=(value)=>{if(state.events.length<40)state.events.push(value);};
const record=records=>{const product=!!main.querySelector('.vss-pp'), cart=!!main.querySelector('[data-co]');
 const shellAdded=records.some(r=>Array.from(r.addedNodes).some(n=>n.nodeType===1&&(n.matches('[data-co]')||!!n.querySelector('[data-co]'))));
 const route=kind();if(route==='cart'&&(cart||shellAdded))state.cart_shell_observed=true;
 if(state.cart_shell_observed&&route==='cart'&&product)state.stale_product_render=true;
 feed({event:'DOM',at:performance.now(),route,product,cart});};
const callbackMarker=()=>{const t=document.getElementById('vslToast');
 if(!state.native_add_callback_observed&&t&&!t.hidden&&t.textContent.trim()==='Товар в корзине'){
  state.native_add_callback_observed=true;state.native_add_callback_at=performance.now();
  feed({event:'NATIVE_ADD_CALLBACK',at:state.native_add_callback_at});}};
const click=e=>{const t=e.target&&e.target.closest?e.target.closest('[data-act="toCart"],.vss-icons a.vss-ib[data-nav][href="/market/cart/"]'):null;
 if(!t||!document.querySelector('#vss').contains(t))return;
 const event=t.matches('[data-act="toCart"]')?'ADD_CLICK':'CART_CLICK';
 feed({event,at:performance.now(),trusted:e.isTrusted,route:kind()});};
const error=(reason,filename,line,column)=>{
 const stack=reason&&typeof reason.stack==='string'?reason.stack:'';
 let native=false;try{native=new URL(filename||'',location.href).pathname==='/js/vs-shop.min.js';}catch(_){}
 const frame=stack.match(/\/js\/vs-shop\.min\.js(?:\?[^\s():]*)?:(\d{1,6}):(\d{1,7})/);
 if(!native&&!frame)return;
 const message=reason&&typeof reason.message==='string'?reason.message:'';
 if(state.errors.length<8)state.errors.push({name:reason&&reason.name==='TypeError'?'TypeError':'NATIVE_ERROR',
  category:message.includes('Cannot set properties of null')?'NULL_PROPERTY_SET':'UNCLASSIFIED',
  line:frame?+frame[1]:Number.isInteger(line)?line:null,column:frame?+frame[2]:Number.isInteger(column)?column:null});};
const pageerror=e=>error(e.error,e.filename,e.lineno,e.colno);
const rejection=e=>error(e.reason,'',null,null);
const mutation=new MutationObserver(record);mutation.observe(main,{childList:true,subtree:true});
const toastMutation=new MutationObserver(callbackMarker);toastMutation.observe(document.body,{childList:true,subtree:true,characterData:true});
document.addEventListener('click',click,true);window.addEventListener('error',pageerror);
window.addEventListener('unhandledrejection',rejection);
window.__qa748Race={state,stop:()=>{mutation.disconnect();toastMutation.disconnect();document.removeEventListener('click',click,true);
 window.removeEventListener('error',pageerror);window.removeEventListener('unhandledrejection',rejection);}};
return {installed:true,start:state.start};
"""

GEOMETRY = r"""
const add=document.querySelector(arguments[0]),cart=document.querySelector(arguments[1]);
const point=e=>{if(!e)return null;const r=e.getBoundingClientRect(),s=getComputedStyle(e);
 const x=Math.floor(r.left+r.width/2),y=Math.floor(r.top+r.height/2),top=document.elementFromPoint(x,y);
 if(r.width<8||r.height<8||s.visibility==='hidden'||s.display==='none'||x<0||y<0||x>=innerWidth||y>=innerHeight||!top||!e.contains(top))return null;
 return {x,y};};
return {add:point(add),cart:point(cart),product_present:!!document.querySelector('#vssMain .vss-pp'),
 add_busy:add?add.getAttribute('aria-busy')==='true':null,path:location.pathname,
 existing_stepper:!!document.querySelector('#vss .vss-buy__acts[data-pc="32055"] [data-step="32055"]')};
"""

SNAPSHOT = r"""
const probe=window.__qa748Race;if(!probe)return {observer_present:false};
const main=document.getElementById('vssMain'),co=main&&main.querySelector('[data-co]');
const item=co&&co.querySelector('[data-pc="32055"]'),step=item&&item.querySelector('[data-step="32055"] span');
const checked=item&&item.querySelector('input[data-chg="itemOn"][data-id="32055"]');
const button=co&&co.querySelector('[data-act="order"]'),sum=co&&co.querySelector('.vss-sum__t b');
const q=step&&step.textContent.trim().match(/^(\d{1,3})\s+шт$/);
const money=sum&&sum.textContent.replace(/[^\d.,]/g,'').replace(',','.');
const visible=e=>{if(!e)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden';};
const resources=performance.getEntriesByType('resource').map(e=>{let u;try{u=new URL(e.name);}catch(_){return null;}
 if(u.origin!==location.origin||!['/api/v7/shop/cart-set','/api/v7/shop/cart-count','/api/v7/shop/cart','/api/v7/shop/quote'].includes(u.pathname)||e.startTime<probe.state.start)return null;
 return {path:u.pathname,start:e.startTime,end:e.responseEnd};}).filter(Boolean).slice(0,20);
return {observer_present:true,path:location.pathname,origin_matches:location.origin===arguments[0],
 cart_container:!!co,product_present:!!main&&!!main.querySelector('.vss-pp'),order_control_visible:visible(button),
 selected_synthetic_item:!!checked&&checked.checked,quantity:q?+q[1]:null,total:money&&/^\d+(?:\.\d{1,2})?$/.test(money)?+money:null,
 state:probe.state,resources};
"""

STOP_OBSERVER = "if(window.__qa748Race){window.__qa748Race.stop();delete window.__qa748Race;}return true;"


def pointer_pair(add: dict, cart: dict) -> dict:
    actions = []
    for point in (add, cart):
        if not (type(point.get('x')) is int and type(point.get('y')) is int
                and 0 <= point['x'] <= 10000 and 0 <= point['y'] <= 10000):
            raise ValueError('BOUNDED_POINTER_GEOMETRY')
        actions.extend([
            {'type': 'pointerMove', 'duration': 0, 'origin': 'viewport', 'x': point['x'], 'y': point['y']},
            {'type': 'pointerDown', 'button': 0}, {'type': 'pointerUp', 'button': 0},
        ])
    return {'actions': [{'type': 'pointer', 'id': 'qa748-native-mouse',
                         'parameters': {'pointerType': 'mouse'}, 'actions': actions}]}


def run_fast_navigation(command, *, origin: str, product_id: int = 32055,
                        observation_timeout: float = 12.0) -> dict:
    """Use exactly the same function and timeout for baseline and candidate.

    Preconditions: new normally authenticated customer context; synthetic DB
    contains no cart/order for this customer; native product is fully rendered.
    The driver must independently preserve HTTP200/quote/SQL proof. This function
    stops after cart evidence and never clicks order or supplies authentication.
    """
    if not re.fullmatch(r'https://[a-z0-9.-]+\.test', origin) or product_id != 32055:
        raise ValueError('PINNED_SYNTHETIC_ORIGIN_AND_ITEM')
    if not 1 <= observation_timeout <= 30:
        raise ValueError('BOUNDED_OBSERVATION_TIMEOUT')

    def script(source, args=()):
        return command('POST', '/execute/sync', {'script': source, 'args': list(args)})

    report = {'schema': 'viksale.qa748.native-fast-navigation/v1', 'status': 'BLOCKED',
              'mechanism': 'ONE_W3C_POINTER_ACTIONS_COMMAND', 'software_installed': False,
              'injected_click_or_fetch': False, 'network_interception': False,
              'wait_between_add_and_cart': False, 'synthetic_quote_or_dom_replacement': False,
              'checkout_attempted': False, 'native_business_javascript_replaced_by_probe': False}
    installed = False
    try:
        geometry = script(GEOMETRY, (PRODUCT_ADD, CART_LINK))
        report['preconditions'] = geometry
        if not (geometry.get('add') and geometry.get('cart') and geometry.get('product_present')
                and geometry.get('add_busy') is False and geometry.get('existing_stepper') is False
                and re.fullmatch(r'/market/p/(?:[a-z0-9-]*-)?32055/', geometry.get('path', ''))):
            report['reason'] = 'NATIVE_CLICK_TARGETS_NOT_READY_OR_NOT_FRESH'
            return report
        script(INSTALL_OBSERVER, (origin, product_id)); installed = True
        # All six pointer ticks are in one request. No injected .click(), no
        # application-response or UI-readiness checkpoint between native clicks.
        command('POST', '/actions', pointer_pair(geometry['add'], geometry['cart']))
        deadline = time.monotonic() + observation_timeout
        snapshot = None
        while True:
            snapshot = script(SNAPSHOT, (origin,))
            resources = snapshot.get('resources', [])
            completed = {x['path'] for x in resources if x.get('end', 0) > 0}
            required = {'/api/v7/shop/cart-set', '/api/v7/shop/cart-count', '/api/v7/shop/cart', '/api/v7/shop/quote'}
            state_now = snapshot.get('state', {})
            callback_finished = state_now.get('native_add_callback_observed') is True
            terminal_dom = (state_now.get('stale_product_render') or state_now.get('errors')
                            or (snapshot.get('cart_container') and snapshot.get('order_control_visible')))
            if (required <= completed and callback_finished and terminal_dom) or time.monotonic() >= deadline:
                break
            # Observation only, after BOTH actions. It cannot postpone cart click
            # or erase an observed stale product repaint in MutationObserver.
            time.sleep(min(0.05, max(0, deadline - time.monotonic())))
        report['observation'] = snapshot
        state = snapshot.get('state', {})
        events = state.get('events', [])
        adds = [x for x in events if x.get('event') == 'ADD_CLICK']
        carts = [x for x in events if x.get('event') == 'CART_CLICK']
        trusted_pair = len(adds) == len(carts) == 1 and adds[0].get('trusted') is True and carts[0].get('trusted') is True
        sets = [x for x in snapshot.get('resources', []) if x.get('path') == '/api/v7/shop/cart-set'
                and x.get('end', 0) > 0 and trusted_pair and x['start'] >= adds[0]['at']]
        counts = [x for x in snapshot.get('resources', []) if x.get('path') == '/api/v7/shop/cart-count'
                  and x.get('end', 0) > 0 and len(sets) == 1 and x['start'] >= sets[0]['end']]
        callback_at = state.get('native_add_callback_at')
        overlap = bool(trusted_pair and len(sets) == len(counts) == 1 and isinstance(callback_at, (int, float))
                       and adds[0]['at'] <= carts[0]['at'] < counts[0]['end'] <= callback_at)
        report['trusted_native_click_pair'] = trusted_pair
        report['cart_click_before_native_count_completion'] = overlap
        report['correlated_native_cart_set_count'] = len(sets)
        report['correlated_native_cart_count_count'] = len(counts)
        report['native_add_callback_observed'] = state.get('native_add_callback_observed', False)
        report['native_errors'] = state.get('errors', [])
        report['stale_product_render_observed'] = state.get('stale_product_render', False)
        complete = required <= completed
        correct = (snapshot.get('origin_matches') is True and snapshot.get('path') == '/market/cart/'
                   and snapshot.get('cart_container') is True and snapshot.get('product_present') is False
                   and snapshot.get('order_control_visible') is True and snapshot.get('selected_synthetic_item') is True
                   and snapshot.get('quantity') == 1 and snapshot.get('total') == 1599)
        if not trusted_pair:
            report['reason'] = 'NATIVE_TRUSTED_CLICK_PAIR_NOT_OBSERVED'
        elif not overlap:
            report['reason'] = 'REQUIRED_NATIVE_RACE_WINDOW_NOT_OBSERVED'
        elif state.get('stale_product_render') or state.get('errors'):
            report['reason'] = 'NATIVE_STALE_REPAINT_OR_SCRIPT_ERROR'
        elif not complete or not correct or state.get('cart_shell_observed') is not True:
            report['reason'] = 'NATIVE_CART_OR_QUOTE_NOT_SETTLED_TO_EXPECTED_SYNTHETIC_ITEM'
        else:
            report['status'] = 'PASS_NATIVE_FAST_PAIR_DOM'
            report['reason'] = None
        return report
    except Exception as error:
        report['reason'] = 'NATIVE_W3C_PROBE_BLOCKED'
        report['exception_class'] = type(error).__name__
        return report
    finally:
        if installed:
            try:
                script(STOP_OBSERVER)
                report['observer_removed'] = True
            except Exception:
                report['observer_removed'] = False
        try:
            command('DELETE', '/actions', None)
            report['pointer_actions_released'] = True
        except Exception:
            report['pointer_actions_released'] = False
