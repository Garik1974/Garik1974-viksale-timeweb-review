"""Small no-dependency W3C client for the image's existing ChromeDriver.

No package installation, browser download, session injection or application API
replacement. Browser and driver use private directories and an explicit env.
Only projected network/DOM observations may enter the public test receipt.
"""
from __future__ import annotations
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import select
import signal
import socket
import socketserver
import subprocess
import threading
import time
from urllib.parse import urlsplit, parse_qs
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError

HOST='qa746-shop.example.test'
ORIGIN='https://'+HOST
ELEMENT='element-6066-11e4-a52e-4f735466cecf'
NET_ERRORS=('ERR_PROXY_CONNECTION_FAILED','ERR_TUNNEL_CONNECTION_FAILED','ERR_CONNECTION_CLOSED','ERR_CONNECTION_RESET','ERR_CONNECTION_REFUSED','ERR_TIMED_OUT','ERR_NAME_NOT_RESOLVED','ERR_CERT_AUTHORITY_INVALID','ERR_CERT_COMMON_NAME_INVALID','ERR_SSL_PROTOCOL_ERROR','ERR_NETWORK_CHANGED','ERR_INTERNET_DISCONNECTED','ERR_ABORTED')
WD_ERRORS=('unknown error','invalid argument','no such element','stale element reference','element not interactable','element click intercepted','javascript error','script timeout','timeout','invalid session id','disconnected')

def network_error(value):
    return next((name for name in NET_ERRORS if name in str(value)),None)

class Stop(RuntimeError): pass
def need(ok,label):
    if not ok: raise Stop(label)
def now(): return datetime.now(timezone.utc).isoformat()
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]

class Tunnel(socketserver.ThreadingTCPServer):
    allow_reuse_address=False
    daemon_threads=True
    request_queue_size=128
    def __init__(self,upstream):
        self.upstream_port=upstream;self.accepted=0;self.denied=0;self.forwarded_nonloopback=0
        super().__init__(('127.0.0.1',0),TunnelConnection)
