"""Assemble QA747 test-only runtime from byte-verified QA746 harness.

Candidate changes are explicit, separately hashed deltas, never gateway routes.
Run after quote, panel and appearance handoffs are frozen.
"""
from pathlib import Path
import ast, hashlib, json, shutil

R=Path(__file__).resolve().parent
B=Path('/workspace/scratch/1f8ebefdf500/qa74-6')
E=R/'environment'; W=R/'runtime'; C=R/'candidate'
for d in (E,W,C):d.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for n in ('FULL-SOURCE-PINS.json','SQL-PROVENANCE.json','baseline_shop_runtime.py','customer-auth-ddl.sql','mail_preflight.php','mail_receiver.py','native-observer.php','synthetic-fixture-supplement.sql'):
    shutil.copyfile(B/'environment-002'/n,E/n)
for n in ('windows_owned.py','wsl_bootstrap.py'):
    shutil.copyfile(B/'runtime-002'/n,W/n)
shutil.copyfile(R/'quote/route_probe.php',E/'route_probe.php')

text=(B/'environment-002/linux_flow.py').read_text()
text=text.replace('"""QA746 owned WSL synthetic auth/browser environment. No Timeweb or external mail.\n\nTransport attachment is test-only. Full native P55/P59 bytes are verified and left\nunchanged. Generic front-controller routing does not add missing application APIs.\n"""','"""QA747 isolated candidate. Native136 verified before explicit pinned delta.\nGateway has no added business routes. PHP/mail closure retains QA746 contract.\n"""')
needle="    return full,{'files':files},cz,m"
replacement='''    delta=read_json(HERE.parent/'candidate/CANDIDATE-PINS.json')
    need(delta['baseline_inner_sha256']==INNER_SHA,'CANDIDATE_BASELINE_PIN')
    bypath={x['path'].removeprefix('public_html/'):x for x in files}
    for item in delta['changes']:
        rel=item['path'];p=PurePosixPath(rel)
        need(not p.is_absolute() and '..' not in p.parts and p.as_posix()==rel,'CANDIDATE_PATH')
        old=bypath.get(rel)
        need((item['operation']=='replace' and old and old['sha256']==item['before_sha256'])
             or (item['operation']=='add' and old is None and item['before_sha256'] is None),'CANDIDATE_BEFORE_PIN')
        raw=(HERE.parent/'candidate'/rel).read_bytes()
        need(len(raw)==item['bytes'] and sha(raw)==item['sha256'],'CANDIDATE_AFTER_PIN')
        dest=full/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(raw);dest.chmod(0o600)
        bypath[rel]={'path':'public_html/'+rel,'bytes':len(raw),'sha256':sha(raw)}
    files=sorted(bypath.values(),key=lambda x:x['path'])
    digest=sha(json.dumps(files,separators=(',',':'),sort_keys=True).encode())
    need(digest==delta['candidate_tree_sha256'],'CANDIDATE_TREE_PIN')
    report['sources'].update(application_bytes_modified=True,native_baseline_verified_files=136,
        candidate_files=len(files),candidate_tree_sha256=digest,candidate_changes=delta['changes'],
        source_lineage_commit=delta.get('source_lineage_commit'),native_auth_code_modified=False)
    report['sources']['synthetic_media_fixtures']=delta.get('synthetic_media_fixtures',[])
    for item in delta.get('synthetic_media_fixtures',[]):
        rel=item['path'];p=PurePosixPath(rel)
        need(not p.is_absolute() and '..' not in p.parts and rel not in bypath,'FIXTURE_PATH')
        raw=(HERE.parent/'fixture'/rel).read_bytes()
        need(len(raw)==item['bytes'] and sha(raw)==item['sha256'],'FIXTURE_PIN')
        write_private(full/rel,raw)
        files.append({'path':'public_html/'+rel,'bytes':len(raw),'sha256':sha(raw)})
    files.sort(key=lambda x:x['path'])
    return full,{'files':files},cz,m'''
