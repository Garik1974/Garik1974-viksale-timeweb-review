"""QA747 isolated candidate. Native136 verified before explicit pinned delta.
Gateway has no added business routes. PHP/mail closure retains QA746 contract.
"""
from __future__ import annotations
import argparse, base64, hashlib, http.server, importlib, io, json, mimetypes, os, re
from pathlib import Path, PurePosixPath
import secrets, select, shutil, socket, ssl, stat, subprocess, sys, tempfile, threading, time, zipfile
from datetime import datetime, timezone
from urllib.parse import urlsplit, unquote

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HOST='qa746-shop.example.test'
COMMERCE_SHA='7e9165534334285e41d3d7d99bcf2723b29b27a793b79267efe7c8c5f05914b6'
OUTER_SHA='41f90acdb40dea5c01d164384ff664a95fa227c5059bc8e05b9fd925c7efa4d0'
INNER_SHA='01f550711ae5424c36ffab7773e12e9fc668a7c5c5a6f4880712afeaf38e6fd7'
NATIVE_RUNTIME_SHA='e7cc2d252c699f13ac432beb4a324184a20c058a8a5a750184ad1dc92cfcee80'
CUSTOMER='customer@qa746.invalid'
STAFF='staff@qa746.invalid'
DISABLED=('mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,stream_socket_server,stream_socket_accept,'
 'socket_create,socket_create_listen,socket_connect,socket_send,socket_sendto,socket_sendmsg,'
 'curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open,pcntl_exec,dl')
LIMIT=2*1024*1024
SAFE_NATIVE_ERRORS={'SERVER','MAIL','NO_PASS','LOCKED_ALL','NIGHT','CENTRAL_REQUIRED','CENTRAL_BAD',
 'LOGIN_BAD','LOGIN_BLOCKED','CODE_BAD','CODE_BLOCKED','CODE_OLD','CODE_PENDING_OLD','NO_CODE',
 'AUTH_CHANGED','CSRF','BAD_JSON','NOT_FOUND','NOT_AVAILABLE','FORBIDDEN','RATE_LIMIT','INDEX_ROUTE_NOT_FOUND'}
RuntimeFailure=None

class Stop(Exception):pass
def need(condition,reason):
    if not condition:raise Stop(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def write_private(path,body):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(body)
    path.chmod(0o600)
def emit(value):
    text=json.dumps(value,ensure_ascii=True,separators=(',',':'))
    need(len(text.encode())<=65536,'CONTROL_FRAME_TOO_LARGE');print(text,flush=True)
def incoming():
    ready,_,_=select.select([sys.stdin],[],[],240)
    need(bool(ready),'CONTROL_TIMEOUT')
    raw=sys.stdin.buffer.readline(4097)
    need(raw.endswith(b'\n') and len(raw)<=4096,'CONTROL_FRAME_INVALID')
    v=json.loads(raw);need(isinstance(v,dict) and v.get('op') in ('otp','finish'),'CONTROL_OPERATION')
    return v
def checked_archive(path,size,pin):
    need(path.is_file() and not path.is_symlink(),'SOURCE_ARCHIVE_PATH')
    b=path.read_bytes();need(len(b)==size and sha(b)==pin,'SOURCE_ARCHIVE_PIN');return b
def zip_entries(raw,expected_count,max_total):
    z=zipfile.ZipFile(io.BytesIO(raw));infos=z.infolist()
    need(len(infos)==expected_count and sum(x.file_size for x in infos)<=max_total,'ARCHIVE_BOUNDS')
    seen=set()
    for x in infos:
        p=PurePosixPath(x.filename)
        need(not x.is_dir() and not p.is_absolute() and p.as_posix()==x.filename
             and re.fullmatch(r'[A-Za-z0-9_./-]+',x.filename)
             and all(v not in ('','.','..') for v in p.parts) and x.filename not in seen
             and not x.flag_bits&1 and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG),'ARCHIVE_ENTRY_SCOPE')
        seen.add(x.filename)
    return z

