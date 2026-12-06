"""QA746 closed local FIFO receiver. No socket, DNS, relay or durable mail storage."""
from __future__ import annotations
import contextlib, hmac, json, os, re, secrets, select, shutil, stat, threading, time
from pathlib import Path

class ClosedReceiver:
    def __init__(self, path:Path, token:str, allowlist:dict):
        self.path,self.token,self.allowlist=path,token,dict(allowlist)
        self.accepted={'auth_code':0,'login_code':0};self.rejected=0;self.protocol_errors=0
        self._codes={};self._condition=threading.Condition();self.callers=[]
        self.channels_created=0;self.private_fifo_pairs_verified=True
        path.mkdir(mode=0o700)
    def receive(self,value):
        if not isinstance(value,dict) or set(value)!={'op','token','kind','recipient','subject','text','native_callers'}:
            self.rejected+=1;return False
        kind=value.get('kind')
        if (value.get('op')!='deliver' or not isinstance(value.get('token'),str)
            or not hmac.compare_digest(self.token,value['token']) or kind not in self.allowlist
            or value.get('recipient')!=self.allowlist[kind] or not isinstance(value.get('text'),str)
            or not isinstance(value.get('subject'),str) or not isinstance(value.get('native_callers'),list)):
            self.rejected+=1;return False
        callers=value['native_callers']
        required={'vseMailSend'} if kind=='auth_code' else {'vsdMailSystem','vsdCodeSend'}
        if not required<=set(callers) or any(not isinstance(f,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,80}',f) for f in callers):
            self.rejected+=1;return False
        codes=set(re.findall(r'(?<!\d)\d{6}(?!\d)',value['subject']+'\n'+value['text']))
        if len(codes)!=1:
            self.rejected+=1;return False
        with self._condition:
            self._codes[kind]=codes.pop();self.accepted[kind]+=1
            self.callers.append({'purpose':kind,'native_callers':callers,'accepted':True})
            self._condition.notify_all()
        return True
    @contextlib.contextmanager
    def channel(self):
        """One owned FIFO pair per CGI; payload is only in kernel pipe buffers/RAM."""
        root=self.path/('request-'+secrets.token_hex(12));root.mkdir(mode=0o700)
        incoming,ack=root/'incoming.fifo',root/'ack.fifo'
        fds=[];stop=threading.Event();thread=None
        try:
            for path in (incoming,ack):
                os.mkfifo(path,0o600)
                fd=os.open(path,os.O_RDWR|os.O_NONBLOCK|os.O_NOFOLLOW);fds.append(fd)
                st=os.fstat(fd)
                valid=stat.S_ISFIFO(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.geteuid()
                self.private_fifo_pairs_verified=self.private_fifo_pairs_verified and valid
                if not valid:raise RuntimeError('LOCAL_FIFO_BOUNDARY')
            self.channels_created+=1
            def serve():
                buffer=bytearray()
                try:
                    while not stop.is_set():
                        if not select.select([fds[0]],[],[],0.1)[0]:continue
                        part=os.read(fds[0],65536)
                        if not part:continue
                        buffer.extend(part)
                        if len(buffer)>65536:raise ValueError()
                        while b'\n' in buffer:
                            line,_,remaining=buffer.partition(b'\n');buffer[:]=remaining
                            value=json.loads(line);ok=self.receive(value)
                            reply={'ok':True,'kind':value['kind'],'transport':'LOCAL_FIFO_RECEIVER'} if ok else {'ok':False}
                            encoded=json.dumps(reply,separators=(',',':')).encode()+b'\n'
                            if os.write(fds[1],encoded)!=len(encoded):raise ValueError()
                except Exception:
                    self.protocol_errors+=1
                finally:buffer.clear()
            thread=threading.Thread(target=serve,daemon=True);thread.start()
            yield {'QA746_MAIL_IN':str(incoming),'QA746_MAIL_ACK':str(ack)}
        finally:
            stop.set()
            if thread is not None:thread.join(2)
            for fd in fds:os.close(fd)
            shutil.rmtree(root)
    def take(self,purpose,timeout=12):
        kind={'customer':'auth_code','staff':'login_code'}.get(purpose)
        if kind is None:raise RuntimeError('UNKNOWN_OTP_PURPOSE')
        deadline=time.monotonic()+timeout
        with self._condition:
            while kind not in self._codes:
                left=deadline-time.monotonic()
                if left<=0:raise RuntimeError('NATIVE_OTP_NOT_RECEIVED')
                self._condition.wait(left)
            return self._codes.pop(kind)
    def receipt(self):
        return {'transport':'LOCAL_FIFO_RECEIVER','address_family':'NONE','tcp_listener':False,
            'relay':False,'forwarding':False,'queue_or_spool':False,'persistent_message_storage':False,
            'directory_owner_matches_runtime':self.path.stat().st_uid==os.geteuid(),
            'directory_mode_private':stat.S_IMODE(self.path.stat().st_mode)==0o700,
            'private_fifo_pairs_verified':self.private_fifo_pairs_verified,'channels_created':self.channels_created,
            'accepted_by_purpose':dict(self.accepted),
            'rejected':self.rejected,'protocol_errors':self.protocol_errors,'native_calls':list(self.callers),
            'otp_storage':'RAM_ONLY','raw_mail_or_otp_exported':False}
    def close(self):
        with self._condition:self._codes.clear()
