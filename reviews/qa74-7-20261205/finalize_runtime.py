"""Freeze an explicit candidate and the owned sandbox input; no execution here."""
from pathlib import Path
import ast,base64,hashlib,json,re,shutil,zipfile
R=Path(__file__).resolve().parent
TASK='qa747-shop-browser-candidate-20261205-001'
OUT=R/'submission';OUT.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
C=R/'candidate';C.mkdir(exist_ok=True)
baseline=json.loads((R/'environment/FULL-SOURCE-PINS.json').read_text())['files']
allfiles={f['path'].removeprefix('public_html/'):dict(f) for f in baseline}
changes=[]
for source_dir,kind in [('quote/candidate','source-supported routing integration'),('panel/candidate','exact native dependency recovery'),('appearance/candidate','exact native appearance dependency recovery')]:
    root=R/source_dir
    if not root.exists():continue
    for path in sorted(root.rglob('*')):
        if not path.is_file():continue
        rel=path.relative_to(root).as_posix();raw=path.read_bytes()
        assert not path.is_symlink() and len(raw)<1500000
        assert not any(c in rel for c in ('\\','..'))
        before=allfiles.get(rel)
        target=C/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        item={'path':rel,'operation':'replace' if before else 'add','before_sha256':before['sha256'] if before else None,
              'bytes':len(raw),'sha256':sha(raw),'kind':kind,'source_evidence':source_dir.split('/')[0]+'/SOURCE-PINS.json'}
        changes.append(item);allfiles[rel]={'path':'public_html/'+rel,'bytes':len(raw),'sha256':sha(raw)}
files=sorted(allfiles.values(),key=lambda x:x['path'])
fixtures=[]
fixture_root=R/'appearance/fixture'
if fixture_root.exists():
    for path in sorted(fixture_root.rglob('*')):
        if not path.is_file():continue
        rel=path.relative_to(fixture_root).as_posix();raw=path.read_bytes()
        assert rel not in allfiles and not path.is_symlink() and len(raw)<1500000
        dest=R/'fixture'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        fixtures.append({'path':rel,'bytes':len(raw),'sha256':sha(raw),'kind':'explicit synthetic test media; not native product visual'})
tree_sha=sha(json.dumps(files,separators=(',',':'),sort_keys=True).encode())
candidate={'schema':'viksale.qa747.candidate-pins/v1','baseline_results_commit':'19d21143d6f97b720732bd04b94f79b848591639',
 'baseline_application_commit':'091b28cd09cf3536104310331c02996f45da9808',
 'baseline_inner_sha256':'01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7',
 'source_lineage_commit':'00d76fdd0c078e675ad673cdfffe02339e819c48',
 'candidate_tree_sha256':tree_sha,'file_count':len(files),'changes':changes,'files':files,'synthetic_media_fixtures':fixtures,
 'native_auth_and_business_logic_modified':False,'gateway_application_route_fallbacks':False,
 'Timeweb':'HOLD_UNCHANGED','default_device_original_migration':'BLOCKED'}
dump(C/'CANDIDATE-PINS.json',candidate)
assert (R/'readiness/chrome_flow.py').is_file()
(R/'browser').mkdir(exist_ok=True);shutil.copyfile(R/'readiness/chrome_flow.py',R/'browser/chrome_flow.py')
selected=['browser/chrome_flow.py']+['environment/'+n for n in ('FULL-SOURCE-PINS.json','SQL-PROVENANCE.json','baseline_shop_runtime.py','customer-auth-ddl.sql','linux_flow.py','mail_preflight.php','mail_receiver.py','native-observer.php','synthetic-fixture-supplement.sql','route_probe.php')]
selected+=['candidate/CANDIDATE-PINS.json']+['candidate/'+x['path'] for x in changes]
selected+=['fixture/'+x['path'] for x in fixtures]
rows=[]
for rel in selected:
    path=R/rel;raw=path.read_bytes()
    if path.suffix=='.py':ast.parse(raw.decode())
    rows.append({'path':rel,'bytes':len(raw),'sha256':sha(raw)})
rows.sort(key=lambda x:x['path'])
manifest={'schema':'viksale.qa746.browser-input/v1','stage':'QA74-7',
    'candidate_tree_sha256':tree_sha,'source_baseline_commit':candidate['baseline_application_commit'],
    'native_auth_guards_changed':False,'files':rows}