def source_inputs(args,stage,report):
    commerce=checked_archive(args.commerce_archive,1362514,COMMERCE_SHA)
    outer=checked_archive(args.qa65_archive,2849929,OUTER_SHA)
    with zipfile.ZipFile(io.BytesIO(outer)) as z:inner=z.read('extras/p55-source-136.zip')
    need(len(inner)==1294689 and sha(inner)==INNER_SHA,'INNER_SOURCE_PIN')
    cz=zip_entries(commerce,83,16*1024*1024);fz=zip_entries(inner,136,24*1024*1024)
    m=json.loads(cz.read('inputs/manifest.json'))
    need(len(m['ddl_order'])==27 and len(m['files'])==47,'COMMERCE_MANIFEST_SHAPE')
    files=[]
    full=stage/'full-source';full.mkdir(mode=0o700)
    for n in fz.namelist():
        b=fz.read(n);write_private(full/n,b)
        files.append({'path':'public_html/'+n,'bytes':len(b),'sha256':sha(b)})
    expected=read_json(HERE/'FULL-SOURCE-PINS.json')['files']
    need(sorted(files,key=lambda x:x['path'])==expected,'FULL_SOURCE_136_PINS')
    for item in m['files']:
        if item['path']=='public_html/__viksale_dispatch.php':continue
        rel=item['path'].removeprefix('public_html/')
        data=(full/rel).read_bytes()
        need(len(data)==item['bytes'] and sha(data)==item['sha256'],'ACCEPTED_NATIVE_OVERLAP_PIN')
    for rel,item in m['other_files'].items():
        b=cz.read('inputs/'+rel);need(len(b)==item['bytes'] and sha(b)==item['sha256'],'DDL_SOURCE_PIN')
    runtime=cz.read('runtime/native_runtime.py')
    need(len(runtime)==23917 and sha(runtime)==NATIVE_RUNTIME_SHA,'NATIVE_RUNTIME_SOURCE_PIN')
    write_private(stage/'native_runtime.py',runtime)
    sys.path[:0]=[str(stage),str(HERE)]
    report['sources']={'qa745_commit':'091b28cd09cf3536104310331c02996f45da9808',
        'commerce_sha256':COMMERCE_SHA,'full_source_outer_sha256':OUTER_SHA,'full_source_inner_sha256':INNER_SHA,
        'full_source_files':136,'accepted_native_overlap':46,'native_runtime_sha256':NATIVE_RUNTIME_SHA,
        'application_bytes_modified':False,'original_contact_bearing_source_republished':False,
        'synthetic_sql_supplement_explicit':True,'target_schema_compatibility':'BLOCKED'}
    delta=read_json(HERE.parent/'candidate/CANDIDATE-PINS.json')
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
    return full,{'files':files},cz,m