class TunnelConnection(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            raw=b''
            while b'\r\n\r\n' not in raw and len(raw)<8192:
                part=self.request.recv(4096)
                if not part:return
                raw+=part
            end=raw.find(b'\r\n\r\n');first=raw.split(b'\r\n',1)[0].split(b' ')
            target=HOST.encode()+b':443'
            if end<0 or first not in ([b'CONNECT',target,b'HTTP/1.1'],[b'CONNECT',target,b'HTTP/1.0']):
                self.server.denied+=1
                self.request.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n');return
            with socket.create_connection(('127.0.0.1',self.server.upstream_port),timeout=5) as upstream:
                self.server.accepted+=1
                self.request.sendall(b'HTTP/1.1 200 Connection Established\r\n\r\n')
                if raw[end+4:]:upstream.sendall(raw[end+4:])
                sockets={self.request:upstream,upstream:self.request};total=0
                while total<16*1024*1024:
                    available=select.select(list(sockets),[],[],30)[0]
                    if not available:break
                    for source in available:
                        block=source.recv(65536)
                        if not block:return
                        total+=len(block);sockets[source].sendall(block)
        except OSError:self.request.close()

OBSERVE=r'''(()=>{
  const rows=[];const errors=[];const resources=[];
  const path=()=>location.pathname;
  const note=(kind,data={})=>{if(rows.length<120)rows.push({kind,t:performance.now(),path:path(),...data});};
  Object.defineProperty(window,'__qa748',{value:{rows,errors,resources,clock:'DOCUMENT_PERFORMANCE_TIME'},writable:false});
  const errorName=e=>['TypeError','ReferenceError','SyntaxError','RangeError','Error','DOMException'].includes(e)?e:'OTHER';
  const safeFile=f=>{try{const p=new URL(f,location.href).pathname;return /^\/[A-Za-z0-9_./-]*$/.test(p)?p:'OTHER';}catch{return 'OTHER';}};
  document.addEventListener('click',e=>{
    const b=e.target.closest('[data-act="toCart"],a[data-nav][href="/market/cart/"]');
    if(b)note('native_click',{target:b.matches('[data-act="toCart"]')?'add':'cart',trusted:e.isTrusted});
  },true);
  window.addEventListener('error',e=>{if(errors.length<30)errors.push({type:'error',file:safeFile(e.filename||''),name:errorName(e.error&&e.error.name),line:e.lineno,column:e.colno});});
  window.addEventListener('unhandledrejection',e=>{if(errors.length<30)errors.push({type:'unhandledrejection',name:errorName(e.reason&&e.reason.name)});});
  new PerformanceObserver(list=>{for(const r of list.getEntries()){
    let p;try{const u=new URL(r.name);if(u.origin!==location.origin)continue;p=u.pathname;}catch{continue;}
    if(['/api/v7/shop/cart-set','/api/v7/shop/cart-count','/api/v7/shop/quote'].includes(p)&&resources.length<120)
      resources.push({path:p,startTime:r.startTime,responseEnd:r.responseEnd,duration:r.duration});
  }}).observe({type:'resource',buffered:true});
  document.addEventListener('DOMContentLoaded',()=>{
    let last='';new MutationObserver(()=>{
      const m=document.querySelector('#vssMain');if(!m)return;
      const sig=[!!m.querySelector('[data-co]'),!!m.querySelector('[data-pc]'),!!m.querySelector('[data-act="order"]'),!!m.querySelector('.vss-empty')].join('|');
      if(sig!==last){last=sig;note('main_shape',{signature:sig,checkout:!!m.querySelector('[data-co]'),order:!!m.querySelector('[data-act="order"]')});}
    }).observe(document.body,{childList:true,subtree:true});
  },{once:true});
})();'''

class Browser:
    def __init__(self,private,upstream,spki,chrome,chromedriver,actor,display=None,xauthority=None):
        self.private=Path(private);self.private.mkdir(mode=0o700)
        self.actor=actor;self.port=port();self.session=None;self.process=None;self.tunnel=None
        self.http=[];self.net={};self.script_errors=[];self.script_error_count=0;self.cleanup_ok=False;self.command_errors=[]
        self.opener=build_opener(ProxyHandler({}))
        self.origin='http://127.0.0.1:'+str(self.port)
        self.tunnel=Tunnel(upstream);self.thread=threading.Thread(target=self.tunnel.serve_forever,daemon=True);self.thread.start()
        env={'PATH':'/usr/local/bin:/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':str(self.private)}
        try:
            need(isinstance(display,str) and re.fullmatch(r':[0-9]+(?:\.0)?',display) is not None,'HEADED_DISPLAY_REQUIRED')
            need(isinstance(xauthority,str) and Path(xauthority).is_file(),'OWNED_XAUTHORITY_REQUIRED')
            env.update(DISPLAY=display,XAUTHORITY=xauthority)
            self.process=subprocess.Popen([chromedriver,'--port='+str(self.port),'--allowed-ips=127.0.0.1','--log-level=OFF','--log-path=/dev/null'],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=self.private,env=env,start_new_session=True)
            until=time.monotonic()+15
            while True:
                try:
                    if self.raw('GET','/status').get('ready'):break
                except Exception:pass
                need(time.monotonic()<until and self.process.poll() is None,'CHROMEDRIVER_START')
                time.sleep(.04)
            args=['--no-sandbox','--disable-dev-shm-usage','--no-first-run','--no-default-browser-check',
                '--disable-background-networking','--disable-component-update','--disable-sync','--disable-default-apps',
                '--disable-quic','--disable-domain-reliability','--dns-prefetch-disable',
                '--force-webrtc-ip-handling-policy=disable_non_proxied_udp','--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication',
                '--password-store=basic','--use-mock-keychain','--remote-debugging-pipe','--window-size=1280,900',
                '--user-data-dir='+str(self.private/'profile'),'--proxy-server=http://127.0.0.1:'+str(self.tunnel.server_address[1]),
                '--proxy-bypass-list=<-loopback>','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
                '--ignore-certificate-errors-spki-list='+spki]
            caps={'browserName':'chrome','pageLoadStrategy':'eager','goog:chromeOptions':{'binary':chrome,'args':args},
                'goog:loggingPrefs':{'browser':'ALL','performance':'ALL'},'timeouts':{'implicit':0,'pageLoad':45000,'script':25000}}
            value=self.raw('POST','/session',{'capabilities':{'alwaysMatch':caps}})
            self.session=value['sessionId'];c=value['capabilities']
            self.versions={'browser':c.get('browserVersion'),'driver':c.get('chrome',{}).get('chromedriverVersion','').split(' ')[0],
                'automation':'W3C WebDriver HTTP through Python standard library','headed':True,'user_agent_override':False,'webdriver_signal_hidden':False,'responsive_emulation':True,'physical_phone':False,
                'chrome_sandbox':'disabled inside disposable owned GitHub VM; no host sandbox claim'}
            self.cdp('Network.enable',{})
            self.cdp('Network.setCacheDisabled',{'cacheDisabled':True})
            self.cdp('Network.setBypassServiceWorker',{'bypass':True})
            self.cdp('Page.addScriptToEvaluateOnNewDocument',{'source':OBSERVE})
            self.viewport(1280,900)
        except Exception as error:
            confirmed=self.close()
            error.browser_cleanup_confirmed=confirmed
            raise
    def raw(self,method,path,payload=None,timeout=50):
        body=json.dumps(payload,separators=(',',':'),ensure_ascii=True).encode() if payload is not None else None
        request=Request(self.origin+path,data=body,headers={'Content-Type':'application/json'},method=method)
        try:
            with self.opener.open(request,timeout=timeout) as r:raw=r.read(3*1024*1024+1)
        except HTTPError as e:
            raw=e.read(16384)
            try:failure=json.loads(raw).get('value',{})
            except Exception:failure={}
            category=failure.get('error') if failure.get('error') in WD_ERRORS else 'OTHER'
            net=network_error(failure.get('message',''))
            if len(self.command_errors)<20:self.command_errors.append({'category':category,'network_error':net})
            raise Stop('WEBDRIVER_'+net if net else 'WEBDRIVER_COMMAND_FAILED') from None
        need(len(raw)<=3*1024*1024,'WEBDRIVER_RESPONSE_BOUND')
        v=json.loads(raw).get('value');need(not(isinstance(v,dict) and 'error' in v),'WEBDRIVER_VALUE_ERROR')
        return v
    def command(self,method,path,payload=None):
        need(self.session is not None,'BROWSER_SESSION_MISSING')
        return self.raw(method,'/session/'+self.session+path,payload)
    def cdp(self,cmd,params):return self.command('POST','/goog/cdp/execute',{'cmd':cmd,'params':params})
    def viewport(self,width,height):
        return self.cdp('Emulation.setDeviceMetricsOverride',{'width':width,'height':height,'deviceScaleFactor':1,'mobile':False})
    def js(self,script,*args):return self.command('POST','/execute/sync',{'script':script,'args':list(args)})
    def async_js(self,script,*args):return self.command('POST','/execute/async',{'script':script,'args':list(args)})
    def goto(self,path):
        need(path.startswith('/') and not path.startswith('//'),'LOCAL_NAVIGATION_ONLY')
        self.command('POST','/url',{'url':ORIGIN+path})
    def wait(self,script,label,timeout=20):
        deadline=time.monotonic()+timeout
        while True:
            try:
                val=self.js(script)
                if val:return val
            except Stop:pass
            need(time.monotonic()<deadline,label)
            time.sleep(.04)
    def find(self,selector):return self.command('POST','/element',{'using':'css selector','value':selector})[ELEMENT]
    def click(self,selector):
        ref=self.find(selector);self.command('POST','/element/'+ref+'/click',{})
    def fill(self,selector,text):
        ref=self.find(selector);self.command('POST','/element/'+ref+'/clear',{})
        self.command('POST','/element/'+ref+'/value',{'text':text})
    def immediate_click_pair(self,first,second):
        # Both genuine mouse clicks in ONE W3C action sequence. No task sleep,
        # network wait, mutation wait or JS .click between the native actions.
        a=self.find(first);b=self.find(second)
        points=self.js('return Array.from(arguments).map(e=>{const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,visible:r.width>0&&r.height>0&&r.x+r.width/2>=0&&r.x+r.width/2<innerWidth&&r.y+r.height/2>=0&&r.y+r.height/2<innerHeight};});', {ELEMENT:a},{ELEMENT:b})
        need(all(p['visible'] for p in points),'FAST_CLICK_TARGET_NOT_VISIBLE')
        actions=[]
        for p in points:
            actions += [{'type':'pointerMove','duration':0,'origin':'viewport','x':round(p['x']),'y':round(p['y'])},{'type':'pointerDown','button':0},{'type':'pointerUp','button':0}]
        self.command('POST','/actions',{'actions':[{'type':'pointer','id':'qa748-mouse','parameters':{'pointerType':'mouse'},'actions':actions}]})
        return {'single_w3c_action_sequence':True,'explicit_inter_click_delay_ms':0,'wait_for_add_response':False,'wait_for_native_add_completion':False}
    def drain(self):
        browser_logs=self.command('POST','/log',{'type':'browser'}) or []
        for item in browser_logs:
            if item.get('source')=='javascript' and item.get('level')=='SEVERE':
                self.script_error_count+=1
                message=item.get('message','')
                category=next((x for x in ['TypeError','ReferenceError','SyntaxError','RangeError'] if x in message),'OTHER_JAVASCRIPT_ERROR')
                if len(self.script_errors)<30:self.script_errors.append({'category':category,'level':'SEVERE','source':'javascript'})
        logs=self.command('POST','/log',{'type':'performance'}) or []
        need(len(logs)<10000,'PERFORMANCE_LOG_BOUND')
        for row in logs:
            v=json.loads(row['message'])['message'];m=v['method'];p=v.get('params',{});rid=p.get('requestId')
            if m=='Network.requestWillBeSent':
                q=p.get('request',{});u=urlsplit(q.get('url',''))
                if u.hostname!=HOST:continue
                if not re.fullmatch(r'/[A-Za-z0-9_./-]*',u.path):continue
                action=parse_qs(u.query).get('action',[None])[0]
                if action not in ['password','code','resend','orders','order','today','badges','team','access']:action=None
                self.net[rid]={'actor':self.actor,'path':u.path,'method':q.get('method'),'action':action,'request_t':p.get('timestamp')}
            elif m=='Network.responseReceived' and rid in self.net:
                r=p['response'];self.net[rid].update(status=r.get('status'),mime_type=r.get('mimeType'),response_t=p.get('timestamp'))
                for name,key in [('cache-control','cache_control'),('allow','allowed_methods')]:
                    value=next((v for k,v in r.get('headers',{}).items() if k.lower()==name),None)
                    if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9 ,=_-]{0,120}',value):self.net[rid][key]=value
            elif m=='Network.loadingFinished' and rid in self.net:
                self.net[rid]['finished_t']=p.get('timestamp')
            elif m=='Network.loadingFailed' and rid in self.net:
                self.net[rid]['failed']=True;self.net[rid]['canceled']=p.get('canceled',False)
                self.net[rid]['network_error']=network_error(p.get('errorText','')) or 'OTHER'
        self.http=list(self.net.values())
        return self.http
    def response_body(self,path,method,action=None):
        deadline=time.monotonic()+15
        while True:
            self.drain();rows=[(rid,r) for rid,r in self.net.items() if r['path']==path and r['method']==method and r.get('status')==200 and r.get('finished_t') is not None and (action is None or r.get('action')==action)]
            if rows:break
            need(time.monotonic()<deadline,'EXPECTED_NATIVE_RESPONSE_MISSING')
            time.sleep(.04)
        v=self.cdp('Network.getResponseBody',{'requestId':rows[-1][0]})
        b=base64.b64decode(v['body']) if v.get('base64Encoded') else v['body'].encode()
        need(len(b)<1000000,'NATIVE_RESPONSE_BOUND');return json.loads(b)
    def safe_observations(self):
        self.drain()
        obs=self.js('return window.__qa748||{rows:[],errors:[]};')
        return {'http':self.http,'http_truncated':False,'observations':obs,'observation_scope':'CURRENT_DOCUMENT_ONLY',
            'webdriver_command_errors':self.command_errors,
            'browser_javascript_errors':self.script_errors,'browser_javascript_error_count':self.script_error_count,
            'browser_javascript_errors_truncated':self.script_error_count>len(self.script_errors),'versions':self.versions,
            'transport':{'mode':'FIXED_CONNECT_PROXY_TO_OWNED_IPV4_LOOPBACK','allowed_target':HOST+':443',
                'accepted_connections':self.tunnel.accepted,'denied_other_connections':self.tunnel.denied,'forwarded_nonloopback':self.tunnel.forwarded_nonloopback,
                'tls_exception':'ONLY_OWNED_CERTIFICATE_SPKI','host_wide_kernel_firewall_claimed':False}}
    def close(self):
        clean=True;group_absent=self.process is None
        if self.session:
            try:self.raw('DELETE','/session/'+self.session,timeout=3)
            except Exception:clean=False
            self.session=None
        if self.process:
            try:
                os.killpg(self.process.pid,signal.SIGTERM);self.process.wait(timeout=3)
            except ProcessLookupError:pass
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=2)
            except Exception:clean=False
            # Driver parent exit alone does not prove Chrome children stopped.
            # This is the explicitly created, owned process group only.
            try:os.killpg(self.process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            except Exception:clean=False
            deadline=time.monotonic()+2
            while True:
                try:os.killpg(self.process.pid,0)
                except ProcessLookupError:group_absent=True;break
                except Exception:break
                if time.monotonic()>=deadline:break
                time.sleep(.025)
            clean=clean and self.process.poll() is not None and group_absent
        if self.tunnel:
            try:self.tunnel.shutdown();self.tunnel.server_close();self.thread.join(1)
            except Exception:clean=False
        self.cleanup_ok=clean
        self.cleanup_details={'driver_stopped':self.process is None or self.process.poll() is not None,'owned_process_group_absent':group_absent,'completed':clean}
        return clean