bundle=OUT/'qa747-attachment.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in [(x['path'],(R/x['path']).read_bytes()) for x in rows]+[('MANIFEST.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())]:
        info=zipfile.ZipInfo(name,(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,raw)
runner=R/'runtime/run_qa747.py';text=runner.read_text()
for key,val in {'OWNED_SHA':sha((R/'runtime/windows_owned.py').read_bytes()),'BUNDLE_SHA':sha(bundle.read_bytes()),'BROWSER_SHA':sha((R/'browser/chrome_flow.py').read_bytes())}.items():
    text=re.sub(r'^'+key+r"='[^']*'",key+'='+repr(val),text,flags=re.M)
text=re.sub(r'^BUNDLE_SIZE=\d+',f'BUNDLE_SIZE={bundle.stat().st_size}',text,flags=re.M)
ast.parse(text);runner.write_text(text)
inputs={
 'qa73-commerce-concurrency-input-002.zip':{'repository_path':'uploads/qa743-shop-http-20261205-002/qa73-commerce-concurrency-input-002.zip','bytes':1362514,'sha256':'7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'},
 'qa65-inputs-v2.zip':{'repository_path':'uploads/qa65-site-build-20261205-002/qa65-inputs-v2.zip','bytes':2849929,'sha256':'41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0'},
 'wsl_bootstrap.py':{'repository_path':'uploads/qa743-shop-http-20261205-002/wsl_bootstrap.py','bytes':9093,'sha256':'a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415'},
 'windows_owned.py':{'repository_path':'uploads/qa746-shop-login-browser-20261205-001/windows_owned.py','bytes':5313,'sha256':'37e1f9418a9242f2f7acac732524f657eeb52184c58391f747af79fbed9003ae'}
}
uploads=[]
def upload(path,dest):
    raw=path.read_bytes();uploads.append({'path':dest,'bytes':len(raw),'sha256':sha(raw),'git_blob_sha1':gitsha(raw),'content_base64':base64.b64encode(raw).decode()})
for path in (bundle,runner):
    dest='uploads/'+TASK+'/'+path.name;raw=path.read_bytes();inputs[path.name]={'repository_path':dest,'bytes':len(raw),'sha256':sha(raw)};upload(path,dest)
for rel in ['CANDIDATE-PINS.json']+[x['path'] for x in changes]:upload(C/rel,'candidates/qa74-7-20261205/'+rel)
entry=R/'runtime/task_entry.py';text=entry.read_text();text=re.sub(r'^PINS=.*$', 'PINS='+repr({k:v['sha256'] for k,v in inputs.items()}),text,flags=re.M);ast.parse(text);entry.write_text(text)
task={'version':1,'name':'QA74-7 source-completed native shop candidate, isolated browser acceptance',
 'workers':1,'timeout_seconds':1800,'tasks':[{'id':TASK,'name':'QA747 native P55/P59 COD continuation and targeted readiness/appearance',
 'code':text,'files':{k:{'repository_path':v['repository_path']} for k,v in inputs.items()},'env':{},'max_retries':0,'timeout_seconds':1800}]}
dump(OUT/(TASK+'.json'),task)
dump(OUT/'INPUT-RECEIPT.json',{'schema':'viksale.qa747.exact-inputs/v1','task_id':TASK,'candidate_tree_sha256':tree_sha,
 'baseline_commit':'19d21143d6f97b720732bd04b94f79b848591639','input_files':inputs,'attachment':manifest,
 'inbox_sha256':sha((OUT/(TASK+'.json')).read_bytes()),'environment':'FRESH_WINDOWS_VM_OWNED_WSL1_REAL_CHROME',
 'source_candidate_changes':len(changes),'Timeweb':'HOLD_UNCHANGED','new_uploads':[{k:v for k,v in r.items() if k!='content_base64'} for r in uploads]})
dump(OUT/'UPLOADS.json',uploads)
print(json.dumps({'candidate_tree_sha256':tree_sha,'candidate_files':len(files),'changes':len(changes),'attachment_bytes':bundle.stat().st_size,'uploads':len(uploads),'attachment_files':len(rows)}))
