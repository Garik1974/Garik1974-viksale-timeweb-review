"""Independent read-only verification of the currently frozen QA747 input.

No application, browser, database, network or task runner is executed.
Only files in this independent review directory are written.
"""
from __future__ import annotations
import ast
import copy
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import unicodedata
import zipfile

R = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
B = Path('/workspace/scratch/1f8ebefdf500/qa74-6')
sha = lambda b: hashlib.sha256(b).hexdigest()
gitsha = lambda b: hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def size(v): return len(json.dumps(v, ensure_ascii=True, separators=(',', ':')).encode())
def read(p): return json.loads(p.read_bytes())
def dump(name, v): (OUT/name).write_text(json.dumps(v, ensure_ascii=False, indent=2)+'\n')
def constants(p):
    tree = ast.parse(p.read_text())
    result = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0], ast.Name):
            try: result[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError,TypeError): pass
    return result

receipt = read(R/'submission/INPUT-RECEIPT.json')
pins = read(R/'candidate/CANDIDATE-PINS.json')
bundle = R/'submission/qa747-attachment.zip'
sources = {
    'qa65-inputs-v2.zip': Path('/workspace/scratch/1f8ebefdf500/branches/board-schema/work/qa65-inputs-v2.zip'),
    'qa73-commerce-concurrency-input-002.zip': Path('/workspace/scratch/1f8ebefdf500/branches/shop-concurrency/qa73-commerce-concurrency-input-002.zip'),
    'wsl_bootstrap.py': R/'runtime/wsl_bootstrap.py',
    'windows_owned.py': R/'runtime/windows_owned.py',
    'run_qa747.py': R/'runtime/run_qa747.py',
    'qa747-attachment.zip': bundle,
}
input_rows=[]
for name, expected in receipt['input_files'].items():
    raw=sources[name].read_bytes()
    assert len(raw)==expected['bytes'] and sha(raw)==expected['sha256'], name
    input_rows.append({'path':expected['repository_path'],'bytes':len(raw),'sha256':sha(raw),'git_blob_sha1':gitsha(raw),'exact':True})

with zipfile.ZipFile(bundle) as z:
    entries=z.infolist(); names=[x.filename for x in entries]
    assert len(names)==19 and len(names)==len(set(names))==len(set(unicodedata.normalize('NFC',n).casefold() for n in names))
    assert sum(x.file_size for x in entries)<6000000
    manifest=json.loads(z.read('MANIFEST.json'))
    assert manifest==receipt['attachment']
    expected={f['path']:f for f in manifest['files']}
    assert set(names)==set(expected)|{'MANIFEST.json'}
    for x in entries:
        p=PurePosixPath(x.filename)
        assert not p.is_absolute() and p.parts and '..' not in p.parts and p.as_posix()==x.filename
        assert '\\' not in x.filename and not x.is_dir() and not stat.S_ISLNK(x.external_attr>>16) and not x.flag_bits&1
        assert x.file_size<1500000
        raw=z.read(x)
        if x.filename!='MANIFEST.json':
            assert raw==(R/x.filename).read_bytes()
            assert len(raw)==expected[x.filename]['bytes'] and sha(raw)==expected[x.filename]['sha256']

with zipfile.ZipFile(sources['qa65-inputs-v2.zip']) as z:
    inner=z.read('extras/p55-source-136.zip')
    assembly=z.read('review/p55-p59/QA65-P55-P59-NATIVE-PINNED-ASSEMBLY.json')
assert sha(inner)==pins['baseline_inner_sha256']
with zipfile.ZipFile(io.BytesIO(inner)) as z:
    native={n:z.read(n) for n in z.namelist()}
