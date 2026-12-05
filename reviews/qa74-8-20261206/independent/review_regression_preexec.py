"""Independent QA748 source/archive checks and pure mocked observer contracts.

No application, database, browser, network, installation or workflow execution.
Only this reviewer's independent/ output is written.
"""
from __future__ import annotations
import ast
import copy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import subprocess
from types import SimpleNamespace
import zipfile
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
PKG=ROOT/'runtime/package'
OUT=ROOT/'independent'
BASE=ROOT.parent/'qa74-7'
OUTER=Path('/workspace/scratch/1f8ebefdf500/branches/board-schema/work/qa65-inputs-v2.zip')
COMMERCE=Path('/workspace/scratch/1f8ebefdf500/branches/shop-concurrency/qa73-commerce-concurrency-input-002.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):
    b=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(b),'sha256':sha(b)}
def need(v,reason):
    if not v:raise AssertionError(reason)
def load(p):return json.loads(p.read_bytes())
def extract(path,names):
    source=path.read_text();tree=ast.parse(source)
    body=[]
    for node in tree.body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in names:body.append(node)
        elif isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id in names for x in node.targets):body.append(node)
    return compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(path),'exec')
class Clock:
    def __init__(self):self.value=0.
    def monotonic(self):self.value+=.2;return self.value
    def sleep(self,n):self.value+=n

def observer_models():
    path=PKG/'race_probe.py'
    names={'PRODUCT_ADD','CART_LINK','INSTALL_OBSERVER','GEOMETRY','SNAPSHOT','STOP_OBSERVER','pointer_pair','run_fast_navigation'}
    ns={'re':re,'time':Clock()};exec(extract(path,names),ns)
    base={'observer_present':True,'origin_matches':True,'path':'/market/cart/',
        'cart_container':True,'product_present':False,'order_control_visible':True,
        'selected_synthetic_item':True,'quantity':1,'total':1599,
        'state':{'events':[{'event':'ADD_CLICK','at':10.,'trusted':True},{'event':'CART_CLICK','at':11.,'trusted':True}],
                 'errors':[],'stale_product_render':False,'cart_shell_observed':True,
                 'native_add_callback_observed':True,'native_add_callback_at':60.},
        'resources':[{'path':'/api/v7/shop/cart-set','start':10.1,'end':30.},
                     {'path':'/api/v7/shop/cart-count','start':31.,'end':50.},
                     {'path':'/api/v7/shop/cart','start':11.1,'end':35.},
                     {'path':'/api/v7/shop/quote','start':36.,'end':65.}]}
    specs=[]
    specs.append(('candidate_complete_overlap',copy.deepcopy(base),'PASS_NATIVE_FAST_PAIR_DOM',None))
    v=copy.deepcopy(base);v['state']['stale_product_render']=True
    specs.append(('baseline_stale_even_if_final_cart_recovers',v,'BLOCKED','NATIVE_STALE_REPAINT_OR_SCRIPT_ERROR'))
    v=copy.deepcopy(base);v['state']['events'][1]['at']=55.
    specs.append(('no_actual_overlap',v,'BLOCKED','REQUIRED_NATIVE_RACE_WINDOW_NOT_OBSERVED'))
    v=copy.deepcopy(base);v['resources'].append({'path':'/api/v7/shop/cart-count','start':32.,'end':51.})
    specs.append(('ambiguous_second_count',v,'BLOCKED','REQUIRED_NATIVE_RACE_WINDOW_NOT_OBSERVED'))
    v=copy.deepcopy(base);v['state']['native_add_callback_observed']=False;v['state']['native_add_callback_at']=None
    specs.append(('callback_not_observed',v,'BLOCKED','REQUIRED_NATIVE_RACE_WINDOW_NOT_OBSERVED'))
    v=copy.deepcopy(base);v['quantity']=0
    specs.append(('early_cart_has_no_item',v,'BLOCKED','NATIVE_CART_OR_QUOTE_NOT_SETTLED_TO_EXPECTED_SYNTHETIC_ITEM'))
    v=copy.deepcopy(base);v['state']['events'][1]['trusted']=False
    specs.append(('untrusted_click',v,'BLOCKED','NATIVE_TRUSTED_CLICK_PAIR_NOT_OBSERVED'))
    results=[]
    for name,snapshot,status,reason in specs:
        calls=[];ns['time']=Clock()
        def command(method,path,payload):
            calls.append((method,path,payload))
            if path=='/execute/sync':
                s=payload['script']
                if s==ns['GEOMETRY']:return {'add':{'x':10,'y':20},'cart':{'x':100,'y':20},'product_present':True,'add_busy':False,'existing_stepper':False,'path':'/market/p/32055/'}
                if s==ns['SNAPSHOT']:return copy.deepcopy(snapshot)
                if s==ns['INSTALL_OBSERVER']:return {'installed':True,'start':0}
                if s==ns['STOP_OBSERVER']:return True
                raise AssertionError('UNRECOGNIZED_SCRIPT')
            need(path=='/actions' and method in ('POST','DELETE'),'ONLY_POINTER_INPUT')
            return None
        r=ns['run_fast_navigation'](command,origin='https://qa746-shop.example.test',observation_timeout=1)
        need(r['status']==status and r.get('reason')==reason,'MOCK_RACE_'+name)
        actions=[x for x in calls if x[0]=='POST' and x[1]=='/actions']
        need(len(actions)==1,'ONE_POINTER_COMMAND')
        seq=actions[0][2]['actions'][0]['actions']
        need([x['type'] for x in seq]==['pointerMove','pointerDown','pointerUp']*2,'SIX_POINTER_TICKS')
        need(all(x.get('duration',0)==0 for x in seq),'ZERO_EXPLICIT_DELAY')
        need(r.get('observer_removed') and r.get('pointer_actions_released'),'OBSERVER_RELEASE')
        results.append({'case':name,'actual_status':r['status'],'reason':r.get('reason'),'single_six_tick_zero_pause_input':True})
    return results

