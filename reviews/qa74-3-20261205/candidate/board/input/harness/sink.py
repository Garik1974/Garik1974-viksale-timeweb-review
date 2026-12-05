"""Actual closed SMTP DATA receiver, with native OTP observation only in RAM.

No spool, relay, forwarding, outbound client, raw message log or OTP digest.
The protocol handler is based on the exact accepted QA741 sink.
"""
import base64
import email.policy
import email.parser
import hmac
import re
import socketserver
import threading
import time

from common import Blocked

COUNTERS = ('tcp_connections', 'auth_attempts', 'mail_from_commands',
            'rcpt_commands', 'data_commands', 'accepted_messages',
            'denied_recipients', 'protocol_errors')


class Sink(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, token, recipients):
        self.lock = threading.Condition()
        self.counts = dict.fromkeys(COUNTERS, 0)
        self.receipts = []
        self.token, self.recipients = token, dict(recipients)
        self.allowed = set(recipients.values())
        self._codes = {}
        self.codes_consumed = 0
        self.cleared = False
        self.started = False
        self.active_connections = 0
        super().__init__(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.serve_forever,
                                       kwargs={'poll_interval': 0.02}, daemon=True)

    def start(self):
        self.thread.start()
        self.started = True

    def process_request_thread(self, request, client_address):
        with self.lock:
            self.active_connections += 1
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self.lock:
                self.active_connections -= 1
                self.lock.notify_all()

    def stop(self):
        if self.started:
            self.shutdown()
        self.server_close()
        if self.started:
            self.thread.join(timeout=3)
        with self.lock:
            deadline = time.monotonic() + 6
            while self.active_connections and time.monotonic() < deadline:
                self.lock.wait(max(0.01, deadline - time.monotonic()))
            complete = self.active_connections == 0 and not self.thread.is_alive()
        self.clear()
        return complete

    def inc(self, name):
        with self.lock:
            self.counts[name] += 1

    def snapshot(self):
        with self.lock:
            return {'counts': dict(self.counts), 'receipts': list(self.receipts),
                    'queue_backend_configured': False, 'spool_files_created': 0,
                    'relay_forwarding_or_fallback_implemented': False,
                    'otp_digest_or_message_digest_emitted': False,
                    'codes_consumed_by_http_harness': self.codes_consumed,
                    'pending_codes_in_ram': len(self._codes),
                    'active_connections': self.active_connections,
                    'bind': '127.0.0.1'}

    def handle_error(self, request, client_address):
        self.inc('protocol_errors')

    def accept_message(self, envelope_to, raw):
        try:
            message = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw)
            names = ('From', 'To', 'Subject', 'Content-Type',
                     'Content-Transfer-Encoding', 'X-VikSale-Test-Purpose')
            if any(len(message.get_all(name, [])) != 1 for name in names):
                return False
            purpose = str(message['X-VikSale-Test-Purpose'])
            if purpose not in self.recipients:
                return False
            body = message.get_payload(decode=True)
            if not isinstance(body, bytes):
                return False
            text = body.decode('utf-8', 'strict').replace('\r\n', '\n')
            if purpose == 'customer_login':
                pattern = (re.escape('Код входа: ') + r'([0-9]{6})'
                           + re.escape('\nСрок действия — 10 минут. Никому не сообщайте код.'))
            else:
                pattern = (re.escape('Код для входа (вход в админку): ') + r'([0-9]{6})'
                           + re.escape('\nДействует 10 минут. Никому его не сообщайте — сотрудники ВикСейл его не спрашивают.\n'
                                       'Если вы не входили — смените пароль админки.'))
            match = re.fullmatch(pattern, text)
            if match is None:
                return False
            code = match[1]
            subject = 'Код входа в ВикСейл' if purpose == 'customer_login' else 'ВикСейл: код входа ' + code
            checks = {
                'purpose_matches_native_caller': True,
                'envelope_recipient_matches_allowlist': envelope_to == self.recipients[purpose],
                'header_recipient_matches_allowlist': str(message['To']) == self.recipients[purpose],
                'synthetic_sender_matches': str(message['From']) == 'no-reply@viksale-test.invalid',
                'native_subject_matches': str(message['Subject']) == subject,
                'native_body_matches': True,
                'six_decimal_digits_extracted': re.fullmatch(r'[0-9]{6}', code) is not None,
                'mime_plain_utf8_base64': message.get_content_type() == 'text/plain'
                    and message.get_content_charset() == 'utf-8'
                    and str(message['Content-Transfer-Encoding']).lower() == 'base64',
                'no_mime_parser_defects': not message.defects,
            }
            if not all(checks.values()):
                return False
            with self.lock:
                if any(r['purpose'] == purpose for r in self.receipts):
                    return False
                self._codes[purpose] = code
                self.receipts.append({'purpose': purpose, 'received_complete_smtp_data': True,
                                      'code_length': 6, 'checks': checks})
                self.counts['accepted_messages'] += 1
                self.lock.notify_all()
            return True
        except Exception:
            return False

    def take(self, purpose):
        if purpose not in ('customer_login', 'staff_login'):
            raise Blocked('SMTP_PURPOSE_SCOPE')
        with self.lock:
            deadline = time.monotonic() + 8
            while purpose not in self._codes:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise Blocked('NATIVE_OTP_NOT_RECEIVED')
                self.lock.wait(remaining)
            self.codes_consumed += 1
            return self._codes.pop(purpose)

    def clear(self):
        with self.lock:
            self._codes.clear()
            self.token = ''
            self.recipients.clear()
            self.allowed.clear()
            self.cleared = True


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(4)
        sink = self.server
        sink.inc('tcp_connections')

        def send(line):
            self.wfile.write(line + b'\r\n')
            self.wfile.flush()

        def read():
            value = self.rfile.readline(2049)
            if not value or len(value) > 2048 or not value.endswith(b'\r\n'):
                raise ValueError()
            return value[:-2]

        try:
            send(b'220 viksale-closed-test-smtp')
            if read() != b'EHLO viksale-test.invalid':
                raise ValueError()
            send(b'250 viksale-closed-test-smtp')
            auth = read()
            sink.inc('auth_attempts')
            if not auth.startswith(b'AUTH PLAIN '):
                raise ValueError()
            decoded = base64.b64decode(auth[11:], validate=True)
            expected_auth = b'\0qa74-mail\0' + sink.token.encode('ascii')
            if not hmac.compare_digest(decoded, expected_auth):
                send(b'535 authentication failed')
                return
            send(b'235 authenticated')
            command = read()
            sink.inc('mail_from_commands')
            if command != b'MAIL FROM:<no-reply@viksale-test.invalid>':
                raise ValueError()
            send(b'250 sender accepted')
            command = read()
            sink.inc('rcpt_commands')
            if not command.startswith(b'RCPT TO:<') or not command.endswith(b'>'):
                raise ValueError()
            recipient = command[9:-1].decode('ascii')
            if recipient not in sink.allowed:
                sink.inc('denied_recipients')
                send(b'550 recipient denied')
                return
            send(b'250 recipient accepted')
            if read() != b'DATA':
                raise ValueError()
            sink.inc('data_commands')
            send(b'354 send message')
            parts, size = [], 0
            while True:
                line = self.rfile.readline(2049)
                if not line or len(line) > 2048 or not line.endswith(b'\r\n'):
                    raise ValueError()
                if line == b'.\r\n':
                    break
                if line.startswith(b'..'):
                    line = line[1:]
                size += len(line)
                if size > 16384:
                    raise ValueError()
                parts.append(line)
            accepted = sink.accept_message(recipient, b''.join(parts))
            parts.clear()
            if not accepted:
                send(b'550 message denied')
                return
            send(b'250 stored in closed receiver memory')
            if read() != b'QUIT':
                raise ValueError()
            send(b'221 closing')
        except Exception:
            sink.inc('protocol_errors')
