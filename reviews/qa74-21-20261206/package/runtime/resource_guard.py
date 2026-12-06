"""QA7421 owned Xvfb metadata and guarded teardown; never changes product sources."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import threading
import time

def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def label(error):
    value=str(error)
    return value if re.fullmatch(r'[A-Z0-9_]{1,100}',value) else 'OWNED_RESOURCE_GUARD_FAILURE'
def process(pid):
    path=Path('/proc')/str(pid)
    fields=(path/'stat').read_text().split(') ',1)[1].split()
    row={'pid':pid,'state':fields[0],'pgrp':int(fields[2]),'session':int(fields[3]),
         'start_ticks':fields[19],'uid':path.stat().st_uid,'netns':os.readlink(path/'ns/net')}
    again=(path/'stat').read_text().split(') ',1)[1].split()
    need(again[19]==row['start_ticks'],'RESOURCE_PROCESS_CHANGED_DURING_READ')
    return row
def equal_process(a,b):
    return all(a[k]==b[k] for k in ('pid','pgrp','session','start_ticks','uid','netns'))
def own_group(pgid,ns):
    rows=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if os.readlink(p/'ns/net')!=ns:continue
            row=process(int(p.name))
            if row['pgrp']==pgid and row['session']==pgid and row['state']!='Z':
                need(row['uid']==os.geteuid(),'RESOURCE_GROUP_OWNER_CHANGED')
                rows.append(row)
        except (FileNotFoundError,ProcessLookupError):pass
        except PermissionError:raise RuntimeError('RESOURCE_GROUP_SCAN_PERMISSION_UNKNOWN') from None
        except (OSError,ValueError,IndexError):raise RuntimeError('RESOURCE_GROUP_SCAN_COVERAGE_UNKNOWN') from None
    return rows
def send(row,sig):
    fd=None
    try:
        fd=os.pidfd_open(row['pid'],0)
        current=process(row['pid'])
        if current['state']=='Z':return False
        need(equal_process(row,current),'RESOURCE_SIGNAL_IDENTITY_CHANGED')
        signal.pidfd_send_signal(fd,sig,None,0)
        return True
    except (FileNotFoundError,ProcessLookupError):return False
    finally:
        if fd is not None:os.close(fd)
def stop_owned(child,ns):
    if child is None:return {'allocated':False,'stopped':True}
    if child.poll() is not None:
        remaining=own_group(child.pid,ns)
        need(not remaining,'REAPED_PROCESS_GROUP_REMAINS_UNKNOWN')
        return {'allocated':True,'already_reaped':True,'stopped':True,'remaining_group_members':0}
    leader=process(child.pid)
    need(leader['pgrp']==leader['session']==child.pid and leader['netns']==ns
         and leader['uid']==os.geteuid(),'OWNED_CHILD_GROUP_REQUIRED')
    before=own_group(child.pid,ns);pins={row['pid']:row for row in before}
    term=0;killed=0
    for row in before:term+=send(row,signal.SIGTERM)
    deadline=time.monotonic()+5
    while own_group(child.pid,ns) and time.monotonic()<deadline:time.sleep(.025)
    for row in own_group(child.pid,ns):
        prior=pins.get(row['pid'])
        need(prior is not None and equal_process(prior,row),'RESOURCE_NEW_OR_CHANGED_GROUP_MEMBER')
        killed+=send(prior,signal.SIGKILL)
    child.wait(timeout=5)
    deadline=time.monotonic()+3
    while own_group(child.pid,ns) and time.monotonic()<deadline:time.sleep(.025)
    need(not own_group(child.pid,ns),'RESOURCE_GROUP_NOT_STOPPED')
    return {'allocated':True,'stopped':True,'remaining_group_members':0,
            'term_signals':term,'kill_signals':killed,'pidfd_identity_bound':True}
def owned_private(path,root):
    path=Path(path);root=Path(root)
    need(path.is_absolute() and path.is_relative_to(root) and path.parent==root
         and re.fullmatch(r'qa7417-runtime-[A-Za-z0-9_-]{8}',path.name),
         'RUNTIME_CLEANUP_PRIVATE_SCOPE')
    s=path.lstat()
    need(stat.S_ISDIR(s.st_mode) and not path.is_symlink() and path.resolve(strict=True)==path
         and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,
         'RUNTIME_CLEANUP_PRIVATE_IDENTITY')
    return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)]
def install_close_guard(runtime,root,report):
    original=runtime.close
    attempted=False
    def close():
        nonlocal attempted
        if attempted:return
        attempted=True
        receipt={'status':'BLOCKED','baseline_removal_called':False,
                 'all_processes_stopped_before_removal':False,'retained_on_unknown':True}
        report['runtime_close_guard']=receipt
        runtime.cleanup_ok=False
        try:
            ns=os.readlink('/proc/self/ns/net')
            private=runtime.private_dir
            identity=owned_private(private,root) if private is not None else None
            gateway=getattr(runtime,'gateway',None)
            thread=getattr(runtime,'gateway_thread',None)
            if gateway is not None:
                if thread is not None and thread.is_alive():gateway.shutdown()
                gateway.server_close()
                if thread is not None:thread.join(3)
                need(thread is None or not thread.is_alive(),'OWNED_GATEWAY_THREAD_REMAINS')
            with runtime.process_lock:php=list(runtime.php_processes)
            children=[getattr(runtime,'_db',None),getattr(runtime,'_server',None),*php]
            unique=[]
            for child in children:
                if child is not None and all(child is not x for x in unique):unique.append(child)
            receipt['processes']=[stop_owned(child,ns) for child in unique]
            # TLS request handlers belong to this exact private gateway instance.
            def handlers():
                return [t for t in threading.enumerate() if t.is_alive()
                        and getattr(getattr(t,'_target',None),'__self__',None) is gateway
                        and t is not thread] if gateway is not None else []
            deadline=time.monotonic()+25
            while handlers() and time.monotonic()<deadline:time.sleep(.04)
            need(not handlers(),'OWNED_GATEWAY_HANDLERS_REMAIN')
            with runtime.process_lock:
                need(not any(p.poll() is None for p in runtime.php_processes),'OWNED_CGI_REMAINS')
                runtime.php_processes.clear()
            smtp=getattr(runtime,'_smtp',None)
            smtp_thread=getattr(runtime,'_smtp_thread',None)
            if smtp is not None:
                if smtp_thread is not None and smtp_thread.is_alive():smtp.shutdown()
                smtp.server_close()
                if smtp_thread is not None:smtp_thread.join(3)
                need(smtp_thread is None or not smtp_thread.is_alive(),'OWNED_SMTP_THREAD_REMAINS')
            receiver=getattr(runtime,'receiver',None)
            if receiver is not None:receiver.close()
            runtime.inbox.clear()
            if private is not None:
                need(owned_private(private,root)==identity,'RUNTIME_CLEANUP_IDENTITY_CHANGED')
            need(shutil.rmtree.avoids_symlink_attacks,'FD_SAFE_RMTREE_REQUIRED')
            # Avoid re-signalling reaped PIDs inside the unchanged baseline close.
            runtime._db=None;runtime._server=None;runtime._smtp=None;runtime._smtp_thread=None
            runtime.gateway=None;runtime.gateway_thread=None
            receipt['all_processes_stopped_before_removal']=True
            receipt['baseline_removal_called']=True
            original()
            need(runtime.cleanup_ok and (private is None or not private.exists()),
                 'BASELINE_OWNED_TREE_REMOVAL_NOT_CONFIRMED')
            receipt.update(status='PASS',retained_on_unknown=False,
                           gateway_handlers_remaining=0,private_tree_removed=True)
        except Exception as error:
            runtime.cleanup_ok=False
            runtime.cleanup_report={'attempted':True,'processes_stopped':False,
                'private_tree_removed':False,'otp_ram_cleared':False,
                'guard_reason':label(error),'coordinator_cleanup_required':True}
            receipt['reason']=label(error)
    runtime.close=close
def capture_xvfb():
    match=re.fullmatch(r':([0-9]+)(?:\.0)?',os.environ.get('DISPLAY',''))
    need(match is not None,'XVFB_DISPLAY_SCOPE')
    number=int(match.group(1))
    need(1<=number<=65535,'XVFB_DISPLAY_BOUND')
    lock=Path('/tmp')/('.X'+str(number)+'-lock')
    socket=Path('/tmp/.X11-unix')/('X'+str(number))
    need(socket.parent.is_dir() and not socket.parent.is_symlink()
         and socket.parent.resolve(strict=True)==socket.parent,'X11_SHARED_PARENT_CANONICAL')
    before=lock.lstat()
    need(stat.S_ISREG(before.st_mode) and not lock.is_symlink()
         and lock.resolve(strict=True)==lock and before.st_uid==os.geteuid()
         and 0<before.st_size<=128,'XVFB_OWNED_LOCK_SCOPE')
    fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        actual=os.fstat(stream.fileno())
        need((actual.st_dev,actual.st_ino,actual.st_uid,actual.st_size)==
             (before.st_dev,before.st_ino,before.st_uid,before.st_size),'XVFB_LOCK_IDENTITY')
        raw=stream.read(129)
    need(re.fullmatch(rb'\s*[0-9]+\s*',raw) is not None,'XVFB_LOCK_PID_SHAPE')
    pid=int(raw.strip());row=process(pid)
    need(row['netns']==os.readlink('/proc/self/ns/net') and row['uid']==os.geteuid()
         and row['pgrp']==os.getpgrp() and row['session']==os.getsid(0)
         and Path(os.readlink(Path('/proc')/str(pid)/'exe')).resolve(strict=True)==Path('/usr/bin/Xvfb').resolve(strict=True),
         'XVFB_PROCESS_IDENTITY')
    sock=socket.lstat()
    need(stat.S_ISSOCK(sock.st_mode) and not socket.is_symlink()
         and socket.resolve(strict=True)==socket and sock.st_uid==os.geteuid(),
         'XVFB_OWNED_SOCKET_SCOPE')
    need(equal_process(row,process(pid)),'XVFB_IDENTITY_CHANGED_DURING_CAPTURE')
    resources=[]
    for path,s,kind in ((lock,before,'lock'),(socket,sock,'unix_socket')):
        resources.append({'path':str(path),'kind':kind,'dev':s.st_dev,'ino':s.st_ino,
                          'uid':s.st_uid,'gid':s.st_gid,'mode':oct(stat.S_IMODE(s.st_mode))})
    return {'status':'PASS','display':number,'resources':resources,
            'xvfb':{key:row[key] for key in ('pid','start_ticks','uid','pgrp','session')},
            'namespace_sha256':hashlib.sha256(row['netns'].encode()).hexdigest(),
            'same_fresh_namespace':True,'capture_before_sql':True,
            'shared_parent_modified':False,'cleanup_requires_exact_owned_paths_absent':True}
