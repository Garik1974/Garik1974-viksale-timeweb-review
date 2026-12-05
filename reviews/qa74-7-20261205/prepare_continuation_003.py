"""Freeze one ordinary COD continuation on the unchanged native candidate."""
from pathlib import Path
import ast,base64,hashlib,json,re,zipfile
R=Path(__file__).resolve().parent
T='qa747-shop-browser-candidate-20261205-003'
O=R/'runs/003';O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
old=R/'runs/002/qa747-attachment.zip'
assert sha(old.read_bytes())=='dbc2a7dadd5fabdde1e0de2f5d7c2e6de203915ddb71490d850bdb6dec820a63'
with zipfile.ZipFile(old) as z:files={n:z.read(n) for n in z.namelist()}
manifest=json.loads(files.pop('MANIFEST.json'))
browser_path=R/'readiness/continuation003/chrome_flow.py'
browser=browser_path.read_text()
assert "class Tunnel(socketserver.ThreadingTCPServer):\n    allow_reuse_address = False\n    daemon_threads = True" in browser
browser=browser.replace("class Tunnel(socketserver.ThreadingTCPServer):\n    allow_reuse_address = False\n    daemon_threads = True", "class Tunnel(socketserver.ThreadingTCPServer):\n    allow_reuse_address = False\n    daemon_threads = True\n    request_queue_size = 128")
ast.parse(browser);files['browser/chrome_flow.py']=browser.encode()
linux=files['environment/linux_flow.py'].decode()
replacements={
 "self.gateway_errors=[];self.php_processes=set();self.process_lock=threading.Lock()":"self.gateway_errors=[];self.gateway_error_diagnostics=[];self.php_processes=set();self.process_lock=threading.Lock()",
 "path=urlsplit(self.path).path;status=500;kind='UNKNOWN';error_label=None;static_evidence=None":"path=urlsplit(self.path).path;status=500;kind='UNKNOWN';error_label=None;static_evidence=None;operation='request-validation'",
 "body=candidate.read_bytes();need(sha(body)==rt.source_pins[name],'STATIC_PIN')":"operation='static-read';body=candidate.read_bytes();need(sha(body)==rt.source_pins[name],'STATIC_PIN')",
 "status,headers,body,rc=rt.cgi(script,self.command,self.path,dict(self.headers.items()),data)":"operation='native-cgi';status,headers,body,rc=rt.cgi(script,self.command,self.path,dict(self.headers.items()),data)",
 "                        self.send_response(status)":"                        operation='response-write';self.send_response(status)",
 "                    except Exception:\n                        rt.gateway_errors.append('BOUNDED_GATEWAY_FAILURE')":"                    except Exception as error:\n                        rt.gateway_errors.append('BOUNDED_GATEWAY_FAILURE')\n                        status=502\n                        if len(rt.gateway_error_diagnostics)<12:\n                            label=str(error) if isinstance(error,(Stop,RuntimeFailure)) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'UNCLASSIFIED'\n                            rt.gateway_error_diagnostics.append({'path':path if re.fullmatch(r'/[A-Za-z0-9_./-]*',path) else 'UNRECOGNIZED','operation':operation,'exception_class':type(error).__name__ if type(error).__name__ in {'Stop','RuntimeFailure','TimeoutExpired','TimeoutError','OSError','ValueError','BrokenPipeError','ConnectionResetError'} else 'UNCLASSIFIED','safe_reason':label})",
 "class ThreadedTLS(http.server.ThreadingHTTPServer):\n                daemon_threads=True":"class ThreadedTLS(http.server.ThreadingHTTPServer):\n                daemon_threads=True\n                request_queue_size=128",
 "'errors':runtime.gateway_errors,":"'errors':runtime.gateway_errors,'error_diagnostics':runtime.gateway_error_diagnostics,'listener_queue_size':128,"
}
for before,after in replacements.items():
    assert linux.count(before)==1,(before[:80],linux.count(before))
    linux=linux.replace(before,after)
ast.parse(linux);files['environment/linux_flow.py']=linux.encode()
for path,b in files.items():
    dest=O/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
