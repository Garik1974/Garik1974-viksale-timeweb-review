"""Disposable Linux CGI/MySQL/TLS/SMTP runtime for QA63 synthetic HTTP tests.

No application/config/records are obtained from Timeweb. Source input is a
reviewed, pinned, narrow bundle. Every process receives an explicit environment.
All generated keys, credentials, data, sessions and logs live outside the inbox
workspace and are removed with this context. This module prints nothing.
"""
import email.policy
from email.parser import BytesParser
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import signal
import socket
import socketserver
import ssl
import subprocess
import tempfile
import threading
import time


RECIPIENTS = (
    "qa31-author@board.example.test",
    "qa50-second@board.example.test",
    "qa50-empty@board.example.test",
)
PHP_CLI = "/usr/bin/php8.3"
PHP_CGI = "/usr/bin/php-cgi8.3"
# Official Ubuntu modules, loaded explicitly: no host php.ini or scanned ini dir.
PHP_MODULES = ("pdo", "mysqlnd", "pdo_mysql", "mbstring", "ctype", "fileinfo", "iconv")
HOST = "qa63-board.example.test"
ORIGIN = "https://" + HOST
SHOP_ORIGIN = "https://qa63-shop.example.test"


class RuntimeFailure(Exception):
    """Its fixed label may be reported; never add child output or SQL here."""


def _port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _stop(process):
    if process is None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)
    # CGI children share the deliberately created, owned process group.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class OTPInbox:
    """Retain only the synthetic recipient's current six-digit code in RAM."""
    def __init__(self):
        self._codes = {}
        self._condition = threading.Condition()
        self.accepted = 0
        self.rejected = 0

    def put(self, recipient, message):
        if recipient not in RECIPIENTS or len(message) > 65536:
            self.rejected += 1
            return False
        try:
            parsed = BytesParser(policy=email.policy.default).parsebytes(message)
            body = parsed.get_body(preferencelist=("plain", "html"))
            text = (body or parsed).get_content()
            if not isinstance(text, str):
                return False
            codes = set(re.findall(r"(?<!\d)\d{6}(?!\d)", text))
            if len(codes) != 1:
                return False
            code = codes.pop()
        except Exception:
            self.rejected += 1
            return False
        with self._condition:
            self._codes[recipient] = code
            self.accepted += 1
            self._condition.notify_all()
        return True

    def take(self, address, timeout=10):
        if address not in RECIPIENTS:
            raise RuntimeFailure("SMTP_RECIPIENT_OUTSIDE_FIXTURE")
        deadline = time.monotonic() + min(float(timeout), 10)
        with self._condition:
            while address not in self._codes:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeFailure("SMTP_OTP_NOT_RECEIVED")
                self._condition.wait(remaining)
            return self._codes.pop(address)

    def clear(self):
        with self._condition:
            self._codes.clear()


class _SMTPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(8)
        recipient = None
        self.wfile.write(b"220 qa63-loopback SMTP\r\n")
        for _ in range(60):
            line = self.rfile.readline(2049)
            if not line or len(line) > 2048:
                return
            upper = line.upper()
            if upper.startswith((b"EHLO ", b"HELO ")):
                self.wfile.write(b"250 qa63-loopback\r\n")
            elif upper.startswith(b"MAIL FROM:"):
                recipient = None
                self.wfile.write(b"250 OK\r\n")
            elif upper.startswith(b"RCPT TO:"):
                match = re.fullmatch(br"RCPT TO:\s*<([^<>\r\n]+)>\r?\n", line, re.I)
                address = match.group(1).decode("ascii", "ignore") if match else ""
                if recipient is None and address in RECIPIENTS:
                    recipient = address
                    self.wfile.write(b"250 OK\r\n")
                else:
                    self.server.inbox.rejected += 1
                    self.wfile.write(b"550 Only one fixture recipient\r\n")
            elif upper.strip() == b"DATA":
                if recipient is None:
                    self.wfile.write(b"503 RCPT required\r\n")
                    continue
                self.wfile.write(b"354 End with dot\r\n")
                chunks, size = [], 0
                for _ in range(2048):
                    chunk = self.rfile.readline(4097)
                    if chunk in (b".\r\n", b".\n"):
                        break
                    if not chunk or len(chunk) > 4096:
                        return
                    if chunk.startswith(b".."):
                        chunk = chunk[1:]
                    size += len(chunk)
                    if size > 65536:
                        return
                    chunks.append(chunk)
                else:
                    return
                ok = self.server.inbox.put(recipient, b"".join(chunks))
                chunks.clear()
                recipient = None
                self.wfile.write(b"250 Accepted\r\n" if ok else b"550 Invalid fixture message\r\n")
            elif upper.strip() == b"RSET":
                recipient = None
                self.wfile.write(b"250 Reset\r\n")
            elif upper.strip() == b"QUIT":
                self.wfile.write(b"221 Bye\r\n")
                return
            elif upper.strip() == b"NOOP":
                self.wfile.write(b"250 OK\r\n")
            else:
                self.wfile.write(b"502 Unsupported\r\n")


