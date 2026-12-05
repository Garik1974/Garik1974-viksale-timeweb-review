"""Build the exact small test attachment; never copy raw native source archives."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
TASK='qa746-shop-login-browser-20261205-002'
REPO='Garik1974/Garik1974-viksale-timeweb-review'
BASE='091b28cd09cf3536104310331c02996f45da9808'
OUT=ROOT/'submission-002'
OUT.mkdir(exist_ok=True)

def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

rows=json.loads((ROOT/'environment-002/ATTACHMENT-FILES.json').read_text())['files']
browser=ROOT/'browser/chrome_flow.py'
rows += [{'path':'browser/chrome_flow.py','bytes':browser.stat().st_size,'sha256':sha(browser.read_bytes())}]
assert len(rows)==10 and len({r['path'] for r in rows})==10
for r in rows:
 p=ROOT/r['path'].replace('environment/','environment-002/',1);b=p.read_bytes()
 assert p.is_file() and not p.is_symlink() and len(b)==r['bytes'] and sha(b)==r['sha256']
 assert 'private-source' not in r['path']
 if p.suffix=='.py':ast.parse(b.decode())
rows.sort(key=lambda r:r['path'])
manifest={'schema':'viksale.qa746.browser-input/v1','source_baseline_commit':BASE,
          'purpose':'native customer/staff browser login and linked synthetic COD order only',
          'raw_native_application_source_included':False,'fixture_policy':'NATIVE_PASSWORD_AND_OWN_STAFF_OTP_SEC_DEV_CODE_0','original_default_device_policy_not_accepted':True,'files':rows}
bundle=OUT/'qa746-attachment.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,b in [(r['path'],(ROOT/r['path'].replace('environment/','environment-002/',1)).read_bytes()) for r in rows]+[('MANIFEST.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())]:
  info=zipfile.ZipInfo(name,(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
  z.writestr(info,b)
owned=ROOT/'runtime-002/windows_owned.py';boot=ROOT/'runtime-002/wsl_bootstrap.py'
runner=ROOT/'runtime-002/run_qa746.py'
text=runner.read_text()
for key,val in {'OWNED_SHA':sha(owned.read_bytes()),'BUNDLE_SHA':sha(bundle.read_bytes()),'BROWSER_SHA':sha(browser.read_bytes())}.items():
 text=re.sub(r'^'+key+r"='[^']*'",key+'='+repr(val),text,flags=re.M)
text=re.sub(r'^BUNDLE_SIZE=\d+',f'BUNDLE_SIZE={bundle.stat().st_size}',text,flags=re.M)
assert 'FINALIZE_' not in text
ast.parse(text);runner.write_text(text)
inputs={
 'qa73-commerce-concurrency-input-002.zip':{'repository_path':'uploads/qa743-shop-http-20261205-002/qa73-commerce-concurrency-input-002.zip','bytes':1362514,'sha256':'7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'},
 'qa65-inputs-v2.zip':{'repository_path':'uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip','bytes':2849929,'sha256':'41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0'},
 'wsl_bootstrap.py':{'repository_path':'uploads/qa743-shop-http-20261205-002/wsl_bootstrap.py','bytes':boot.stat().st_size,'sha256':sha(boot.read_bytes())},
}
uploads=[]
inputs['windows_owned.py']={'repository_path':'uploads/qa746-shop-login-browser-20261205-001/windows_owned.py','bytes':owned.stat().st_size,'sha256':sha(owned.read_bytes())}
for p in (bundle,runner):
 b=p.read_bytes();dest='uploads/'+TASK+'/'+p.name
 inputs[p.name]={'repository_path':dest,'bytes':len(b),'sha256':sha(b)}
 uploads.append({'path':dest,'bytes':len(b),'sha256':sha(b),'git_blob_sha1':gitsha(b),'content_base64':base64.b64encode(b).decode()})
entry=ROOT/'runtime-002/task_entry.py';text=entry.read_text()
text=re.sub(r'^PINS=.*$', 'PINS='+repr({k:v['sha256'] for k,v in inputs.items()}),text,flags=re.M)
ast.parse(text);entry.write_text(text)
task={'version':1,'name':'QA74-6 native P55/P59 browser login; fresh isolated sandbox only',
 'workers':1,'timeout_seconds':1800,'tasks':[{'id':TASK,'name':'QA746 real Chrome native customer and staff login; local-only mail; synthetic COD order',
 'code':text,'files':{k:{'repository_path':v['repository_path']} for k,v in inputs.items()},'env':{},'max_retries':0,'timeout_seconds':1800}]}
dump(OUT/(TASK+'.json'),task)
dump(OUT/'INPUT-RECEIPT.json',{'schema':'viksale.qa746.exact-inputs/v1','repository':REPO,'baseline_commit':BASE,
 'task_id':TASK,'input_files':inputs,'attachment':manifest,
 'task_entry_sha256':sha(entry.read_bytes()),'inbox_sha256':sha((OUT/(TASK+'.json')).read_bytes()),
 'new_uploads':[ {k:v for k,v in r.items() if k!='content_base64'} for r in uploads],
 'reused_archives_not_republished':True,'environment':'AGREED_FRESH_WINDOWS_WSL1_SANDBOX','timeweb_admission':'HOLD_UNCHANGED'})
dump(OUT/'UPLOADS.json',uploads)
print(json.dumps({'task_id':TASK,'attachment_bytes':bundle.stat().st_size,'attachment_sha256':sha(bundle.read_bytes()),'new_uploads':len(uploads),'reused_inputs':4,'attachment_files':len(rows)}))
