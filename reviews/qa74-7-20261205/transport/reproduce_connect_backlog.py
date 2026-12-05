"""Controlled loopback listener burst; not a retrospective diagnosis of run001/002."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import json,platform,socket,socketserver,threading,time

def trial(queue):
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.settimeout(.5)
            try:self.request.recv(1)
            except OSError:pass
    class Server(socketserver.ThreadingTCPServer):
        daemon_threads=True
        request_queue_size=queue
    server=Server(('127.0.0.1',0),Handler)
    clients=[];lock=threading.Lock();barrier=threading.Barrier(40)
    def connect(_):
        barrier.wait()
        try:
            s=socket.create_connection(server.server_address,timeout=.15)
            with lock:clients.append(s)
            return 'CONNECTED'
        except TimeoutError:return 'CONNECT_TIMEOUT'
        except OSError:return 'CONNECT_OSERROR'
    # Deliberately pause accept during one bounded burst, isolating queue capacity.
    with ThreadPoolExecutor(max_workers=40) as pool:
        results=list(pool.map(connect,range(40)))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    for s in clients:
        try:s.sendall(b'x')
        except OSError:pass
        s.close()
    server.shutdown();server.server_close();worker.join(2)
    return {'request_queue_size':queue,'attempts':40,'connected':results.count('CONNECTED'),
     'connect_timeout':results.count('CONNECT_TIMEOUT'),'connect_oserror':results.count('CONNECT_OSERROR'),
     'controlled_accept_pause':True,'all_client_sockets_closed':True,'server_thread_stopped':not worker.is_alive()}

if __name__=='__main__':
    default=socketserver.ThreadingTCPServer.request_queue_size
    a,b=trial(default),trial(128)
    result={'schema':'viksale.qa747.loopback-listener-capacity/v1','observed_at_utc':datetime.now(timezone.utc).isoformat(),
     'runtime':platform.python_version(),'os':platform.system(),'loopback_only':True,'application_database_mail_used':False,
     'baseline_default':a,'bounded_capacity_candidate':b,
     'status':'PASS' if a['connected']<40 and b['connected']==40 and a['server_thread_stopped'] and b['server_thread_stopped'] else 'INCONCLUSIVE',
     'scope':'Controlled queue capacity while accept is deliberately paused. Does not prove the cause of earlier browser resource failures.',
     'proposed_test_only_change':'Explicit queue capacity128 in owned CONNECT proxy and TLS gateway; no new destinations or native application changes.'}
    target=Path(__file__).with_name('CONNECT-BACKLOG-REPRO.json')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result))
