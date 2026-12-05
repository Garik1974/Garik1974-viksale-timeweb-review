"""Freeze no-install inputs; no execution or installation occurs here."""
from pathlib import Path
import argparse
import ast
import hashlib
import io
import json
import shutil
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--p59-only',action='store_true');args=p.parse_args()
R=ROOT/'runtime';P=R/'package'
sha=lambda b:hashlib.sha256(b).hexdigest()
shutil.copyfile(ROOT/'race/browser_probe.py',P/'race_probe.py')
shutil.copyfile(ROOT/'appearance/browser_probe.py',P/'appearance_probe.py')
py=[];js=[]
for path in sorted(P.rglob('*.py'))+[R/'dispatch.py',R/'run_cases.py']:
    t=ast.parse(path.read_text());py.append(path.relative_to(ROOT).as_posix())
    if path.name in ['case_worker.py','webdriver.py']:
        for n in ast.walk(t):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('wait','js','async_js') and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str):
                res=subprocess.run(['node','-e','new Function(process.argv[1])',n.args[0].value],capture_output=True,timeout=10)
                assert res.returncode==0,(path,n.lineno)
                js.append({'path':path.relative_to(ROOT).as_posix(),'line':n.lineno,'status':'PASS'})
files=[]
for path in sorted(P.rglob('*')):
    if not path.is_file() or '__pycache__' in path.parts:continue
    b=path.read_bytes();files.append({'path':path.relative_to(P).as_posix(),'bytes':len(b),'sha256':sha(b)})
manifest={'schema':'viksale.qa748.no-install-input/v1','files':files,'software_installations':0,
    'selected_cases':['p59'] if args.p59_only else ['baseline-race','candidate-race','summary','p59'],
    'candidate_tree_sha256':json.loads((P/'candidate/CANDIDATE-PINS.json').read_bytes())['candidate_tree_sha256']}
mb=(json.dumps(manifest,ensure_ascii=True,indent=2)+'\n').encode()
out=io.BytesIO()
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for row in files:
        info=zipfile.ZipInfo(row['path'],date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100600<<16
        z.writestr(info,(P/row['path']).read_bytes())
    info=zipfile.ZipInfo('MANIFEST.json',date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100600<<16;z.writestr(info,mb)
b=out.getvalue();(R/'qa748-input.zip').write_bytes(b);(R/'INPUT-MANIFEST.json').write_bytes(mb)
rows=[]
for path in [R/'qa748-no-install.yml',R/'dispatch.py',R/'run_cases.py',R/'REGRESSION-SCOPE.json',R/'qa748-input.zip',R/'INPUT-MANIFEST.json']:
    raw=path.read_bytes();rows.append({'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha(raw)})
receipt={'schema':'viksale.qa748.runtime-freeze/v1','status':'PREPARED_AWAITING_INDEPENDENT_GATE','files':rows,'package_members':len(files),
    'python_AST_files':py,'embedded_js_syntax':js,'candidate_tree_sha256':manifest['candidate_tree_sha256'],
    'tests_not_run_by_freeze':['web-CGI','Chrome native scenarios','database fixtures'],'installations':0,
    'new_workflow_separate_from_inbox':True,'native_auth_SQL_receiver_unchanged':True,'new_synthetic_business_fixture_only':'summary-fixture.sql'}
(R/'RUNTIME-FREEZE.json').write_text(json.dumps(receipt,ensure_ascii=True,indent=2)+'\n')
print(json.dumps({'bundle_bytes':len(b),'bundle_sha256':sha(b),'package_members':len(files),'candidate':manifest['candidate_tree_sha256'],'python_AST':len(py),'JS_bodies':len(js)}))