def read_json(path):return json.loads(path.read_bytes())
def make_runtime(full,manifest):
    global RuntimeFailure
    native=importlib.import_module('native_runtime');RuntimeFailure=native.RuntimeFailure
    parent=importlib.import_module('baseline_shop_runtime').ShopRuntime
    receiver=importlib.import_module('mail_receiver').ClosedReceiver
    class Environment(parent):
        host=HOST;origin='https://'+HOST
        def __init__(self):
            super().__init__(full,manifest,HERE)
            self.gateway=None;self.gateway_thread=None;self.receiver=None;self.http=[];self.http_lock=threading.Lock()
            self.gateway_errors=[];self.gateway_error_diagnostics=[];self.php_processes=set();self.process_lock=threading.Lock()
        def _copy_source(self):
            need(136<=len(self.manifest['files'])<=160,'CANDIDATE_SOURCE_COUNT')
            self.source_pins={}
            for item in self.manifest['files']:
                rel=item['path'].removeprefix('public_html/');source=self.source_dir/rel;b=source.read_bytes()
                need(not source.is_symlink() and source.resolve().is_relative_to(self.source_dir)
                     and len(b)==item['bytes'] and sha(b)==item['sha256'],'NATIVE_SOURCE_COPY_PIN')
                dst=self.app_root/item['path'];write_private(dst,b);dst.chmod(0o644);self.source_pins[rel]=item['sha256']
            self._source_paths=sorted(item['path'] for item in self.manifest['files'])
        def setup_mail(self):
            self.trace_path=self.private_dir/'qa746-trace.jsonl';write_private(self.trace_path,b'')
            token=secrets.token_hex(32)
            self.receiver=receiver(self.private_dir/'qa746-mail-fifos',token,{'auth_code':CUSTOMER,'login_code':STAFF})
            cfg={'mode':'DISPOSABLE_SYNTHETIC_LOCAL_FIFO_RECEIVER','host':HOST,'webroot':str(self.app_root/'public_html'),
                 'adapter_sha256':sha((HERE/'native-observer.php').read_bytes()),'source_pins':self.source_pins,
                 'preflight_path':str(HERE/'mail_preflight.php'),'trace_path':str(self.trace_path),
                 'allowlist':{'auth_code':CUSTOMER,'login_code':STAFF},'receiver_token':token,
                 'receiver_directory':str(self.receiver.path),'receiver_uid':os.geteuid()}
            self.config_path=self.private_dir/'qa746.json';write_private(self.config_path,json.dumps(cfg).encode())
            del cfg,token
            self.php_flags+=['-d','disable_functions='+DISABLED,'-d','auto_prepend_file='+str(HERE/'native-observer.php'),
                '-d','open_basedir='+str(self.private_dir)+':'+str(HERE),'-d','sys_temp_dir='+str(self.private_dir/'tmp')]
        def cgi(self,script,method,path,headers=None,data=b''):
            need(script.is_file() and not script.is_symlink(),'CGI_SCRIPT_SCOPE')
            script_name='/'+script.relative_to(self.app_root/'public_html').as_posix() if script.is_relative_to(self.app_root/'public_html') else '/__qa746_preflight.php'
            env=self._env();env.update(GATEWAY_INTERFACE='CGI/1.1',SERVER_PROTOCOL='HTTP/1.1',HTTPS='on',SERVER_PORT='443',
                SERVER_NAME=HOST,SERVER_ADDR='127.0.0.1',REMOTE_ADDR='127.0.0.1',DOCUMENT_ROOT=str(self.app_root/'public_html'),
                REQUEST_METHOD=method,REQUEST_URI=path,QUERY_STRING=path.partition('?')[2],SCRIPT_NAME=script_name,
                SCRIPT_FILENAME=str(script),REDIRECT_STATUS='200',HTTP_HOST=HOST,QA746_CONFIG=str(self.config_path))
            headers=headers or {}
            for k,v in headers.items():
                if k.lower() in {'cookie','origin','referer','user-agent','accept','accept-language','x-csrf-token','x-requested-with','sec-fetch-site','idempotency-key'}:
                    env['HTTP_'+k.upper().replace('-','_')]=v
            if method=='POST':env.update(CONTENT_LENGTH=str(len(data)),CONTENT_TYPE=headers.get('Content-Type','application/json'))
            with self.receiver.channel() as fifo_env:
                env.update(fifo_env)
                p=subprocess.Popen([self.php_cgi,*self.php_flags,'-d','cgi.force_redirect=0','-f',str(script)],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,cwd=self.private_dir,
                    start_new_session=True)
                with self.process_lock:self.php_processes.add(p)
                try:raw,_=p.communicate(data,timeout=22)
                except subprocess.TimeoutExpired:
                    native._stop(p);raise Stop('CGI_REQUEST_TIMEOUT') from None
                finally:
                    with self.process_lock:self.php_processes.discard(p)
            need(len(raw)<=LIMIT,'CGI_RESPONSE_BOUND')
            head,sep,body=raw.partition(b'\r\n\r\n');need(bool(sep) and len(head)<32768,'CGI_RESPONSE_HEADERS')
            status=200;out=[]
            for line in head.split(b'\r\n'):
                k,mark,v=line.partition(b':');need(bool(mark),'CGI_HEADER_SHAPE')
                name=k.decode('ascii');val=v.strip().decode('latin-1')
                if name.lower()=='status':status=int(val[:3])
                elif name.lower() not in {'connection','transfer-encoding','content-length','keep-alive'}:out.append((name,val))
            return status,out,body,p.returncode
        def preflight(self):
            before=dict(self.receiver.accepted)
            status,_,body,rc=self.cgi(HERE/'mail_preflight.php','GET','/__qa746_preflight.php')
            need(status==200 and rc==0,'MAIL_PREFLIGHT_CGI')
            d=json.loads(body)
            need(d['sapi']=='cgi-fcgi' and d['php']==self.php_version and all(d['modules'].values())
                 and d['sodium_secretbox'] and all(d['disabled_functions'].values())
                 and d['allow_url_fopen_disabled'] and d['allow_url_include_disabled'] and d['sendmail_path_disabled']
                 and d['adapter_selected'] and d['local_fifo_pair_type_owner_mode'],'MAIL_PREFLIGHT_CAPABILITIES')
            need(all(all(v.values()) for v in d['purposes'].values()) and self.receiver.accepted==before
                 and before=={'auth_code':0,'login_code':0},'MAIL_PREFLIGHT_NOT_CLOSED')
            receipt=self.receiver.receipt();need(receipt['directory_owner_matches_runtime'] and receipt['directory_mode_private']
                and receipt['private_fifo_pairs_verified'] and receipt['channels_created']>=1
                and receipt['protocol_errors']==0,'LOCAL_RECEIVER_BOUNDARY')
            d['receiver']=receipt;d['native_call_source_pin_confirmed']=True
            d['scope']='PHP web-CGI transport capabilities plus closed FIFO receiver; no host-wide kernel firewall claim'
            d['observed_at_utc']=now();d['status']='PASS';return d
        def start_gateway(self):
            rt=self;webroot=self.app_root/'public_html'
            self._crt=self.private_dir/'tls.crt';key=self.private_dir/'tls.key'
            self._run(['/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1',
                '-subj','/CN='+HOST,'-addext','subjectAltName=DNS:'+HOST,'-out',str(self._crt),'-keyout',str(key)],timeout=20)
            key.chmod(0o600)
            pub=self._run(['/usr/bin/openssl','x509','-in',str(self._crt),'-pubkey','-noout']).stdout
            b=self._run(['/usr/bin/openssl','pkey','-pubin','-outform','DER'],data=pub).stdout
            self.spki=base64.b64encode(hashlib.sha256(b).digest()).decode()
            class Gateway(http.server.BaseHTTPRequestHandler):
                protocol_version='HTTP/1.1'
                def log_message(self,*_):pass
                def serve(self):
                    path=urlsplit(self.path).path;status=500;kind='UNKNOWN';error_label=None;static_evidence=None;operation='request-validation'
                    request_started=now();native_status_before_write=None
                    try:
                        need(self.headers.get('Host')==HOST and self.client_address[0]=='127.0.0.1'
                            and self.command in ('GET','HEAD','POST') and not self.headers.get('Transfer-Encoding'),'LOOPBACK_HTTP_SCOPE')
                        need(self.path.startswith('/') and not self.path.startswith('//') and len(self.path)<4096
                            and not any(c in self.path for c in ('\r','\n','\0')),'HTTP_PATH_SCOPE')
                        need(unquote(path)==path and '..' not in path.split('/'),'HTTP_PATH_ENCODING')
                        size=self.headers.get('Content-Length','0');need(size.isdecimal() and int(size)<=65536,'HTTP_BODY_BOUND')
                        data=self.rfile.read(int(size)) if int(size) else b'';need(len(data)==int(size),'HTTP_BODY_SHORT')
                        rel=path.lstrip('/');candidate=webroot/rel
                        if path.endswith('/'):candidate=candidate/'index.php'
                        name=candidate.relative_to(webroot).as_posix()
                        if name in rt.source_pins and candidate.suffix!='.php':
                            need(self.command in ('GET','HEAD') and candidate.suffix.lower() in {'.css','.js','.svg','.png','.jpg','.webp','.ico','.woff','.woff2','.ttf'},'STATIC_EXTENSION')
                            operation='static-read';body=candidate.read_bytes();need(sha(body)==rt.source_pins[name],'STATIC_PIN')
                            status=200;headers=[('Content-Type',mimetypes.guess_type(name)[0] or 'application/octet-stream')];kind='PINNED_STATIC';static_evidence={'bytes':len(body),'sha256':sha(body),'content_type':headers[0][1]}
                        else:
                            script=candidate if name in rt.source_pins and candidate.suffix=='.php' else webroot/'index.php'
                            need(script.relative_to(webroot).as_posix() in rt.source_pins,'SCRIPT_PIN')
                            operation='native-cgi';status,headers,body,rc=rt.cgi(script,self.command,self.path,dict(self.headers.items()),data)
                            kind='NATIVE_PHP_FILE' if script!=webroot/'index.php' else 'NATIVE_INDEX'
                            if rc:rt.gateway_errors.append('CGI_NONZERO')
                            if status>=400:
                                try:
                                    value=json.loads(body);candidate_error=value.get('error',{}).get('code')
                                    if candidate_error is not None:error_label=candidate_error if candidate_error in SAFE_NATIVE_ERRORS else 'UNLISTED_NATIVE_ERROR'
                                except (ValueError,TypeError,AttributeError):pass
                        operation='response-write';native_status_before_write=status;self.send_response(status)
                        for k,v in headers:self.send_header(k,v)
                        self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close');self.end_headers()
                        if self.command!='HEAD':self.wfile.write(body)
                    except (BrokenPipeError,ConnectionResetError):pass
                    except Exception as error:
                        rt.gateway_errors.append('BOUNDED_GATEWAY_FAILURE')
                        status=502
                        if len(rt.gateway_error_diagnostics)<12:
                            label=str(error) if isinstance(error,(Stop,RuntimeFailure)) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(error)) else 'UNCLASSIFIED'
                            ssl_reason=getattr(error,'reason',None)
                            allowed_ssl_reasons={'PROTOCOL_IS_SHUTDOWN','UNEXPECTED_EOF_WHILE_READING','APPLICATION_DATA_AFTER_CLOSE_NOTIFY','TLSV1_ALERT_INTERNAL_ERROR','BAD_WRITE_RETRY'}
                            rt.gateway_error_diagnostics.append({'path':path if re.fullmatch(r'/[A-Za-z0-9_./-]*',path) else 'UNRECOGNIZED','operation':operation,'exception_class':type(error).__name__ if type(error).__name__ in {'Stop','RuntimeFailure','TimeoutExpired','TimeoutError','OSError','ValueError','BrokenPipeError','ConnectionResetError','SSLError','SSLEOFError','SSLZeroReturnError','SSLWantReadError','SSLWantWriteError'} else 'UNCLASSIFIED','safe_reason':label,'ssl_reason':ssl_reason if ssl_reason in allowed_ssl_reasons else None,'native_status_before_write':native_status_before_write,'request_started_utc':request_started,'observed_at_utc':now()})
                        try:self.send_response(502);self.send_header('Content-Length','0');self.send_header('Connection','close');self.end_headers()
                        except Exception:pass
                    finally:
                        self.close_connection=True
                        safe=path if re.fullmatch(r'/[A-Za-z0-9_./-]*',path) else 'UNRECOGNIZED'
                        with rt.http_lock:
                            if len(rt.http)<800:rt.http.append({'method':self.command,'path':safe,'status':status,'dispatch':kind,'native_error_label':error_label,'static':static_evidence})
                do_GET=do_POST=do_HEAD=serve
            # QA747 test transport: handshake inside the owned request thread.
            # An idle TCP preconnect cannot block the server's accept loop.
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(self._crt),str(key))
            class ThreadedTLS(http.server.ThreadingHTTPServer):
                daemon_threads=True
                request_queue_size=128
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
            self.tls_port=self.gateway.server_address[1]
            self.gateway_thread=threading.Thread(target=self.gateway.serve_forever,daemon=True);self.gateway_thread.start()
        def close(self):
            try:
                if self.gateway is not None:self.gateway.shutdown();self.gateway.server_close();self.gateway_thread.join(3)
                with self.process_lock:
                    for p in list(self.php_processes):native._stop(p)
                if self.receiver is not None:self.receiver.close()
            finally:super().close()
    return Environment()