class _SMTPServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = False

    def handle_error(self, request, client_address):
        # socketserver's default handler prints traceback + request information.
        self.inbox.rejected += 1


class _LoopbackHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        # Connect only to loopback; certificate validation and SNI use host.
        raw = socket.create_connection(("127.0.0.1", self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


class NativeRuntime:
    host = HOST
    origin = ORIGIN
    shop_origin = SHOP_ORIGIN
    recipients = RECIPIENTS

    def __init__(self, source_dir, manifest):
        self.source_dir = Path(source_dir).resolve()
        self.manifest = manifest
        self.private_dir = None
        self._db = None
        self._server = None
        self._smtp = None
        self._smtp_thread = None
        self.inbox = OTPInbox()
        self.php_cli = PHP_CLI
        self.php_cgi = PHP_CGI
        self.mysql_cli = "/usr/bin/mysql"
        self.phase = "INITIALIZE"
        self.cleanup_ok = False
        self.cleanup_report = {"attempted": False, "processes_stopped": False,
                               "private_tree_removed": False, "otp_ram_cleared": False}

    def _env(self, extra=None):
        env = {
            "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
            "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "HOME": str(self.private_dir), "TMPDIR": str(self.private_dir / "tmp"),
        }
        if extra:
            if set(extra) - {"QA63_FIXTURE_APP_ROOT"}:
                raise RuntimeFailure("CHILD_ENV_KEY_NOT_ALLOWLISTED")
            if "QA63_FIXTURE_APP_ROOT" in extra and str(extra["QA63_FIXTURE_APP_ROOT"]) != str(self.app_root):
                raise RuntimeFailure("CHILD_ENV_APP_ROOT_MISMATCH")
            env.update({key: str(value) for key, value in extra.items()})
        return env

    def _run(self, argv, *, data=None, timeout=30, extra_env=None, check=True):
        try:
            result = subprocess.run(
                [str(x) for x in argv], input=data, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=self._env(extra_env),
                cwd=self.private_dir, timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeFailure("PRIVATE_CHILD_TIMEOUT") from None
        except OSError:
            raise RuntimeFailure("PRIVATE_CHILD_START_FAILED") from None
        if len(result.stdout) > 2 * 1024 * 1024 or len(result.stderr) > 2 * 1024 * 1024:
            raise RuntimeFailure("PRIVATE_CHILD_OUTPUT_LIMIT")
        if check and result.returncode:
            raise RuntimeFailure("PRIVATE_CHILD_NONZERO")
        return result

    def _copy_source(self):
        raw = self.manifest
        if isinstance(raw, (str, Path)):
            raw = json.loads(Path(raw).read_text(encoding="utf-8"))
        entries = raw.get("files") if isinstance(raw, dict) else raw
        if not isinstance(entries, list) or not entries or len(entries) > 256:
            raise RuntimeFailure("SOURCE_MANIFEST_SHAPE")
        names = set()
        for entry in entries:
            if not isinstance(entry, dict):
                raise RuntimeFailure("SOURCE_MANIFEST_ENTRY")
            relative = entry.get("path")
            digest = entry.get("sha256")
            if (not isinstance(relative, str) or not re.fullmatch(r"(?:public_html|private)/[A-Za-z0-9_./-]+", relative)
                    or any(p in ("", ".", "..") for p in relative.split("/"))
                    or relative in names or not isinstance(digest, str)
                    or not re.fullmatch(r"[a-f0-9]{64}", digest)):
                raise RuntimeFailure("SOURCE_MANIFEST_PATH")
            names.add(relative)
            origin = self.source_dir / relative
            if origin.is_symlink() or not origin.is_file() or not origin.resolve().is_relative_to(self.source_dir):
                raise RuntimeFailure("SOURCE_FILE_NOT_REGULAR")
            content = origin.read_bytes()
            if len(content) > 2 * 1024 * 1024 or hashlib.sha256(content).hexdigest() != digest:
                raise RuntimeFailure("SOURCE_SHA256_MISMATCH")
            declared_size = entry.get("size")
            if declared_size is not None and declared_size != len(content):
                raise RuntimeFailure("SOURCE_SIZE_MISMATCH")
            target = self.app_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            target.chmod(0o644)
        if "public_html/__viksale_dispatch.php" not in names:
            raise RuntimeFailure("NATIVE_FRONT_CONTROLLER_MISSING")
        self._source_paths = sorted(names)

    def __enter__(self):
        if os.name != "posix" or not Path("/proc").is_dir():
            raise RuntimeFailure("LINUX_RUNTIME_REQUIRED")
        self.private_dir = Path(tempfile.mkdtemp(prefix="qa63-native-", dir="/tmp")).resolve()
        self.private_dir.chmod(0o700)
        self.app_root = self.private_dir / "app"
        self.app_root.mkdir(mode=0o700)
        (self.private_dir / "tmp").mkdir(mode=0o700)
        try:
            self.phase = "SOURCE_PINS"
            self._copy_source()
            self.phase = "PHP_CAPABILITIES"
            self.php_flags = ["-n", "-d", "display_errors=0", "-d", "log_errors=1",
                              "-d", "error_log=" + str(self.private_dir / "php.log")]
            for module in PHP_MODULES:
                self.php_flags += ["-d", "extension=" + module]
            php_info = self._run([
                self.php_cli, *self.php_flags, "-r",
                "echo json_encode(['version'=>PHP_VERSION,'sapi'=>PHP_SAPI,'required'=>"
                "array_map('extension_loaded',['PDO','pdo_mysql','mbstring','ctype','json','session','hash','openssl','filter','fileinfo'])]);",
            ]).stdout
            caps = json.loads(php_info)
            if (not re.fullmatch(r"8\.3\.\d+", caps.get("version", ""))
                    or caps.get("sapi") != "cli" or caps.get("required") != [True] * 10):
                raise RuntimeFailure("PHP_CAPABILITIES_MISMATCH")
            self.php_version = caps["version"]
            self.php_cli_args = [self.php_cli, *self.php_flags]
            self.phase = "SOURCE_PHP83_LINT"
            self.php_linted_files = 0
            for relative in self._source_paths:
                if relative.endswith(".php"):
                    self._run(self.php_cli_args + ["-l", str(self.app_root / relative)], timeout=15)
                    self.php_linted_files += 1
            self.phase = "FRESH_MYSQL_INITIALIZE"
            data = self.private_dir / "data"
            data.mkdir(mode=0o700)
            self.mysql_port = _port()
            while self.mysql_port == 13316:
                self.mysql_port = _port()
            self.mysql_socket = str(self.private_dir / "mysql.sock")
            self._root_cnf = self.private_dir / "admin.cnf"
            self._root_cnf.write_text("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket + "\n", encoding="utf-8")
            self._root_cnf.chmod(0o600)
            self._run([
                "/usr/sbin/mysqld", "--no-defaults", "--initialize-insecure", "--user=root",
                "--datadir=" + str(data), "--log-error=" + str(self.private_dir / "mysql-init.log"),
                "--innodb-use-native-aio=OFF",
            ], timeout=90)
            self.phase = "FRESH_MYSQL_START"
            args = [
                "/usr/sbin/mysqld", "--no-defaults", "--user=root", "--datadir=" + str(data),
                "--bind-address=127.0.0.1", "--port=" + str(self.mysql_port),
                "--socket=" + self.mysql_socket, "--mysqlx=OFF", "--skip-log-bin",
                "--skip-name-resolve", "--event-scheduler=OFF", "--default-time-zone=+00:00",
                "--local-infile=0", "--secure-file-priv=NULL", "--innodb-use-native-aio=OFF",
                "--tmpdir=" + str(self.private_dir / "tmp"),
                "--log-error=" + str(self.private_dir / "mysql.log"),
                "--pid-file=" + str(self.private_dir / "mysql.pid"),
            ]
            self._db = subprocess.Popen(args, cwd=self.private_dir, env=self._env(),
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        start_new_session=True)
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                if self._db.poll() is not None:
                    raise RuntimeFailure("FRESH_MYSQL_EXITED")
                try:
                    if self.admin("SELECT 1") == "1":
                        break
                except RuntimeFailure:
                    pass
                time.sleep(0.15)
            else:
                raise RuntimeFailure("FRESH_MYSQL_START_TIMEOUT")
            root_password = secrets.token_hex(32)
            self.admin("ALTER USER 'root'@'localhost' IDENTIFIED BY '" + root_password + "'")
            self._root_cnf.write_text("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket
                                      + "\npassword=" + root_password + "\n", encoding="utf-8")
            self._root_cnf.chmod(0o600)
            del root_password
            self.mysql_version = self.admin("SELECT VERSION()")
            if (not re.fullmatch(r"8\.[0-9]+\.[0-9]+[-+.A-Za-z0-9]*", self.mysql_version)
                    or "mariadb" in self.mysql_version.lower()):
                raise RuntimeFailure("MYSQL_8_REQUIRED")
            self.phase = "LOCAL_SMTP_START"
            self._smtp = _SMTPServer(("127.0.0.1", 0), _SMTPHandler)
            self._smtp.inbox = self.inbox
            self.smtp_port = self._smtp.server_address[1]
            self._smtp_thread = threading.Thread(target=self._smtp.serve_forever, daemon=True)
            self._smtp_thread.start()
            self.phase = "RUNTIME_READY_FOR_FIXTURE"
            return self
        except RuntimeFailure:
            self.close()
            raise
        except Exception:
            self.close()
            raise RuntimeFailure("RUNTIME_PREPARATION_FAILED") from None

    def admin(self, sql, database=None):
        if not isinstance(sql, str) or len(sql.encode("utf-8")) > 2 * 1024 * 1024:
            raise RuntimeFailure("PRIVATE_SQL_INPUT_LIMIT")
        args = [self.mysql_cli, "--defaults-file=" + str(self._root_cnf),
                "--batch", "--skip-column-names", "--connect-timeout=3"]
        if database is not None:
            if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", database):
                raise RuntimeFailure("FIXTURE_DATABASE_NAME_INVALID")
            args.append(database)
        result = self._run(args, data=sql.encode("utf-8"), timeout=30)
        return result.stdout.decode("utf-8", "strict").strip()

    def run_php(self, script_path, extra_env=None, stdin=None):
        script = Path(script_path).resolve()
        if script.suffix != ".php" or not script.is_file():
            raise RuntimeFailure("PHP_HELPER_PATH_INVALID")
        if stdin is not None and not isinstance(stdin, bytes):
            raise RuntimeFailure("PHP_STDIN_MUST_BE_BYTES")
        return self._run(self.php_cli_args + [str(script)], data=stdin,
                         extra_env=extra_env, timeout=20).stdout

    def safe_versions(self):
        return {"php": self.php_version, "mysql": self.mysql_version,
                "cgi_binary": "UBUNTU_PHP_8_3_CGI", "tls_verification": True,
                "php_linted_files": self.php_linted_files,
                "matches_timeweb_php_version": False, "timeweb_php_observed": "8.4.28",
                "connections": "LOOPBACK_ONLY", "mysql_datadir": "FRESH_EMPTY",
                "mysql_native_aio": False, "profile": "WSL1_SYNTHETIC"}

    def start_site(self):
        if self._server is not None:
            raise RuntimeFailure("SITE_ALREADY_STARTED")
        self.phase = "PRIVATE_TLS_CERTIFICATE"
        self._crt, key = self.private_dir / "tls.crt", self.private_dir / "tls.key"
        self._run([
            "/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-sha256",
            "-nodes", "-days", "1", "-subj", "/CN=" + self.host,
            "-addext", "subjectAltName=DNS:" + self.host,
            "-out", str(self._crt), "-keyout", str(key),
        ], timeout=20)
        key.chmod(0o600)
        wrapper = self.private_dir / "php-cgi-wrapper"
        args = [self.php_cgi, *self.php_flags, "-d", "cgi.force_redirect=0"]
        wrapper.write_text("#!/bin/sh\nexec " + shlex.join(args) + "\n", encoding="utf-8")
        wrapper.chmod(0o700)
        self.tls_port = _port()
        config = self.private_dir / "lighttpd.conf"
        # Paths are generated solely by mkdtemp; no config/application values.
        config.write_text(
            'server.modules=( "mod_openssl", "mod_rewrite", "mod_cgi" )\n'
            'server.document-root="' + str(self.app_root / "public_html") + '"\n'
            'server.bind="127.0.0.1"\nserver.port=' + str(self.tls_port) + '\n'
            'server.errorlog="' + str(self.private_dir / "web.log") + '"\n'
            'server.pid-file="' + str(self.private_dir / "web.pid") + '"\n'
            'ssl.engine="enable"\nssl.pemfile="' + str(self._crt) + '"\n'
            'ssl.privkey="' + str(key) + '"\n'
            'cgi.assign=( ".php" => "' + str(wrapper) + '" )\n'
            'url.rewrite-once=( "^/[^?]*(\\\\?.*)?$" => "/__viksale_dispatch.php$1" )\n',
            encoding="utf-8",
        )
        self._tls_context = ssl.create_default_context(cafile=str(self._crt))
        self.phase = "CGI_TLS_START"
        self._run(["/usr/sbin/lighttpd", "-tt", "-f", config], timeout=10)
        self._server = subprocess.Popen(
            ["/usr/sbin/lighttpd", "-D", "-f", str(config)],
            cwd=self.private_dir, env=self._env(), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self._server.poll() is not None:
                raise RuntimeFailure("CGI_TLS_EXITED")
            try:
                # Socket/TLS readiness only; no application request before harness.
                with socket.create_connection(("127.0.0.1", self.tls_port), timeout=1) as raw:
                    with self._tls_context.wrap_socket(raw, server_hostname=self.host):
                        self.phase = "CGI_TLS_READY"
                        return
            except OSError:
                time.sleep(0.1)
        raise RuntimeFailure("CGI_TLS_START_TIMEOUT")

    def exchange(self, method, path, headers=None, data=None):
        if method not in ("GET", "HEAD", "POST") or not isinstance(path, str) or not path.startswith("/"):
            raise RuntimeFailure("HTTP_REQUEST_SHAPE_INVALID")
        if path.startswith("//") or any(c in path for c in ("\r", "\n", "\x00", "#")):
            raise RuntimeFailure("HTTP_PATH_MUST_BE_ORIGIN_RELATIVE")
        if data is not None and (not isinstance(data, bytes) or len(data) > 65536):
            raise RuntimeFailure("HTTP_BODY_LIMIT")
        supplied = headers or {}
        if not isinstance(supplied, dict) or any(str(k).lower() in ("host", "connection", "proxy-authorization") for k in supplied):
            raise RuntimeFailure("HTTP_HOST_OVERRIDE_FORBIDDEN")
        connection = _LoopbackHTTPSConnection(self.host, self.tls_port,
                                               context=self._tls_context, timeout=10)
        try:
            connection.request(method, path, body=data,
                               headers={"Host": self.host, "Connection": "close", **supplied})
            response = connection.getresponse()
            body = response.read(2 * 1024 * 1024 + 1)
            if len(body) > 2 * 1024 * 1024:
                raise RuntimeFailure("HTTP_RESPONSE_LIMIT")
            return response.status, response.getheaders(), body
        except RuntimeFailure:
            raise
        except Exception:
            raise RuntimeFailure("LOOPBACK_HTTPS_FAILED") from None
        finally:
            connection.close()

    def close(self):
        clean = True
        processes_stopped = True
        tree_removed = self.private_dir is None
        for process in (self._server, self._db):
            try:
                _stop(process)
            except Exception:
                clean = False
                processes_stopped = False
        if self._smtp is not None:
            try:
                self._smtp.shutdown()
                self._smtp.server_close()
                if self._smtp_thread is not None:
                    self._smtp_thread.join(timeout=3)
            except Exception:
                clean = False
                processes_stopped = False
        self.inbox.clear()
        if self.private_dir is not None:
            try:
                shutil.rmtree(self.private_dir)
                tree_removed = True
            except Exception:
                clean = False
        self.cleanup_ok = clean
        self.cleanup_report = {"attempted": True, "processes_stopped": processes_stopped,
                               "private_tree_removed": tree_removed, "otp_ram_cleared": True}

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