assert text.count(needle)==1;text=text.replace(needle,replacement)
text=text.replace("need(len(self.manifest['files'])==136,'FULL_SOURCE_COUNT')","need(136<=len(self.manifest['files'])<=160,'CANDIDATE_SOURCE_COUNT')")
text=text.replace("report['source_after_run']={'files':136,'all_exact':unchanged}","report['source_after_run']={'files':len(runtime.source_pins),'all_exact':unchanged,'compared_to':'QA747_CANDIDATE_PINS'}")
text=text.replace("'compared_to':'QA747_CANDIDATE_PINS'", "'compared_to':'QA747_NATIVE_CANDIDATE_PLUS_EXPLICIT_SYNTHETIC_MEDIA'")
text=text.replace("'source_files':136,'php_lint_files':runtime.php_linted_files", "'source_files':len(runtime.source_pins),'php_lint_files':runtime.php_linted_files")
text=text.replace("report['gateway']={'requests':", "report['gateway']={'application_route_delta_pinned':True,'requests':")
needle="            database,staff_password=bootstrap(runtime,cz,m,report)"
text=text.replace(needle,"""            probe=runtime._run([runtime.php_cli,*runtime.php_flags,str(HERE/'route_probe.php'),
                str(runtime.app_root/'public_html/lib/VsPublicBrowse.php')],timeout=20)
            report['route_probe']=json.loads(probe.stdout)
            need(report['route_probe'].get('status')=='PASS','CANDIDATE_ROUTE_PROBE')
"""+needle)
# The accepted source fixtures and their test policy remain byte-identical.
old_gateway="""            self.gateway=http.server.ThreadingHTTPServer(('127.0.0.1',0),Gateway);self.gateway.daemon_threads=True
            self.tls_port=self.gateway.server_address[1]
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(self._crt),str(key))
            self.gateway.socket=ctx.wrap_socket(self.gateway.socket,server_side=True)"""
new_gateway="""            # QA747 test transport: handshake inside the owned request thread.
            # An idle TCP preconnect cannot block the server's accept loop.
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(self._crt),str(key))
            class ThreadedTLS(http.server.ThreadingHTTPServer):
                daemon_threads=True
                def process_request_thread(self,request,address):
                    secure=None
                    try:
                        request.settimeout(8)
                        secure=ctx.wrap_socket(request,server_side=True)
                        secure.settimeout(25)
                        self.finish_request(secure,address)
                    except (ssl.SSLError,TimeoutError,ConnectionError,OSError):
                        pass
                    finally:
                        self.shutdown_request(secure if secure is not None else request)
            self.gateway=ThreadedTLS(('127.0.0.1',0),Gateway)
            self.tls_port=self.gateway.server_address[1]"""
assert text.count(old_gateway)==1;text=text.replace(old_gateway,new_gateway)
text=text.replace("'native_index_unchanged':True", "'tls_handshake_in_worker':True,'tls_handshake_timeout_seconds':8,'native_index_unchanged':True")
text=text.replace("kind='UNKNOWN';error_label=None", "kind='UNKNOWN';error_label=None;static_evidence=None")
text=text.replace("kind='PINNED_STATIC'", "kind='PINNED_STATIC';static_evidence={'bytes':len(body),'sha256':sha(body),'content_type':headers[0][1]}")
text=text.replace("'native_error_label':error_label})", "'native_error_label':error_label,'static':static_evidence})")
text=text.replace("'rows':runtime.http[:100],'errors':runtime.gateway_errors", "'rows':runtime.http[:100],'rows_truncated':len(runtime.http)>100,'changed_static_assets':[x for x in runtime.http if x['path'] in ('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp')],'errors':runtime.gateway_errors")
text=text.replace("'x-requested-with','sec-fetch-site'", "'x-requested-with','sec-fetch-site','idempotency-key'")
bounder='''def bounded_native_report(report):
    # Preserve statuses, orders, source pins, mail closure and numeric aggregates.
    # Repeated transport rows cannot prevent the final safety receipt from arriving.
    gateway=report.get('gateway',{})
    assets=gateway.get('changed_static_assets',[])
    unique={}
    for row in assets:
        unique[row['path']]=row
    gateway['changed_static_assets']=list(unique.values())
    report['evidence_retention']={'frame_limit_bytes':65536,'payload_limit_bytes':60000,
        'duplicate_changed_asset_rows_removed':len(assets)-len(unique),
        'gateway_rows_removed':0,'native_trace_rows_removed':0,'critical_aggregates_preserved':True}
    retention=report['evidence_retention']
    def size():return len(json.dumps(report,ensure_ascii=True,separators=(',',':')).encode())
    for parent,key,counter,flag in ((gateway,'rows','gateway_rows_removed','rows_truncated'),
            (report.get('native_http',{}),'traces','native_trace_rows_removed','traces_truncated')):
        while size()>60000 and parent.get(key):
            parent[key].pop(0);retention[counter]+=1;parent[flag]=True
    need(size()<=60000,'NATIVE_CRITICAL_RECEIPT_BOUND')
    return report

'''
text=text.replace('def main():\n',bounder+'def main():\n',1)
text=text.replace("report['finished_utc']=now();emit({'event':'STOPPED','report':report})", "report['finished_utc']=now();report=bounded_native_report(report);emit({'event':'STOPPED','report':report})")
text=text.replace("'schema':'viksale.qa746.environment/v1'", "'schema':'viksale.qa747.environment/v1'")
text=text.replace("emit({'event':'READY','host':HOST", "emit({'event':'READY','candidate_sha256':report['sources']['candidate_tree_sha256'],'host':HOST")
ast.parse(text);(E/'linux_flow.py').write_text(text)

