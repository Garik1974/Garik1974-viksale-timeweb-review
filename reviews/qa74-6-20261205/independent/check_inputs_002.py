"""Read-only delta and hash audit for the explicitly scoped second sandbox run."""
import ast,hashlib,json,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
checks=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def add(name,ok,**facts):checks.append({'check':name,'status':'PASS' if ok else 'BLOCKED','facts':facts})
old=zipfile.ZipFile(ROOT/'submission/qa746-attachment.zip');raw=(ROOT/'submission-002/qa746-attachment.zip').read_bytes();new=zipfile.ZipFile(ROOT/'submission-002/qa746-attachment.zip')
receipt=json.loads((ROOT/'submission-002/INPUT-RECEIPT.json').read_bytes());m=json.loads(new.read('MANIFEST.json'))
add('Second attachment exact bytes',len(raw)==44035 and sha(raw)=='911217ef4311fef6847cee693b8b58f601b49fcb426b3659bb7b93e7e9899204')
add('Ten frozen members exactly match manifest',len(m['files'])==10 and set(new.namelist())=={r['path'] for r in m['files']}|{'MANIFEST.json'} and all(sha(new.read(r['path']))==r['sha256'] and len(new.read(r['path']))==r['bytes'] for r in m['files']))
changed=sorted(n for n in new.namelist() if n!='MANIFEST.json' and new.read(n)!=old.read(n))
add('Only explicit fixture and diagnostic harness changed',changed==['environment/linux_flow.py','environment/synthetic-fixture-supplement.sql'],changed_members=changed)
add('Native136 pins, browser and mail boundary unchanged',all(old.read(n)==new.read(n) for n in ('environment/FULL-SOURCE-PINS.json','browser/chrome_flow.py','environment/native-observer.php','environment/mail_preflight.php','environment/mail_receiver.py')))
flow=new.read('environment/linux_flow.py').decode();sql=new.read('environment/synthetic-fixture-supplement.sql').decode()
add('Explicit fixture policy preserves ordinary native OTP',"('sec_dev_code','0')" in sql and "('setup_mode','0')" in sql and "need(policy=='0\\t0\\toff\\tmoderator'" in flow and 'BLOCKED_NOT_REPLACED' in flow and 'native_security_code_changed' in flow)
add('Diagnostics only export bounded safe labels',"'raw_log_exported':False" in flow and "'messages_paths_query_values_exported':False" in flow and 'SAFE_NATIVE_ERRORS' in flow and 'native_error_label' in flow and "'sqlstates':sqlstates,'vendor_numbers':vendors,'labels':labels" in flow)
ast.parse(flow)
runner=(ROOT/'runtime-002/run_qa746.py').read_bytes();entry=(ROOT/'runtime-002/task_entry.py').read_bytes();inbox=(ROOT/'submission-002/qa746-shop-login-browser-20261205-002.json').read_bytes();task=json.loads(inbox)
add('Second task, runner and entry exactly pinned',sha(runner)==receipt['input_files']['run_qa746.py']['sha256'] and sha(entry)==receipt['task_entry_sha256'] and sha(inbox)==receipt['inbox_sha256'] and task['tasks'][0]['code'].encode()==entry and task['tasks'][0]['id']=='qa746-shop-login-browser-20261205-002')
add('Fresh single worker without automatic retry, original archives reused',task['workers']==1 and task['tasks'][0]['max_retries']==0 and receipt['reused_archives_not_republished'] and receipt['baseline_commit']=='091b28cd09cf3536104310331c02996f45da9808')
now=datetime.now(timezone.utc);out={'schema':'viksale.qa746.independent-input-audit/v1','attempt':'002','status':'PASS' if all(c['status']=='PASS' for c in checks) else 'BLOCKED','scope':'READ_ONLY_BYTE_AND_SOURCE_REVIEW_NO_APPLICATION_EXECUTION','reviewer':'qa746_independent','reviewed_at_utc':now.isoformat(),'reviewed_at_msk':now.astimezone(timezone(timedelta(hours=3))).isoformat(),'checks':checks,'counts':{'PASS':sum(c['status']=='PASS' for c in checks),'BLOCKED':sum(c['status']=='BLOCKED' for c in checks)},'runtime_acceptance_claimed':False,'default_device_challenge_001':'BLOCKED_NOT_REPLACED','timeweb_admission':'HOLD_UNCHANGED'}
(ROOT/'independent/INPUT-AUDIT-002.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':out['status'],'counts':out['counts'],'blocked':[c['check'] for c in checks if c['status']!='PASS']}))
