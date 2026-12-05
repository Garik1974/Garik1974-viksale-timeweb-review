"""Read-only byte/source audit; never imports or executes the application/harness."""
import ast, hashlib, io, json, re, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent
checks=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def check(name,ok,evidence,**facts):
 checks.append({'check':name,'status':'PASS' if ok else 'BLOCKED','evidence':evidence,'facts':facts})
def read(name):return json.loads((ROOT/name).read_bytes())

receipt=read('submission/INPUT-RECEIPT.json')
bundle=(ROOT/'submission/qa746-attachment.zip').read_bytes()
check('Frozen attachment byte pin',sha(bundle)==receipt['input_files']['qa746-attachment.zip']['sha256']
      and len(bundle)==receipt['input_files']['qa746-attachment.zip']['bytes'],['submission/INPUT-RECEIPT.json'],sha256=sha(bundle),bytes=len(bundle))
with zipfile.ZipFile(io.BytesIO(bundle)) as z:
 manifest=json.loads(z.read('MANIFEST.json'))
 exact=set(z.namelist())=={r['path'] for r in manifest['files']}|{'MANIFEST.json'}
 matches=[]
 for r in manifest['files']:
  b=z.read(r['path']);local=(ROOT/r['path']).read_bytes()
  matches.append(b==local and len(b)==r['bytes'] and sha(b)==r['sha256'])
 check('All attachment members match local and frozen manifest',exact and all(matches) and len(matches)==10,
       ['submission/qa746-attachment.zip','submission/INPUT-RECEIPT.json'],matched=sum(matches),expected=10,
       no_private_source=all('private-source' not in n for n in z.namelist()))
 check('No original source bodies or source archives inside new attachment',all(not n.endswith('.zip') and
       'private-source' not in n and not n.startswith('public_html/') for n in z.namelist()),['submission/qa746-attachment.zip'])

for name in ('run_qa746.py','windows_owned.py','wsl_bootstrap.py'):
 b=(ROOT/'runtime'/name).read_bytes()
 check('Pinned runtime '+name,sha(b)==receipt['input_files'][name]['sha256'],['runtime/'+name,'submission/INPUT-RECEIPT.json'],sha256=sha(b))
inbox=(ROOT/'submission/qa746-shop-login-browser-20261205-001.json').read_bytes()
task=json.loads(inbox);entry=(ROOT/'runtime/task_entry.py').read_bytes()
check('Exact inline task and final inbox',task['tasks'][0]['code'].encode()==entry and sha(entry)==receipt['task_entry_sha256']
      and sha(inbox)==receipt['inbox_sha256'],['runtime/task_entry.py','submission/INPUT-RECEIPT.json'],workers=task['workers'],automatic_retries=task['tasks'][0]['max_retries'])

outer=(WORK/'branches/board-schema/work/qa65-inputs-v2.zip').read_bytes()
with zipfile.ZipFile(io.BytesIO(outer)) as z:inner=z.read('extras/p55-source-136.zip')
check('QA65 source archives immutable',sha(outer)=='41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0'
      and sha(inner)=='01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7',
      ['routes/INPUT-PINS.json'],outer_sha256=sha(outer),inner_sha256=sha(inner))
source=zipfile.ZipFile(io.BytesIO(inner))
baseline=json.loads((WORK/'output/VikSale-QA74-5/shop/SOURCE-PINS.json').read_bytes())['full_component_files']
envpins={r['path']:r for r in read('environment/FULL-SOURCE-PINS.json')['files']}
routepins={r['member']:r for r in read('routes/INPUT-PINS.json')['all_native_files']}
matches=[]
for r in baseline:
 b=source.read(r['member']);env=envpins['public_html/'+r['member']];route=routepins[r['member']]
 matches.append(sha(b)==r['sha256']==env['sha256']==route['sha256'] and len(b)==r['bytes']==env['bytes']==route['bytes'])
check('All native source bytes match QA745, routes and environment',len(source.namelist())==len(matches)==136 and all(matches),
      ['routes/INPUT-PINS.json','environment/FULL-SOURCE-PINS.json','https://github.com/Garik1974/Garik1974-viksale-timeweb-review/blob/091b28cd09cf3536104310331c02996f45da9808/reviews/qa74-5-20261205/shop/SOURCE-PINS.json'],matched=sum(matches),expected=136)

