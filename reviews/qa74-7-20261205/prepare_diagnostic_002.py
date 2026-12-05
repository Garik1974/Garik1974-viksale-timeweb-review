"""Freeze a bounded diagnostic input. Preserve application bytes and all 001 files."""
from pathlib import Path
import ast,base64,hashlib,json,re,zipfile
R=Path(__file__).resolve().parent
T='qa747-shop-browser-candidate-20261205-002'
O=R/'runs/002';O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
old=R/'submission/qa747-attachment.zip'
assert sha(old.read_bytes())=='cb131e09c206d018cfedbfe58cba5241827ca3f8bb6d1efec7864a5d6cde603b'
with zipfile.ZipFile(old) as z:files={n:z.read(n) for n in z.namelist()}
manifest=json.loads(files.pop('MANIFEST.json'))
browser=(R/'readiness/diagnostic/chrome_flow.py').read_bytes()
assert sha(browser)=='7e208cb19c0d2630fc3c4452881066694bde93e3bd6e7eb3c8aedccd43a67345'
ast.parse(browser.decode());files['browser/chrome_flow.py']=browser
linux=files['environment/linux_flow.py'].decode()
oldfilter="('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp')"
newfilter="('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp','/admin2/assets/vs-dash.min.css','/admin2/assets/vs-dash-shop.min.css')"
assert linux.count(oldfilter)==1
linux=linux.replace(oldfilter,newfilter);ast.parse(linux)
files['environment/linux_flow.py']=linux.encode()
for path,b in files.items():
    dest=O/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
manifest['stage']='QA74-7 diagnostic002, same candidate'
manifest['diagnostic_scope']='Only fresh ordinary login prerequisites, P55 cart/quote controls and P59 orders/styles. No checkout, confirmation, customer orders, Today or same-order repetition.'
manifest['files']=sorted([{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in files.items()],key=lambda x:x['path'])
dump(O/'MANIFEST.json',manifest)
bundle=O/'qa747-attachment.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for path,b in list(files.items())+[('MANIFEST.json',(O/'MANIFEST.json').read_bytes())]:
        info=zipfile.ZipInfo(path,(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b)
runner=(R/'runtime/run_qa747.py').read_text().replace('qa747-shop-browser-candidate-20261205-001',T)
runner=runner.replace("'phase']='REAL_CHROME_NATIVE_LOGINS_AND_LINKED_ORDER'","'phase']='REAL_CHROME_CART_STYLES_DIAGNOSTIC'")
runner=runner.replace("'workflow_changed':False,","'workflow_changed':False,'diagnostic_only':True,'candidate_unchanged_from_qa747_001':True,")
for k,v in {'BUNDLE_SHA':sha(bundle.read_bytes()),'BROWSER_SHA':sha(browser)}.items():runner=re.sub(r'^'+k+r"='[^']*'",k+'='+repr(v),runner,flags=re.M)
runner=re.sub(r'^BUNDLE_SIZE=\d+',f'BUNDLE_SIZE={bundle.stat().st_size}',runner,flags=re.M)
ast.parse(runner);(O/'run_qa747.py').write_text(runner)
inputs=json.loads((R/'submission/INPUT-RECEIPT.json').read_text())['input_files']
uploads=[]
for name in ('qa747-attachment.zip','run_qa747.py'):
    b=(O/name).read_bytes();path='uploads/'+T+'/'+name
    inputs[name]={'repository_path':path,'bytes':len(b),'sha256':sha(b)}
    uploads.append({'path':path,'bytes':len(b),'sha256':sha(b),'git_blob_sha1':gitsha(b),'content_base64':base64.b64encode(b).decode()})
entry=(R/'runtime/task_entry.py').read_text().replace('qa747-shop-browser-candidate-20261205-001',T)
entry=re.sub(r'^PINS=.*$', 'PINS='+repr({n:x['sha256'] for n,x in inputs.items()}),entry,flags=re.M)
ast.parse(entry);(O/'task_entry.py').write_text(entry)
task={'version':1,'name':'QA74-7 bounded cart and stylesheet diagnostic on unchanged candidate','workers':1,'timeout_seconds':1800,
 'tasks':[{'id':T,'name':'QA747 diagnostic002 ordinary login prerequisites, P55 cart and P59 styles only','code':entry,
 'files':{n:{'repository_path':v['repository_path']} for n,v in inputs.items()},'env':{},'max_retries':0,'timeout_seconds':1800}]}
dump(O/(T+'.json'),task)
dump(O/'UPLOADS.json',uploads)
candidate=json.loads(files['candidate/CANDIDATE-PINS.json'])
dump(O/'INPUT-RECEIPT.json',{'schema':'viksale.qa747.diagnostic-input/v1','task_id':T,'candidate_tree_sha256':candidate['candidate_tree_sha256'],
 'same_application_candidate_as_run001':True,'source_001_attachment_sha256':sha(old.read_bytes()),'input_files':inputs,
 'attachment':manifest,'inbox_sha256':sha((O/(T+'.json')).read_bytes()),'application_changes_since001':[],
 'environment_changes_since001':['Retain bounded MIME/byte/SHA receipts for two exact pinned P59 CSS files'],
 'browser_changes':'readiness/diagnostic/SOURCE-PINS.json','new_uploads':[{k:v for k,v in x.items() if k!='content_base64'} for x in uploads],
 'credentials_sessions_or_OTP_persisted':False,'Timeweb':'HOLD_UNCHANGED'})
print(json.dumps({'task':T,'bundle_bytes':bundle.stat().st_size,'bundle_sha256':sha(bundle.read_bytes()),'browser_sha256':sha(browser),
 'same_candidate':candidate['candidate_tree_sha256'],'application_changes_since001':0}))
