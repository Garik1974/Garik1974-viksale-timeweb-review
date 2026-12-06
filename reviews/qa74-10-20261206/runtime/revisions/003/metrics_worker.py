"""One exact-source module variant, one disposable MySQL server and database."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time

SAFE_ENV={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
DISABLED='mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,stream_socket_server,stream_socket_accept,socket_create,socket_create_listen,socket_connect,socket_send,socket_sendto,socket_sendmsg,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open,pcntl_exec,dl'
CASES={'ACT-01':['positive','bot','no_session','absent'],'ADSRC-01':['positive'],'GROWTH-01':['positive','legacy_only','anonymous_only','time_flag_off','valid_zero']}
def now(): return datetime.now(timezone.utc).isoformat()
def need(ok,label):
    if not ok: raise RuntimeError(label)
def safe_label(e): return str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]{1,100}',str(e)) else 'BOUNDED_METRIC_WRAPPER_FAILURE'
def terminate(*_): raise RuntimeError('OWNED_METRIC_TERMINATED')
def stop(p):
    if p is None: return True
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGTERM)
        try: p.wait(timeout=15)
        except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL); p.wait(timeout=5)
    return p.poll() is not None
def main():
    signal.signal(signal.SIGTERM,terminate)
    a=argparse.ArgumentParser()
    for n in ('case','variant','commit'): a.add_argument('--'+n,required=True)
    for n in ('package','private','out'): a.add_argument('--'+n,type=Path,required=True)
    args=a.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    report={'schema':'viksale.qa7410.metric-wrapper/v1','case':args.case,'variant':args.variant,'status':'BLOCKED',
        'started_utc':now(),'checkout_commit':args.commit,'fresh_server_per_variant':True,'fresh_database_per_variant':True,
        'network_transport':'UNIX_SOCKET_SKIP_NETWORKING','external_mail_sent':0,'installations':0,
        'application_integration_claimed':False,'ten_unproven_metrics':'UNAVAILABLE_UNCHANGED'}
    dbp=php=None; created=False; private_created=False; database=None; cnf=None; child_report=None; dropped=False
    def command(argv,data=None,timeout=30):
        r=subprocess.run(argv,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,env=SAFE_ENV,cwd=args.private)
        need(r.returncode==0,'OWNED_MYSQL_COMMAND_FAILED'); need(len(r.stdout)<200000,'MYSQL_OUTPUT_BOUND')
        return r.stdout.decode('utf-8','strict').strip()
    def sql(text): return command(['/usr/bin/mysql','--defaults-file='+str(cnf),'--batch','--skip-column-names','--connect-timeout=3'],text.encode())
    try:
        need(os.geteuid()==0 and args.private.is_absolute() and args.private.resolve()==args.private
            and args.private.is_relative_to(Path('/tmp')) and args.private.parent.is_dir()
            and args.private.parent.name.startswith('qa7410-owned-') and not args.private.exists(),'OWNED_METRICS_SCOPE')
        need(args.case in CASES and args.variant in CASES[args.case],'FINITE_CASE_VARIANT')
        need(re.fullmatch(r'[0-9a-f]{40}',args.commit) is not None,'CHECKOUT_PIN')
        args.private.mkdir(mode=0o700);private_created=True
        data=args.private/'data'; data.mkdir(mode=0o700)
        tmp=args.private/'tmp'; tmp.mkdir(mode=0o700)
        php_private=args.private/'php'; php_private.mkdir(mode=0o700)
        sock=args.private/'mysql.sock'; cnf=args.private/'admin.cnf'
        cnf.write_text('[client]\nprotocol=SOCKET\nuser=root\nsocket='+str(sock)+'\n');cnf.chmod(0o600)
        report['phase']='INITIALIZE_FRESH_MYSQL'
        command(['/usr/sbin/mysqld','--no-defaults','--initialize-insecure','--user=root','--datadir='+str(data),
            '--log-error='+str(args.private/'mysql-init.log'),'--innodb-use-native-aio=OFF'],timeout=90)
        report['phase']='START_FRESH_MYSQL_SKIP_NETWORKING'
        argv=['/usr/sbin/mysqld','--no-defaults','--user=root','--datadir='+str(data),'--skip-networking','--socket='+str(sock),
            '--mysqlx=OFF','--skip-log-bin','--skip-name-resolve','--event-scheduler=OFF','--default-time-zone=+00:00',
            '--local-infile=0','--secure-file-priv=NULL','--innodb-use-native-aio=OFF','--tmpdir='+str(tmp),
            '--log-error='+str(args.private/'mysql.log'),'--pid-file='+str(args.private/'mysql.pid')]
        dbp=subprocess.Popen(argv,cwd=args.private,env=SAFE_ENV,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            need(dbp.poll() is None,'OWNED_MYSQL_EXITED')
            try:
                if sql('SELECT 1')=='1': break
            except RuntimeError: pass
            time.sleep(.15)
        else: raise RuntimeError('OWNED_MYSQL_START_TIMEOUT')
        secret=secrets.token_hex(32)
        sql("ALTER USER 'root'@'localhost' IDENTIFIED BY '"+secret+"'")
        cnf.write_text('[client]\nprotocol=SOCKET\nuser=root\nsocket='+str(sock)+'\npassword='+secret+'\n');cnf.chmod(0o600)
        prefix={'ACT-01':'act','ADSRC-01':'adsrc','GROWTH-01':'growth'}[args.case]
        database='qa7410_m_'+prefix+'_'+args.variant+'_'+secrets.token_hex(6)
        need(re.fullmatch(r'qa7410_m_[a-z0-9_]{1,52}',database) is not None and len(database)<=64,'EXACT_DB_NAME')
        sql(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');created=True
        report['database']={'name':database,'fresh_datadir':True,'transport':'UNIX_SOCKET','skip_networking':sql('SELECT @@skip_networking')=='1','mysql_version':sql('SELECT VERSION()'),'preexisting_tables':int(sql(f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='{database}'"))}
        need(report['database']['skip_networking'] and report['database']['preexisting_tables']==0,'DATABASE_ISOLATION_GATE')
        report['phase']='EXACT_NATIVE_PHP_MODULE_CASE'
        flags=['-n','-d','display_errors=0','-d','log_errors=0','-d','allow_url_fopen=0','-d','allow_url_include=0',
            '-d','sendmail_path=/bin/false','-d','disable_functions='+DISABLED,
            '-d','open_basedir='+str(args.package)+':'+str(args.private)]
        for module in ['pdo','mysqlnd','pdo_mysql','mbstring','ctype','fileinfo','iconv']: flags+=['-d','extension='+module]
        env=dict(SAFE_ENV,QA7410_METRICS_DSN='mysql:unix_socket='+str(sock)+';dbname='+database+';charset=utf8mb4',
            QA7410_METRICS_USER='root',QA7410_METRICS_PASSWORD=secret,QA7410_METRICS_EXPECTED_DB=database,
            QA7410_METRICS_PRIVATE_DIR=str(php_private))
        php=subprocess.Popen(['/usr/bin/php8.3',*flags,str(args.package/'run_case.php'),args.case,args.variant,str(php_private/'result.json')],
            cwd=args.package,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        del env,secret
        try: stdout,_=php.communicate(timeout=70)
        except subprocess.TimeoutExpired: stop(php); raise RuntimeError('PHP_CASE_TIMEOUT')
        need(len(stdout)<=4096 and php.returncode in (0,2),'PHP_CASE_EXIT_CONTRACT')
        report['php_return_code']=php.returncode
        result=php_private/'result.json';need(result.is_file() and not result.is_symlink(),'PHP_CASE_RECEIPT_MISSING')
        raw=result.read_bytes();need(len(raw)<=60000,'PHP_CASE_RECEIPT_BOUND')
        child_report=json.loads(raw)
        need(child_report['schema']=='viksale.qa7410.metric-case/v1' and child_report['case']==args.case and child_report['variant']==args.variant,'PHP_CASE_RECEIPT_IDENTITY')
        (args.out/'NATIVE-METRIC-CASE.json').write_bytes(raw)
        report['native_result']={'path':'NATIVE-METRIC-CASE.json','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'status':child_report['status'],'step_count':len(child_report['steps']),'stop':child_report.get('stop')}
        report['status']='PASS' if child_report['status']=='PASS' and php.returncode==0 else 'BLOCKED'
    except Exception as e:
        report['reason']=safe_label(e)
    finally:
        php_stopped=db_stopped=False
        try: php_stopped=stop(php)
        except Exception: pass
        if created and dbp is not None and dbp.poll() is None:
            try:
                sql(f'DROP DATABASE `{database}`')
                dropped=sql(f"SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='{database}'")=='0'
            except Exception: pass
        try: db_stopped=stop(dbp)
        except Exception: pass
        if private_created and args.private.exists():shutil.rmtree(args.private,ignore_errors=True)
        report['cleanup']={'database_created':created,'database_drop_verified':dropped if created else None,
            'php_stopped':php_stopped,'mysql_stopped':db_stopped,'private_ownership_established':private_created,
            'owned_datadir_private_tree_removed':not args.private.exists() if private_created else None,
            'completed':php_stopped and db_stopped and (not private_created or not args.private.exists()) and (not created or dropped)}
        if not report['cleanup']['completed']:report['status']='BLOCKED'
        report['finished_utc']=now()
        (args.out/'QA7410-METRIC-WRAPPER.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
    print(json.dumps({'case':args.case,'variant':args.variant,'status':report['status']}))
    return 0 if report['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