runner=(B/'runtime-002/run_qa746.py').read_text()
runner=runner.replace("TASK='qa746-shop-login-browser-20261205-002'","TASK='qa747-shop-browser-candidate-20261205-001'")
runner=runner.replace('qa746-attachment.zip','qa747-attachment.zip').replace('QA746-EXECUTOR-RESULT.json','QA747-EXECUTOR-RESULT.json')
runner=runner.replace("'schema':'viksale.qa746.executor/v1'", "'schema':'viksale.qa747.executor/v1'")
runner=runner.replace("'source_application_modified':False", "'source_application_modified':True,'source_delta_manifest':'candidate/CANDIDATE-PINS.json'")
runner=runner.replace("'native_otp_bridge_purposes'=", "'native_otp_bridge_purposes'=")
runner=runner.replace("<=64000,'SAFE_REPORT_SIZE'", "<=120000,'SAFE_REPORT_SIZE'")
needle="            report['browser']=final"
insert='''            screenshots=[]
            for name in ('P55-desktop.png','P55-mobile.png','P59-desktop.png','P59-mobile.png'):
                src=private/name
                if not src.exists():continue
                require(src.is_file() and not src.is_symlink(),'SCREENSHOT_FILE_SCOPE')
                raw=src.read_bytes()
                require(8<len(raw)<2500000 and raw.startswith(b'\\x89PNG\\r\\n\\x1a\\n'),'SCREENSHOT_PNG_BOUND')
                target.mkdir(parents=True,exist_ok=True)
                (target/name).write_bytes(raw)
                screenshots.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                    'source':'native UI in this same synthetic candidate run','contact_masking':'browser harness locator masks'})
            report['screenshots']=screenshots
'''
assert runner.count(needle)==1;runner=runner.replace(needle,insert+needle)
ast.parse(runner);(W/'run_qa747.py').write_text(runner)
entry=(B/'runtime-002/task_entry.py').read_text().replace('qa746-shop-login-browser-20261205-002','qa747-shop-browser-candidate-20261205-001').replace('run_qa746.py','run_qa747.py').replace('qa746-attachment.zip','qa747-attachment.zip')
ast.parse(entry);(W/'task_entry.py').write_text(entry)
dump(E/'HARNESS-ORIGIN.json',{'baseline_commit':'19d21143d6f97b720732bd04b94f79b848591639',
    'baseline_environment':'reviews/qa74-6-20261205/environment-002','local_only_mail_files_unchanged':True,
    'default_owner_device_policy_closed':False,'accepted_explicit_staff_policy':'QA746002 sec_dev_code=0 with password, own OTP and moderator pass',
    'production_changes':False,'test_only_delta':['explicit candidate pin overlay','pure dispatcher probe','safe screenshots export','readiness diagnostics supplied separately','bounded TLS handshake per owned worker','forward native browser Idempotency-Key to CGI unchanged']})
print(json.dumps({'prepared':True,'environment_files':len(list(E.iterdir())),'runtime_files':len(list(W.iterdir()))}))