def cleanup_models():
    source=(PKG/'webdriver.py').read_text();tree=ast.parse(source)
    klass=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Browser')
    func=next(x for x in klass.body if isinstance(x,ast.FunctionDef) and x.name=='close')
    code=compile(ast.fix_missing_locations(ast.Module(body=[func],type_ignores=[])),'Browser.close AST','exec')
    rows=[]
    for retained in (False,True):
        signals=[];clock=Clock()
        def killpg(pid,sig):
            signals.append(sig)
            if sig==0 and not retained:raise ProcessLookupError()
        ns={'os':SimpleNamespace(killpg=killpg),'signal':signal,'subprocess':subprocess,'time':clock}
        exec(code,ns)
        timeouts=[]
        b=SimpleNamespace(session='synthetic-private-id-not-exported',process=SimpleNamespace(pid=12345,wait=lambda timeout:0,poll=lambda:0),tunnel=None,
                          raw=lambda method,path,timeout:timeouts.append(timeout))
        actual=ns['close'](b)
        need(actual is (not retained),'CLEANUP_LIVE_GROUP_MUST_FAIL')
        need(signal.SIGKILL in signals and 0 in signals and timeouts==[3],'OWNED_GROUP_FINAL_KILL_AND_PROBE')
        rows.append({'case':'group_remains' if retained else 'group_absent','cleanup_confirmed':actual,'details':b.cleanup_details})
    return rows