def bootstrap(runtime,cz,m,report):
    suffix=secrets.token_hex(7);database='qa746_'+suffix;user='qa746u_'+suffix;password=secrets.token_hex(24)
    runtime.admin(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;')
    ledger=[]
    for n in m['ddl_order']:
        report['phase']='SYNTHETIC_SCHEMA_IMPORT';report['current_input']=n
        raw=cz.read('inputs/'+n);sql=raw.decode('utf-8-sig')
        need(not re.search(r'(?im)^\s*(USE\b|SOURCE\b|\\[.!])',sql),'DDL_SCOPE_ESCAPE')
        runtime.admin(sql,database=database);ledger.append({'source':n,'sha256':sha(raw)})
    for n in ['customer-auth-ddl.sql','synthetic-fixture-supplement.sql']:
        report['phase']='AUTH_FIXTURE_SCHEMA_IMPORT';report['current_input']=n
        raw=(HERE/n).read_bytes();runtime.admin(raw.decode(),database=database);ledger.append({'test_attachment':n,'sha256':sha(raw)})
    report['phase']='SYNTHETIC_PRINCIPAL_AND_PRIVATE_CONFIG';report.pop('current_input',None)
    runtime.admin(f"CREATE USER '{user}'@'127.0.0.1' IDENTIFIED BY '{password}'")
    runtime.admin(f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{database}`.* TO '{user}'@'127.0.0.1'")
    private=runtime.app_root/'private';private.mkdir(mode=0o700)
    sessions=private/'sessions';sessions.mkdir(mode=0o700);admin_sessions=private/'admin-sessions';admin_sessions.mkdir(mode=0o700)
    pepper=private/'viksale-auth';pepper.mkdir(mode=0o700);write_private(pepper/'pepper.key',secrets.token_bytes(32))
    values={'VS_PRIVATE_DIR':str(private),'VS_DB_HOST':'127.0.0.1','VS_DB_PORT':str(runtime.mysql_port),'VS_DB_NAME':database,
        'VS_DB_USER':user,'VS_DB_PASS':password,'VS_DASH_SALT':secrets.token_hex(24),'VS_ADMIN_SESS_DIR':str(admin_sessions),
        'VS_RATE_SALT':secrets.token_hex(24),'VS_SHOP_PD_KEY':base64.b64encode(secrets.token_bytes(32)).decode()}
    write_private(private/'vs.env',''.join(f'{k}={v}\n' for k,v in values.items()).encode());del values,password
    staff_password=secrets.token_urlsafe(24)
    h=runtime._run([runtime.php_cli,*runtime.php_flags,'-r','echo password_hash(stream_get_contents(STDIN),PASSWORD_DEFAULT);'],data=staff_password.encode()).stdout.decode('ascii').strip()
    need(re.fullmatch(r'\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}',h) is not None,'SYNTHETIC_PASSWORD_HASH')
    runtime.admin("UPDATE admins SET password_hash='"+h+"' WHERE id=32003",database=database);del h
    runtime.php_flags+=['-d','session.save_path='+str(sessions),'-d','session.use_strict_mode=1','-d','session.use_only_cookies=1']
    need(not any(sessions.iterdir()) and not any(admin_sessions.iterdir()),'NO_PRESEEDED_SESSIONS')
    flags=runtime.admin("SELECT COUNT(*) FROM vs_settings WHERE k IN ('feature.shop.pay_online','feature.integrations_goods_allowed') AND JSON_TYPE(v)='BOOLEAN' AND v=CAST('false' AS JSON)",database=database)
    need(flags=='2','PAYMENT_DISABLED_REQUIRED')
    policy=runtime.admin("SELECT (SELECT v FROM vs_dash_settings WHERE k='setup_mode'),(SELECT v FROM vs_dash_settings WHERE k='sec_dev_code'),(SELECT v FROM vs_dash_settings WHERE k='sec_sms'),(SELECT role FROM vs_admin_roles WHERE admin_id=32003)",database=database)
    need(policy=='0\t0\toff\tmoderator','EXPLICIT_SYNTHETIC_ORDINARY_STAFF_POLICY')
    report['fixture']={'fresh_database':True,'source_ddl_count':27,'auth_create_tables':5,'explicit_synthetic_users_supplement':True,
        'native_users_migration_claimed':False,'synthetic_accounts':2,'customer_verified_contact':True,
        'staff_role':'moderator','staff_active_pass':True,'setup_mode':False,'sms_enabled':False,
        'staff_policy_measured_from_synthetic_database':True,'staff_policy':'EXPLICIT_NATIVE_PASSWORD_AND_OWN_LOGIN_OTP','additional_owner_device_challenge':False,
        'default_device_policy_001_result':'BLOCKED_NOT_REPLACED','native_security_code_changed':False,
        'seeded_sessions':False,'initial_session_files':0,'payment':'on_receipt_only','online_payment_flags_disabled':True,
        'database_transport':'LITERAL_IPV4_LOOPBACK','credentials_exported':False,'sql_ledger':ledger}
    return database,staff_password

def postconditions(runtime,database,report):
    log_path=runtime.private_dir/'php.log'
    log=log_path.read_bytes() if log_path.is_file() else b'';need(len(log)<=1024*1024,'PRIVATE_PHP_LOG_BOUND')
    text=log.decode('utf-8','replace')
    sqlstates=sorted(set(re.findall(r'SQLSTATE\[([A-Z0-9]{5})\]',text)))
    vendors=sorted({int(x) for x in re.findall(r'SQLSTATE\[[A-Z0-9]{5}\][^\r\n]{0,80}?: ([0-9]{3,5}) ',text)})
    labels=[]
    if re.search(r"Data truncated for column 'scope'",text):labels.append('ENUM_SCOPE_VALUE_REJECTED')
    if 'Call to undefined function ' in text:labels.append('UNDEFINED_FUNCTION')
    if 'Base table or view not found' in text:labels.append('MISSING_SQL_OBJECT')
    report['safe_php_diagnostics']={'sqlstates':sqlstates,'vendor_numbers':vendors,'labels':labels,
        'raw_log_exported':False,'messages_paths_query_values_exported':False}
    del log,text
    rows=runtime.admin('SELECT id,number,status,pay FROM vs_biz_orders ORDER BY id LIMIT 3',database=database)
    orders=[]
    for line in rows.splitlines():
        cols=line.split('\t');need(len(cols)==4 and cols[0].isdigit() and re.fullmatch(r'VS-\d{6}-\d{5}',cols[1])
            and re.fullmatch(r'[a-z_]{1,32}',cols[2]) and re.fullmatch(r'[a-z_]{1,32}',cols[3]),'SAFE_ORDER_PROJECTION')
        orders.append({'id':int(cols[0]),'number':cols[1],'status':cols[2],'pay':cols[3]})
    raw=runtime.admin('SELECT (SELECT COUNT(*) FROM vs_biz_orders),(SELECT COUNT(*) FROM vs_biz_order_items),(SELECT COUNT(*) FROM vs_shop_checkouts),(SELECT COALESCE(SUM(reserved),0) FROM vs_biz_stock)',database=database)
    counts=raw.split('\t');need(len(counts)==4 and all(x.isdigit() for x in counts),'SAFE_ORDER_COUNTS')
    report['database_postconditions']={'orders':orders,'counts':dict(zip(['orders','items','checkouts','reserved_units'],map(int,counts))),
        'concurrency_test_repeated':False,'scope':'ONLY_THIS_FRESH_SYNTHETIC_DATABASE'}
    body=runtime.trace_path.read_bytes();need(len(body)<=1024*1024,'TRACE_BOUND')
    events=[json.loads(line) for line in body.splitlines()]
    http=[x for x in events if x['event']=='HTTP_FINISH'];mail=[x for x in events if x['event']!='HTTP_FINISH']
    union=sorted({p for x in http for p in x['included_source_paths']})
    trimmed=[]
    for x in http[:70]:
        row={k:v for k,v in x.items() if k!='included_source_paths'}
        row['included_source_count']=len(x['included_source_paths']);trimmed.append(row)
    report['native_http']={'requests':len(http),'all_source_pins_match':all(x['source_pins_match'] for x in http),
        'unknown_includes':sum(x['unknown_includes'] for x in http),'fatal_requests':sum(x['fatal_type'] is not None for x in http),
        'profiles':list({(x['php'],x['sapi']) for x in http}),'included_source_paths_union':union,'traces':trimmed,
        'traces_truncated':len(http)>70,'environment_PASS_scope':'input/runtime/local delivery only; browser scenarios have independent step statuses'}
    report['mail_events']=mail;report['mail_receiver']=runtime.receiver.receipt()
    report['gateway']={'application_route_delta_pinned':True,'requests':len(runtime.http),'request_capture_limit':800,'request_capture_truncated':len(runtime.http)>=800,'rows':runtime.http[:100],'rows_truncated':len(runtime.http)>100,'changed_static_assets':[x for x in runtime.http if x['path'] in ('/admin2/assets/viksale-logo-text-293x88.png','/admin2/assets/viksale-logo-text-293x88-light.png','/uploads/biz/p/qa32-sample.webp','/admin2/assets/vs-dash.min.css','/admin2/assets/vs-dash-shop.min.css')],'errors':runtime.gateway_errors,'error_diagnostics':runtime.gateway_error_diagnostics,'listener_queue_size':128,
        'tls_handshake_in_worker':True,'tls_handshake_timeout_seconds':8,'native_index_unchanged':True,'missing_api_routes_added':False,'direct_handler_fallbacks_added':False}
    unchanged=all(sha((runtime.app_root/'public_html'/rel).read_bytes())==pin for rel,pin in runtime.source_pins.items())
    report['source_after_run']={'files':len(runtime.source_pins),'all_exact':unchanged,'compared_to':'DECLARED_CASE_CANDIDATE_PLUS_UNCHANGED_SYNTHETIC_MEDIA'}
    need(unchanged and report['native_http']['all_source_pins_match'] and report['native_http']['unknown_includes']==0,'NATIVE_SOURCE_INTEGRITY')

def bounded_native_report(report):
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

def main():
    p=argparse.ArgumentParser();p.add_argument('--package-root',type=Path,required=True);p.add_argument('--commerce-archive',type=Path,required=True);p.add_argument('--qa65-archive',type=Path,required=True);args=p.parse_args()
    report={'schema':'viksale.qa747.environment/v1','status':'BLOCKED','started_utc':now(),'steps':[],
        'timeweb_requests':0,'live_site_login_requests':0,'real_payments':False,'external_mail_sent':0,
        'production_data_used':False,'otp_password_session_data_exported':False,'timeweb_admission':'HOLD_UNCHANGED',
        'phase':'INPUT_VALIDATION','scope':'Environment/runtime/local native mail delivery; browser login/order acceptance is separate'}
    runtime=stage=None;database=None
    try:
        need(args.package_root==Path('/opt/viksale-qa746') and HERE==args.package_root/'environment'
            and os.name=='posix' and os.geteuid()==0,'OWNED_DISPOSABLE_SCOPE')
        stage=Path(tempfile.mkdtemp(prefix='qa746-input-',dir='/tmp')).resolve();stage.chmod(0o700)
        report['phase']='SOURCE_ARCHIVE_AND_MEMBER_PINS'
        full,manifest,cz,m=source_inputs(args,stage,report);report['steps'].append({'step':'PINNED_NATIVE_INPUTS','status':'PASS'})
        report['phase']='FRESH_PHP_MYSQL_RUNTIME'
        runtime=make_runtime(full,manifest)
        with runtime:
            probe=runtime._run([runtime.php_cli,*runtime.php_flags,str(HERE/'route_probe.php'),
                str(runtime.app_root/'public_html/lib/VsPublicBrowse.php')],timeout=20)
            report['route_probe']=json.loads(probe.stdout)
            need(report['route_probe'].get('status')=='PASS','CANDIDATE_ROUTE_PROBE')
            database,staff_password=bootstrap(runtime,cz,m,report)
            report['environment']={'kind':'OWNED_FRESH_WSL1','php_cli':runtime.cli_profile,'mysql':runtime.mysql_version,
                'source_files':len(runtime.source_pins),'php_lint_files':runtime.php_linted_files,'mail_transport':'LOCAL_FIFO_RECEIVER'}
            report['steps'].append({'step':'FRESH_SYNTHETIC_DATABASE_NO_SESSIONS','status':'PASS'})
            report['phase']='LOCAL_FIFO_RECEIVER_AND_ADAPTER_SETUP'
            runtime.setup_mail();report['phase']='BOTH_PURPOSES_CGI_PREFLIGHT';report['mail_preflight']=runtime.preflight()
            report['steps'].append({'step':'BOTH_MAIL_PURPOSES_LOCAL_ONLY_BEFORE_BROWSER','status':'PASS'})
            report['phase']='LOCAL_TLS_BROWSER_GATEWAY';runtime.start_gateway()
            gate={'status':'PASS','native_call_confirmed':True,'local_only':True,'external_deny_before_transport':True}
            emit({'event':'READY','candidate_sha256':report['sources']['candidate_tree_sha256'],'host':HOST,'port':runtime.tls_port,'spki':runtime.spki,
                'customerLogin':CUSTOMER,'staffLogin':STAFF,'staffPassword':staff_password,'productId':32055,
                'productPath':'/market/p/32055/?v=32055','preflight':{'customer':gate,'staff':gate}})
            del staff_password
            report['phase']='NATIVE_BROWSER_SCENARIOS_AND_PRIVATE_CONTROL'
            for _ in range(8):
                command=incoming()
                if command['op']=='finish':break
                purpose=command.get('purpose');need(purpose in ('customer','staff'),'OTP_PURPOSE')
                code=runtime.receiver.take(purpose);emit({'event':'OTP','purpose':purpose,'code':code});del code
            else:raise Stop('CONTROL_OPERATION_LIMIT')
            report['phase']='SAFE_POSTCONDITIONS';postconditions(runtime,database,report)
            for kind,label in [('auth_code','CUSTOMER_NATIVE_CODE_DELIVERED'),('login_code','STAFF_NATIVE_CODE_DELIVERED')]:
                ok=runtime.receiver.accepted[kind]>=1
                report['steps'].append({'step':label,'status':'PASS' if ok else 'BLOCKED',
                    'reason':None if ok else 'NATIVE_MAIL_NOT_REACHED_OR_NOT_RECEIVED'})
            report['status']='PASS' if all(x['status']=='PASS' for x in report['steps']) else 'BLOCKED'
            report['phase']='COMPLETE'
    except Exception as e:
        fixed=str(e) if isinstance(e,Stop) or (RuntimeFailure and isinstance(e,RuntimeFailure)) else 'ENVIRONMENT_PREPARATION_OR_CONTROL_FAILED'
        report['reason']=fixed if re.fullmatch(r'[A-Z0-9_]{1,100}',fixed) else 'ENVIRONMENT_PREPARATION_OR_CONTROL_FAILED'
        report['stop_step']=report['phase']
        if runtime is not None:report['runtime_stop_phase']=runtime.phase
        report['steps'].append({'step':report['phase'],'status':'BLOCKED','reason':report['reason']})
        if runtime is not None and database is not None and getattr(runtime,'trace_path',None):
            try:postconditions(runtime,database,report)
            except Exception:report['safe_partial_diagnostics']='UNAVAILABLE_AFTER_STOP'
    finally:
        if runtime is not None and not runtime.cleanup_ok:
            try:runtime.close()
            except Exception:pass
        staging_removed=stage is None
        if stage is not None:
            try:shutil.rmtree(stage);staging_removed=True
            except Exception:staging_removed=False
        clean=(runtime is None or runtime.cleanup_ok) and staging_removed
        report['cleanup']={**(runtime.cleanup_report if runtime is not None else {}),'staging_removed':staging_removed,'completed':clean}
        report['steps'].append({'step':'OWNED_RUNTIME_CLEANUP','status':'PASS' if clean else 'BLOCKED'})
        if not clean:report['status']='BLOCKED';report['reason']='OWNED_CLEANUP_INCOMPLETE'
    report['finished_utc']=now();report=bounded_native_report(report);emit({'event':'STOPPED','report':report});return 0 if report['status']=='PASS' else 2

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:
        print('{"event":"STOPPED","report":{"status":"BLOCKED","reason":"ENVIRONMENT_ENTRY_FAILED"}}',flush=True)
        raise SystemExit(2)
