"""One-process closed loopback SMTP sink; no spool, relay, forward or sender."""
import base64
import email.policy
import email.parser
import hashlib
import hmac
import socketserver
import threading


COUNTERS = ('tcp_connections', 'auth_attempts', 'mail_from_commands',
            'rcpt_commands', 'data_commands', 'accepted_messages',
            'denied_recipients', 'protocol_errors')


class Sink(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, token, expected, proof_key):
        self.lock = threading.Lock()
        self.counts = dict.fromkeys(COUNTERS, 0)
        self.receipts = []
        self.token, self.expected, self.proof_key = token, expected, proof_key
        self.allowed = {item['to'] for item in expected.values()}
        super().__init__(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.serve_forever,
                                       kwargs={'poll_interval': 0.02}, daemon=True)

    def inc(self, name):
        with self.lock:
            self.counts[name] += 1

    def snapshot(self):
        with self.lock:
            return {'counts': dict(self.counts), 'receipts': list(self.receipts),
                    'queue_backend_configured': False, 'spool_files_created': 0,
                    'relay_forwarding_or_fallback_implemented': False}

    def handle_error(self, request, client_address):
        # socketserver's default traceback could expose private processing state.
        self.inc('protocol_errors')

    def accept_message(self, envelope_to, raw):
        try:
            message = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw)
            names = ('From', 'To', 'Subject', 'Content-Type',
                     'Content-Transfer-Encoding', 'X-VikSale-Test-Purpose')
            if any(len(message.get_all(name, [])) != 1 for name in names):
                return False
            purpose = str(message['X-VikSale-Test-Purpose'])
            expected = self.expected.get(purpose)
            if expected is None:
                return False
            body = message.get_payload(decode=True)
            body_matches = isinstance(body, bytes) and hmac.compare_digest(
                hmac.digest(self.proof_key, body, 'sha256'),
                hmac.digest(self.proof_key, expected['canonical_body'].encode('utf-8'), 'sha256'))
            checks = {
                'envelope_recipient_matches': envelope_to == expected['to'],
                'header_recipient_matches': str(message['To']) == expected['to'],
                'synthetic_sender_matches': str(message['From']) == 'no-reply@viksale-test.invalid',
                'subject_utf8_matches': str(message['Subject']) == expected['subject'],
                'body_utf8_matches_private_expectation': body_matches,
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
                self.receipts.append({'purpose': purpose, 'received_complete_smtp_data': True,
                                      'private_message_checks': checks})
                self.counts['accepted_messages'] += 1
            return True
        except Exception:
            return False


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
            if not sink.accept_message(recipient, b''.join(parts)):
                send(b'550 message denied')
                return
            send(b'250 stored in closed receiver memory')
            if read() != b'QUIT':
                raise ValueError()
            send(b'221 closing')
        except Exception:
            sink.inc('protocol_errors')
        # Raw data, recipients, token and OTPs are never printed or written.