manifest['stage']='QA74-7 continuation003, same candidate'
manifest.pop('diagnostic_scope',None)
manifest['continuation_scope']='Ordinary login prerequisites and one COD chain; wait for native add completion before cart; no repeated Today, Board or concurrency suites. Targeted rendering captures only.'
manifest['files']=sorted([{'path':n,'bytes':len(b),'sha256':sha(b)} for n,b in files.items()],key=lambda x:x['path'])
dump(O/'MANIFEST.json',manifest)
bundle=O/'qa747-attachment.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for path,b in list(files.items())+[('MANIFEST.json',(O/'MANIFEST.json').read_bytes())]:
        info=zipfile.ZipInfo(path,(2026,12,5,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b)
runner=(R/'runtime/run_qa747.py').read_text().replace('qa747-shop-browser-candidate-20261205-001',T)
runner=runner.replace("'workflow_changed':False,","'workflow_changed':False,'candidate_unchanged_from_qa747_001':True,'native_ui_completion_wait_added':True,")
for k,v in {'BUNDLE_SHA':sha(bundle.read_bytes()),'BROWSER_SHA':sha(browser.encode())}.items():runner=re.sub(r'^'+k+r"='[^']*'",k+'='+repr(v),runner,flags=re.M)
runner=re.sub(r'^BUNDLE_SIZE=\d+',f'BUNDLE_SIZE={bundle.stat().st_size}',runner,flags=re.M)
ast.parse(runner);(O/'run_qa747.py').write_text(runner)
inputs=json.loads((R/'submission/INPUT-RECEIPT.json').read_text())['input_files'];uploads=[]
for name in ('qa747-attachment.zip','run_qa747.py'):
    b=(O/name).read_bytes();path='uploads/'+T+'/'+name;inputs[name]={'repository_path':path,'bytes':len(b),'sha256':sha(b)}
    uploads.append({'path':path,'bytes':len(b),'sha256':sha(b),'git_blob_sha1':gitsha(b),'content_base64':base64.b64encode(b).decode()})
entry=(R/'runtime/task_entry.py').read_text().replace('qa747-shop-browser-candidate-20261205-001',T)
entry=re.sub(r'^PINS=.*$', 'PINS='+repr({n:x['sha256'] for n,x in inputs.items()}),entry,flags=re.M)
ast.parse(entry);(O/'task_entry.py').write_text(entry)
task={'version':1,'name':'QA74-7 native COD continuation with observed UI completion','workers':1,'timeout_seconds':1800,
 'tasks':[{'id':T,'name':'QA747 continuation003 same candidate native COD chain and targeted rendering','code':entry,
 'files':{n:{'repository_path':v['repository_path']} for n,v in inputs.items()},'env':{},'max_retries':0,'timeout_seconds':1800}]}
dump(O/(T+'.json'),task);dump(O/'UPLOADS.json',uploads)
candidate=json.loads(files['candidate/CANDIDATE-PINS.json'])
dump(O/'INPUT-RECEIPT.json',{'schema':'viksale.qa747.continuation-input/v1','task_id':T,'candidate_tree_sha256':candidate['candidate_tree_sha256'],
 'same_application_candidate_as_run001_and002':True,'source_002_attachment_sha256':sha(old.read_bytes()),'input_files':inputs,
 'attachment':manifest,'inbox_sha256':sha((O/(T+'.json')).read_bytes()),'application_changes_since001':[],
 'browser_source_sha256':sha(browser_path.read_bytes()),'final_browser_sha256':sha(browser.encode()),
 'test_only_delta':['Wait for native product add completion before cart click','Wait for actual native content before targeted screenshots',
 'Explicit bounded listener queue128 in owned proxy and gateway','Fixed-label gateway exception diagnostics and accurate502 receipt status'],
 'known_native_fast_navigation_race_fixed':False,'source_trace':'readiness/continuation003/','queue_capacity_evidence':'transport/CONNECT-BACKLOG-REPRO.json',
 'queue_capacity_does_not_retrospectively_prove_001_002_cause':True,
 'new_uploads':[{k:v for k,v in x.items() if k!='content_base64'} for x in uploads],
 'credentials_sessions_or_OTP_persisted':False,'Timeweb':'HOLD_UNCHANGED'})
print(json.dumps({'task':T,'bundle_bytes':bundle.stat().st_size,'bundle_sha256':sha(bundle.read_bytes()),'browser_sha256':sha(browser.encode()),
 'same_candidate':candidate['candidate_tree_sha256'],'application_changes_since001':0}))