baseline=[{'path':'public_html/'+n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(native.items())]
assert len(baseline)==136 and baseline==read(R/'environment/FULL-SOURCE-PINS.json')['files']
auth={n:sha(b) for n,b in native.items() if n.startswith('lib/auth/') or n in ('api/v7/admin-login.php','lib/dash/VsAdminGuard.php','lib/dash/VsDashAccess.php','index.php')}
for change in pins['changes']:
    n=change['path']; raw=(R/'candidate'/n).read_bytes()
    assert sha(raw)==change['sha256'] and len(raw)==change['bytes']
    assert change['before_sha256']==(sha(native[n]) if n in native else None)
    assert change['operation']==('replace' if n in native else 'add')
    native[n]=raw
files=[{'path':'public_html/'+n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(native.items())]
tree=sha(json.dumps(files,separators=(',',':'),sort_keys=True).encode())
assert len(files)==140 and files==pins['files'] and tree==pins['candidate_tree_sha256']==receipt['candidate_tree_sha256']
assert all(sha(native[n])==h for n,h in auth.items())
assert {c['path'] for c in pins['changes']}=={'lib/VsPublicBrowse.php','api/v7/admin-dash.php','lib/dash/VsDashLegacy.php','admin2/assets/viksale-logo-text-293x88.png','admin2/assets/viksale-logo-text-293x88-light.png'}
assert len(pins['synthetic_media_fixtures'])==1
for f in pins['synthetic_media_fixtures']:
    assert f['path'] not in native
    raw=(R/'fixture'/f['path']).read_bytes()
    assert len(raw)==f['bytes'] and sha(raw)==f['sha256']

qa33=Path('/workspace/scratch/0dc23e5eb6be/qa65/recovered-library/VikSale-P55-P59-QA33.zip')
assembly_data=json.loads(assembly)
qa33sha=sha(qa33.read_bytes())
assert qa33sha=='d50084e1d29b1a1a85c1edb7f58bd418b5ac111801e25f0375470a23fdada221'
assert qa33sha in json.dumps(assembly_data)
with zipfile.ZipFile(qa33) as z:
    contracts=z.read('evidence/contracts.json')
    assert 'Garik1974/COPY-VikSale@'+pins['source_lineage_commit'] in contracts.decode()

unchanged=[]
for n in ('FULL-SOURCE-PINS.json','SQL-PROVENANCE.json','baseline_shop_runtime.py','customer-auth-ddl.sql','mail_preflight.php','mail_receiver.py','native-observer.php','synthetic-fixture-supplement.sql'):
    raw=(R/'environment'/n).read_bytes()
    assert raw==(B/'environment-002'/n).read_bytes()
    unchanged.append({'path':'environment/'+n,'sha256':sha(raw),'equal_QA746002':True})
for n in ('windows_owned.py','wsl_bootstrap.py'):
    raw=(R/'runtime'/n).read_bytes()
    assert raw==(B/'runtime-002'/n).read_bytes()
    unchanged.append({'path':'runtime/'+n,'sha256':sha(raw),'equal_QA746002':True})

python_paths=[R/'prepare_runtime.py',R/'finalize_runtime.py',R/'browser/chrome_flow.py']+sorted((R/'runtime').glob('*.py'))+sorted((R/'environment').glob('*.py'))
python_rows=[]
for p in python_paths:
    raw=p.read_bytes(); tree_ast=ast.parse(raw.decode())
    python_rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':sha(raw),'ast':'PASS'})
    for node in tree_ast.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('STAGE','EXTRACT','PROVISION_GUARD'):
            ast.parse(ast.literal_eval(node.value))
runner=constants(R/'runtime/run_qa747.py')
assert runner['BUNDLE_SHA']==sha(bundle.read_bytes()) and runner['BUNDLE_SIZE']==bundle.stat().st_size
assert runner['BROWSER_SHA']==sha((R/'browser/chrome_flow.py').read_bytes())
assert runner['BOOT_SHA']==sha((R/'runtime/wsl_bootstrap.py').read_bytes())
assert runner['OWNED_SHA']==sha((R/'runtime/windows_owned.py').read_bytes())
entry=constants(R/'runtime/task_entry.py')
assert entry['PINS']=={k:v['sha256'] for k,v in receipt['input_files'].items()}
task_path=R/'submission'/(receipt['task_id']+'.json')
task=read(task_path)
assert sha(task_path.read_bytes())==receipt['inbox_sha256']
assert task['workers']==1 and task['timeout_seconds']==1800 and len(task['tasks'])==1
assert task['tasks'][0]['max_retries']==0 and task['tasks'][0]['env']=={}
assert task['tasks'][0]['code']==(R/'runtime/task_entry.py').read_text()
assert {k:v['repository_path'] for k,v in task['tasks'][0]['files'].items()}=={k:v['repository_path'] for k,v in receipt['input_files'].items()}

remote=read(OUT/'SOURCE-READBACK.json')
for item in remote['php']:
    raw=(R/'candidate'/item['path']).read_bytes()
    assert len(raw)==item['bytes'] and sha(raw)==item['sha256'] and gitsha(raw)==item['git_blob']
for item in remote['assets']:
    raw=(R/'candidate'/item['path']).read_bytes()
    assert len(raw)==item['bytes'] and gitsha(raw)==item['git_blob']

# Execute only the standalone pure report-limiting function extracted by AST.
# This does not import/run browser, application, database or environment code.
mod=ast.parse((R/'browser/chrome_flow.py').read_text())
fun=next(n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name=='bound_report')
def check(condition,reason):
    if not condition: raise AssertionError(reason)
ns={'json':json,'need':check}
exec(compile(ast.Module(body=[fun],type_ignores=[]),'<independent-pure-browser-report-bound>','exec'),ns)
stress={'http_observations':[{'http':200,'resource_type':'image','path':'/uploads/biz/p/qa32-sample.webp','safe_padding':'a'*240} for _ in range(240)],'readiness_lifecycle':[{'event':'load','path':'/market/','safe_padding':'b'*180} for _ in range(100)],'readiness_snapshots':[],'steps':[]}
before=size({'event':'BROWSER_STOPPED','report':stress})+1
ns['bound_report'](stress)
after=size({'event':'BROWSER_STOPPED','report':stress})+1
assert after<65536 and stress['http_observations_truncated']

# Reproduce the review finding with valid bounded native record shapes, then
# validate the root-authored fix without importing or starting its runtime.
env_ast=ast.parse((R/'environment/linux_flow.py').read_text())
env_fun=next(n for n in env_ast.body if isinstance(n,ast.FunctionDef) and n.name=='bounded_native_report')
env_ns={'json':json,'need':check}
exec(compile(ast.Module(body=[env_fun],type_ignores=[]),'<independent-pure-native-report-bound>','exec'),env_ns)
old=read(B/'evidence/002/QA746-EXECUTOR-RESULT.json')['native']
native_stress=copy.deepcopy(old)
native_stress['native_http']['traces']=[copy.deepcopy(max(old['native_http']['traces'],key=size)) for _ in range(70)]
asset={'method':'GET','path':'/admin2/assets/viksale-logo-text-293x88-light.png','status':200,
       'dispatch':'PINNED_STATIC','native_error_label':None,
       'static':{'bytes':21173,'sha256':'5'*64,'content_type':'image/png'}}
native_stress['gateway']['rows']=[copy.deepcopy(asset) for _ in range(100)]
native_stress['gateway']['changed_static_assets']=[copy.deepcopy(asset) for _ in range(250)]
native_stress['sources'].update(application_bytes_modified=True,native_baseline_verified_files=136,candidate_files=140,
    candidate_tree_sha256=pins['candidate_tree_sha256'],candidate_changes=pins['changes'],
    source_lineage_commit=pins['source_lineage_commit'],native_auth_code_modified=False,
    synthetic_media_fixtures=pins['synthetic_media_fixtures'])
preserved_keys=['status','steps','sources','fixture','environment','mail_preflight','safe_php_diagnostics',
                'database_postconditions','mail_events','mail_receiver','source_after_run','cleanup']
critical={k:copy.deepcopy(native_stress[k]) for k in preserved_keys}
native_aggregates={k:copy.deepcopy(v) for k,v in native_stress['native_http'].items() if k not in ('traces','traces_truncated')}
native_before=size({'event':'STOPPED','report':native_stress})+1
env_ns['bounded_native_report'](native_stress)
native_after=size({'event':'STOPPED','report':native_stress})+1
assert native_before>65536 and native_after<65536
assert critical=={k:native_stress[k] for k in preserved_keys}
assert native_aggregates=={k:v for k,v in native_stress['native_http'].items() if k not in ('traces','traces_truncated')}
assert native_stress['evidence_retention']['duplicate_changed_asset_rows_removed']==249
assert native_stress['evidence_retention']['gateway_rows_removed']>0
assert len(native_stress['gateway']['changed_static_assets'])==1
critical_overflow={'status':'BLOCKED','critical':'x'*65000}
try: env_ns['bounded_native_report'](critical_overflow)
except AssertionError as error: assert str(error)=='NATIVE_CRITICAL_RECEIPT_BOUND'
else: raise AssertionError('critical report overflow must fail closed')

when=datetime.now(timezone.utc)
result={'schema':'viksale.qa747.independent-preexecution-bytechecks/v1','status':'PASS','reviewer':'/root/device',
    'checked_at_utc':when.isoformat(),'checked_at_moscow':when.astimezone(timezone(timedelta(hours=3))).isoformat(),
    'environment':'READ_ONLY_LOCAL_SOURCE_AND_AUTHORIZED_GITHUB_CONNECTOR','application_executed':False,'browser_executed':False,'Timeweb_requests':0,
    'candidate_tree_sha256':tree,'baseline_native_files':136,'candidate_native_files':140,'candidate_changes':5,'explicit_synthetic_media_files':1,
    'auth_and_native_index_unchanged_files':len(auth),'auth_pins':auth,
    'inputs':input_rows,'inbox_sha256':receipt['inbox_sha256'],'attachment_entries':len(entries),'attachment_members':manifest['files'],
    'unchanged_QA746002':unchanged,'python_ast':python_rows,
    'lineage':{'assembly_sha256':sha(assembly),'qa33_sha256':qa33sha,'contracts_sha256':sha(contracts),'origin':pins['source_lineage_commit']},
    'pure_browser_report_limiter':{'input_frame_bytes':before,'output_frame_bytes_including_newline':after,'pipe_limit':65536,'status':'PASS','truncation':stress['output_bound']},
    'pure_native_report_limiter':{'original_issue':'PREEXEC_001_NATIVE_FINAL_FRAME_OVERFLOW','input_frame_bytes':native_before,
        'output_frame_bytes_including_newline':native_after,'pipe_limit':65536,'status':'PASS_FIXED_BY_ROOT',
        'critical_sections_and_native_aggregates_unchanged':True,'unbounded_critical_section_fails_closed':True,
        'retention':native_stress['evidence_retention']},
    'runtime_acceptance':'NOT_RUN_BY_REVIEWER','default_new_device_policy':'BLOCKED_UNCHANGED','hosting':'HOLD_UNCHANGED'}
dump('BYTECHECKS.json',result)
print(json.dumps({'status':'PASS','candidate_tree_sha256':tree,'bundle_sha256':sha(bundle.read_bytes()),'bundle_bytes':bundle.stat().st_size,'python_ast_files':len(python_rows),'browser_bound_bytes':after,'native_bound_bytes':native_after}))