def main():
    freeze=load(ROOT/'runtime/RUNTIME-FREEZE.json')
    pins=[]
    for entry in freeze['files']:
        actual=pin(ROOT/entry['path']);need(actual==entry,'FREEZE_PIN_'+entry['path']);pins.append(actual)
    manifest=load(ROOT/'runtime/INPUT-MANIFEST.json')
    with zipfile.ZipFile(ROOT/'runtime/qa748-input.zip') as z:
        infos=z.infolist();names=[x.filename for x in infos]
        expected={x['path']:x for x in manifest['files']}
        need(len(names)==30 and len(set(names))==30 and len(expected)==29 and set(names)==set(expected)|{'MANIFEST.json'},'ZIP_MEMBERS')
        need(z.read('MANIFEST.json')==(ROOT/'runtime/INPUT-MANIFEST.json').read_bytes(),'MANIFEST_EXACT')
        for info in infos:
            p=PurePosixPath(info.filename)
            need(not p.is_absolute() and '..' not in p.parts and '\\' not in info.filename and p.as_posix()==info.filename and not info.flag_bits&1 and not stat.S_ISLNK(info.external_attr>>16),'ZIP_PATH')
            if info.filename=='MANIFEST.json':continue
            data=z.read(info);e=expected[info.filename]
            need(len(data)==e['bytes'] and sha(data)==e['sha256'] and data==(PKG/info.filename).read_bytes(),'ZIP_PIN_'+info.filename)
    outer=OUTER.read_bytes();commerce=COMMERCE.read_bytes()
    need(len(outer)==2849929 and sha(outer)=='41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0','OUTER')
    need(len(commerce)==1362514 and sha(commerce)=='7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6','COMMERCE')
    with zipfile.ZipFile(io.BytesIO(outer)) as z:inner=z.read('extras/p55-source-136.zip')
    need(sha(inner)=='01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7','INNER')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:base={n:z.read(n) for n in z.namelist()}
    need(len(base)==136,'BASE_COUNT')
    candidate_trees={}
    for folder in ('baseline-candidate','candidate'):
        spec=load(PKG/folder/'CANDIDATE-PINS.json');tree=base.copy()
        for e in spec['changes']:
            before=tree.get(e['path']);need((before is None and e['before_sha256'] is None) or (before is not None and sha(before)==e['before_sha256']),'BEFORE_PIN')
            b=(PKG/folder/e['path']).read_bytes();need(len(b)==e['bytes'] and sha(b)==e['sha256'],'AFTER_PIN');tree[e['path']]=b
        rows=sorted([{'path':'public_html/'+n,'bytes':len(b),'sha256':sha(b)} for n,b in tree.items()],key=lambda x:x['path'])
        digest=sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
        need(digest==spec['candidate_tree_sha256'] and len(rows)==140 and rows==spec['files'],'TREE_PIN_'+folder)
        candidate_trees[folder]=(tree,digest)
    old,oldsha=candidate_trees['baseline-candidate'];new,newsha=candidate_trees['candidate']
    delta=sorted(n for n in new if old[n]!=new[n]);need(delta==['js/vs-shop.min.js','lib/VsPublicBrowse.php'],'ONLY_TWO_APP_FILES')
    need(new['js/vs-shop.min.js']==old['js/vs-shop.min.js'].replace(b"toast('\xd0\xa2\xd0\xbe\xd0\xb2\xd0\xb0\xd1\x80 \xd0\xb2 \xd0\xba\xd0\xbe\xd1\x80\xd0\xb7\xd0\xb8\xd0\xbd\xd0\xb5');paintProd();",b"toast('\xd0\xa2\xd0\xbe\xd0\xb2\xd0\xb0\xd1\x80 \xd0\xb2 \xd0\xba\xd0\xbe\xd1\x80\xd0\xb7\xd0\xb8\xd0\xbd\xd0\xb5');if(main.contains(b))paintProd();",1),'EXACT_RACE_GUARD')
    need(new['lib/VsPublicBrowse.php']==old['lib/VsPublicBrowse.php'].replace(b"'cart-count','fav-ids','orders'",b"'cart-count','fav-ids','summary','orders'",1),'EXACT_SUMMARY_BINDING')
    unchanged=[]
    with zipfile.ZipFile(BASE/'runs/003/qa747-attachment.zip') as z:
        for name in ['baseline_shop_runtime.py','native-observer.php','mail_receiver.py','mail_preflight.php','customer-auth-ddl.sql','synthetic-fixture-supplement.sql']:
            need(z.read('environment/'+name)==(PKG/'environment'/name).read_bytes(),'UNCHANGED_SECURITY_TRANSPORT_'+name)
            unchanged.append(pin(PKG/'environment'/name))
        oldflow=ast.parse(z.read('environment/linux_flow.py'));newflow=ast.parse((PKG/'environment/linux_flow.py').read_bytes())
        for function in ('bootstrap','make_runtime'):
            a=next(x for x in oldflow.body if isinstance(x,ast.FunctionDef) and x.name==function)
            b=next(x for x in newflow.body if isinstance(x,ast.FunctionDef) and x.name==function)
            if function=='bootstrap':need(ast.dump(a)==ast.dump(b),'BOOTSTRAP_AST_UNCHANGED')
    need((PKG/'summary-fixture.sql').read_bytes()==b'INSERT INTO vs_shop_follows (user_id, company_id) VALUES (32002, 32001);\n','EXACT_BUSINESS_FIXTURE')
    need((PKG/'race_probe.py').read_bytes()==(ROOT/'race/browser_probe.py').read_bytes(),'RACE_AUTHOR_EXACT')
    need((PKG/'appearance_probe.py').read_bytes()==(ROOT/'appearance/browser_probe.py').read_bytes(),'APPEARANCE_AUTHOR_EXACT')
    py=[ROOT/'runtime/dispatch.py',ROOT/'runtime/run_cases.py',*PKG.rglob('*.py')]
    for p in py:ast.parse(p.read_bytes())
    coordinator=(ROOT/'runtime/run_cases.py').read_text();dispatch=(ROOT/'runtime/dispatch.py').read_text()
    need('communicate(timeout=180)' in coordinator and 'communicate(timeout=60)' in coordinator and 'communicate(timeout=10)' in coordinator,'BOUNDED_COORDINATOR')
    need('timeout=1400' in dispatch and 'timeout-minutes: 25' in (ROOT/'runtime/qa748-no-install.yml').read_text(),'OUTER_BUDGET')
    historical=BASE/'evidence/003/QA747-EXECUTOR-RESULT.json'
    need(sha(historical.read_bytes())=='e62e83a4f9a9f1b98934235c141b6c4a6e09bb9ed47745d49c1cc15eac1899b9','IMMUTABLE_ORDER_EVIDENCE')
    r={'schema':'viksale.qa748.regression-preexecution-mechanical-review/v1','status':'PASS',
       'reviewer':'/root/device','checked_at_utc':datetime.now(timezone.utc).isoformat(),'checked_at_moscow':datetime.now(ZoneInfo('Europe/Moscow')).isoformat(),
       'freeze_files':pins,'archive_members':30,'payload_members':29,'archive_manifest_exact':True,'every_local_packaged_byte_exact':True,
       'candidate':{'baseline_tree_sha256':oldsha,'new_tree_sha256':newsha,'native_files':140,'modified_files':delta,'other_138_files_exact':True},
       'unchanged_security_transport':unchanged,'bootstrap_AST_unchanged':True,'new_business_fixture_only':'summary-fixture.sql',
       'python_AST_files':[str(p.relative_to(ROOT)) for p in py],
       'observer_contract_models':observer_models(),'cleanup_contract_models':cleanup_models(),
       'timeout_budget':{'cases':4,'execution_each_seconds':180,'cleanup_each_seconds':60,'forced_wait_each_seconds':10,'case_ceiling_total_seconds':1000,'dispatch_seconds':1400,'workflow_seconds':1500},
       'historical_order_003_sha256':sha(historical.read_bytes()),
       'reviewer_actions':{'application_or_browser_runs':0,'database_or_mail_operations':0,'installations':0,'network_or_workflow_actions':0,'edits_to_authored_runtime_candidate_or_probes':0}}
    (OUT/'REGRESSION-MECHANICAL-REVIEW.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':r['status'],'bundle':next(x for x in pins if x['path'].endswith('.zip')),'tree':newsha,'observer_models':len(r['observer_contract_models']),'cleanup_models':len(r['cleanup_contract_models'])}))
if __name__=='__main__':main()