commerce=(WORK/'qa74-2/candidate/inputs/qa73-commerce-concurrency-input-002.zip').read_bytes()
check('Commerce archive pinned',sha(commerce)=='7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6',['submission/INPUT-RECEIPT.json'])
with zipfile.ZipFile(io.BytesIO(commerce)) as z:
 m=json.loads(z.read('inputs/manifest.json'))
 overlap=[sha(source.read(r['path'].removeprefix('public_html/')))==r['sha256'] for r in m['files'] if r['path']!='public_html/__viksale_dispatch.php']
 check('Accepted 46 native commerce files match full136',len(overlap)==46 and all(overlap),['routes/INPUT-PINS.json'],matched=sum(overlap))
 check('27 commerce DDL inputs pinned',len(m['ddl_order'])==27 and all(sha(z.read('inputs/'+n))==m['other_files'][n]['sha256'] for n in m['ddl_order']),['submission/INPUT-RECEIPT.json'],sql_count=27)

nativezip=(WORK/'qa74-2/candidate/inputs/qa73-native-account-input.zip').read_bytes()
with zipfile.ZipFile(io.BytesIO(nativezip)) as z:nativesql=z.read('ddl/schema.local.sql')
provenance=read('environment/SQL-PROVENANCE.json');assembled=(ROOT/'environment/customer-auth-ddl.sql').read_bytes()
ok=sha(nativezip)=='b06033f0ce49fccf2ec8cbf845475647ebb2cc0734aaa0358ffb3e3e7aa580b1' and sha(nativesql)==provenance['source_sha256']
blocks=[]
for row in provenance['source_blocks']:
 marker=b'CREATE TABLE IF NOT EXISTS '+row['table'].encode()
 start=nativesql.find(marker)
 b=nativesql[start:start+row['bytes']] if start>=0 and nativesql.count(marker)==1 else b''
 blocks.append(sha(b)==row['sha256'] and len(b)==row['bytes'] and b in assembled and b.rstrip().endswith(b';'))
check('Five auth CREATE blocks are original exact bytes',ok and len(blocks)==5 and all(blocks),['environment/customer-auth-ddl.sql','environment/SQL-PROVENANCE.json','environment/PREPARATION.md'],matched=sum(blocks))
supp=(ROOT/'environment/synthetic-fixture-supplement.sql').read_text()
check('Synthetic users supplement explicitly bounded',provenance['native_users_migration_retrieved'] is False
      and provenance['target_schema_compatibility']=='BLOCKED' and 'SYNTHETIC FIXTURE ONLY' in supp,
      ['environment/synthetic-fixture-supplement.sql','environment/SQL-PROVENANCE.json'])

browser=(ROOT/'browser/chrome_flow.py').read_bytes()
check('Browser frozen hash and syntax',sha(browser)=='da25948f8b6866ee732c1cfb3a3be7240d107fdb749af5d00465e1bfef510c5b'
      and isinstance(ast.parse(browser),ast.Module),['browser/chrome_flow.py','browser/SOURCE-PINS.json'],sha256=sha(browser))
text=browser.decode()
check('No session injection or direct API test submission',all(x not in text for x in ('add_cookies(', 'storage_state=', '.request.post(', '.request.get(', 'page.evaluate(')),['browser/chrome_flow.py'])
check('Fresh distinct browser contexts',"context.cookies() == []" in text and 'customer is not staff' in text and 'browser.new_context(' in text,['browser/chrome_flow.py'])
check('Independent staff chain continues after customer/order',text.index('staff_ok = staff_login(')>text.index('order = customer_order('),['browser/chrome_flow.py'])
dispatch=source.read('lib/VsPublicBrowse.php').decode();shopjs=source.read('js/vs-shop.min.js').decode();index=source.read('index.php').decode()
check('Native quote and checkout-info route gap confirmed',"'quote'" not in dispatch and "'checkout-info'" not in dispatch
      and "API route not found" in index and 'quote' in shopjs and 'checkout-info' in shopjs,['routes/NATIVE-ROUTES.json','routes/REPORT.md'])
check('Missing original auth resources recorded',all(n not in source.namelist() for n in ('assets/auth-original/original-shell.css','assets/auth-original/theme-button.js')),['routes/REPORT.md'])

now=datetime.now(timezone.utc)
result={'schema':'viksale.qa746.independent-input-audit/v1','status':'PASS' if all(c['status']=='PASS' for c in checks) else 'BLOCKED',
 'reviewer':'qa746_independent','scope':'READ_ONLY_BYTE_AND_SOURCE_REVIEW_NO_APPLICATION_EXECUTION','reviewed_at_utc':now.isoformat(),
 'reviewed_at_msk':now.astimezone(timezone(timedelta(hours=3))).isoformat(),'checks':checks,'counts':{'PASS':sum(c['status']=='PASS' for c in checks),'BLOCKED':sum(c['status']=='BLOCKED' for c in checks)},
 'runtime_result_received':False,'runtime_acceptance_claimed':False,'timeweb_admission':'HOLD_UNCHANGED'}
(ROOT/'independent/INPUT-AUDIT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':result['status'],'counts':result['counts'],'blocked':[c['check'] for c in checks if c['status']!='PASS']}))
