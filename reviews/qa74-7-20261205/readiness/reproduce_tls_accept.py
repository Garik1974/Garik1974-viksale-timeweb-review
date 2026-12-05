"""Local synthetic transport reproduction; no app, database, mail, or external host."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import http.server
import json
from pathlib import Path
import platform
import socket
import ssl
import subprocess
import tempfile
import threading
import time


def now():
    return datetime.now(timezone.utc).isoformat()


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Length', '2')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(b'ok')


class ObservedServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        self.accept_started = threading.Event()
        super().__init__(('127.0.0.1', 0), Handler)

    def get_request(self):
        self.accept_started.set()
        return super().get_request()

    def handle_error(self, *_):
        pass


class WorkerHandshakeServer(ObservedServer):
    def process_request_thread(self, request, client_address):
        try:
            request.settimeout(2)
            # Match the proposed fix: accept raw TCP and handshake per worker.
            request = self.tls_context.wrap_socket(request, server_side=True)
            super().process_request_thread(request, client_address)
        except (OSError, ssl.SSLError):
            request.close()


def request(port):
    start = time.monotonic()
    context = ssl._create_unverified_context()
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=.7) as raw:
            with context.wrap_socket(raw, server_hostname='loopback.example.test') as connection:
                connection.sendall(b'GET /fixed-test HTTP/1.1\r\nHost: loopback.example.test\r\nConnection: close\r\n\r\n')
                response = connection.recv(4096)
                result = 'HTTP_200' if response.startswith(b'HTTP/1.1 200') else 'UNEXPECTED_STATUS'
    except (TimeoutError, socket.timeout):
        result = 'TLS_HANDSHAKE_TIMEOUT'
    except (OSError, ssl.SSLError):
        result = 'TRANSPORT_ERROR'
    return {'result': result, 'elapsed_ms': round((time.monotonic() - start) * 1000, 3)}


def run_case(context, worker_handshake):
    server = WorkerHandshakeServer() if worker_handshake else ObservedServer()
    server.tls_context = context
    port = server.server_address[1]
    if not worker_handshake:
        # Exact architecture in QA746 linux_flow.py: TLS listener is wrapped.
        server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    idle = socket.create_connection(('127.0.0.1', port), timeout=1)
    try:
        if not server.accept_started.wait(1):
            raise RuntimeError('accept was not reached')
        blocked_or_live = request(port)
    finally:
        idle.close()
    recovered = request(port)
    server.shutdown()
    server.server_close()
    thread.join(2)
    return {'tls_handshake_location': 'worker' if worker_handshake else 'accept_thread',
            'raw_idle_connection_opened_first': True,
            'active_request_while_idle_open': blocked_or_live,
            'active_request_after_idle_closed': recovered,
            'owned_listener_closed': True}


def main():
    report = {'schema': 'viksale.qa747.transport-reproduction/v1', 'started_at_utc': now(),
              'environment': {'os': platform.system(), 'python': platform.python_version(),
                              'openssl': ssl.OPENSSL_VERSION, 'address': 'IPv4 loopback only'},
              'scope': 'Controlled reproduction of harness head-of-line blocking; not attribution of QA746 run002',
              'external_connections': 0, 'application_or_db_or_mail_executed': False}
    with tempfile.TemporaryDirectory(prefix='qa747-tls-repro-') as name:
        directory = Path(name)
        cert, key = directory / 'cert.pem', directory / 'key.pem'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                        '-subj', '/CN=loopback.example.test', '-out', str(cert), '-keyout', str(key)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=10)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        report['baseline_architecture'] = run_case(context, False)
        report['worker_handshake_architecture'] = run_case(context, True)
    report['temporary_certificates_removed'] = True
    report['finished_at_utc'] = now()
    baseline = report['baseline_architecture']
    corrected = report['worker_handshake_architecture']
    report['status'] = 'PASS' if (baseline['active_request_while_idle_open']['result'] == 'TLS_HANDSHAKE_TIMEOUT'
        and baseline['active_request_after_idle_closed']['result'] == 'HTTP_200'
        and corrected['active_request_while_idle_open']['result'] == 'HTTP_200'
        and corrected['active_request_after_idle_closed']['result'] == 'HTTP_200') else 'BLOCKED'
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
