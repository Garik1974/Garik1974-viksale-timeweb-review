"""QA743 native index attachment on a fresh local MySQL + concurrent PHP-CGI.

Extends the unchanged, archive-pinned runtime transport/cleanup implementation.
No SMTP listener, inherited environment, live configuration or network provider.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import socket
import ssl
import subprocess
import tempfile
import time

from native_runtime import NativeRuntime, RuntimeFailure, PHP_MODULES, _port

MODULES = ('PDO', 'pdo_mysql', 'mbstring', 'ctype', 'json', 'session', 'hash',
           'openssl', 'filter', 'fileinfo', 'iconv', 'sodium')
DISABLED = ('mail,mb_send_mail,fsockopen,pfsockopen,stream_socket_client,socket_connect,'
            'curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open')


class ShopRuntime(NativeRuntime):
    host = 'qa743-shop.example.test'
    origin = 'https://' + host
    shop_origin = origin

    def __init__(self, source_dir, manifest, routing):
        super().__init__(source_dir, manifest)
        self.routing = Path(routing)

    def _copy_source(self):
        entries = self.manifest['files']
        if len(entries) != 47:
            raise RuntimeFailure('SOURCE_MANIFEST_COUNT')
        names = set()
        for item in entries:
            rel = item['path']
            if (not re.fullmatch(r'public_html/[A-Za-z0-9_./-]+', rel)
                    or any(p in ('', '.', '..') for p in rel.split('/')) or rel in names):
                raise RuntimeFailure('SOURCE_MANIFEST_PATH')
            names.add(rel)
            source = self.source_dir / rel
            data = source.read_bytes()
            if (source.is_symlink() or not source.resolve().is_relative_to(self.source_dir)
                    or len(data) != item['bytes'] or hashlib.sha256(data).hexdigest() != item['sha256']):
                raise RuntimeFailure('SOURCE_PIN_MISMATCH')
            if rel == 'public_html/__viksale_dispatch.php':
                continue  # QA73's direct-handler adapter never enters this webroot.
            target = self.app_root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(0o644)
        if not {'public_html/index.php', 'public_html/bootstrap.php'} <= names:
            raise RuntimeFailure('NATIVE_INDEX_MISSING')
        self._source_paths = sorted(names - {'public_html/__viksale_dispatch.php'})

    def __enter__(self):
        if os.name != 'posix' or not Path('/proc').is_dir() or os.geteuid() != 0:
            raise RuntimeFailure('DISPOSABLE_LINUX_ROOT_REQUIRED')
        owned_text = os.environ.get('QA7417_OWNED_ROOT', '')
        owned = Path(owned_text)
        if (not owned.is_absolute() or owned.is_symlink() or not owned.is_dir()
                or owned.resolve() != owned or owned.name != 'runtime'
                or not re.fullmatch(r'qa743-shop-qa7417-owned-[A-Za-z0-9_-]+', owned.parent.name)
                or owned.parent.parent != Path('/tmp') or owned.parent.is_symlink()
                or owned.stat().st_uid != os.geteuid() or owned.stat().st_mode & 0o777 != 0o700):
            raise RuntimeFailure('QA7417_OWNED_RUNTIME_ROOT_REQUIRED')
        self.private_dir = Path(tempfile.mkdtemp(prefix='qa7417-runtime-', dir=owned)).resolve()
        self.private_dir.chmod(0o700)
        self.app_root = self.private_dir / 'app'
        self.app_root.mkdir(mode=0o700)
        (self.private_dir / 'tmp').mkdir(mode=0o700)
        try:
            self.phase = 'SOURCE_PINS'
            self._copy_source()
            self.phase = 'PHP_CAPABILITIES'
            self.php_flags = ['-n', '-d', 'display_errors=0', '-d', 'log_errors=1',
                              '-d', 'error_log=' + str(self.private_dir / 'php.log'),
                              '-d', 'allow_url_fopen=0', '-d', 'allow_url_include=0',
                              '-d', 'sendmail_path=/bin/false', '-d', 'disable_functions=' + DISABLED]
            for module in PHP_MODULES:
                self.php_flags += ['-d', 'extension=' + module]
            code = ('echo json_encode(["version"=>PHP_VERSION,"sapi"=>PHP_SAPI,"required"=>'
                    "array_map('extension_loaded'," + json.dumps(list(MODULES)) + '),'
                    '"sodium_secretbox"=>function_exists("sodium_crypto_secretbox")]);')
            caps = json.loads(self._run([self.php_cli, *self.php_flags, '-r', code]).stdout)
            if (not re.fullmatch(r'8\.3\.\d+', caps.get('version', '')) or caps.get('sapi') != 'cli'
                    or caps.get('required') != [True] * len(MODULES) or caps.get('sodium_secretbox') is not True):
                raise RuntimeFailure('PHP_CAPABILITIES_MISMATCH')
            self.php_version = caps['version']
            self.cli_profile = {'version': caps['version'], 'sapi': caps['sapi'],
                                'extensions': dict(zip(MODULES, caps['required'], strict=True)),
                                'sodium_secretbox': True, 'host_ini_loaded': False}
            self.php_cli_args = [self.php_cli, *self.php_flags]
            self.phase = 'SOURCE_AND_OBSERVER_PHP_LINT'
            self.php_linted_files = 0
            for rel in self._source_paths:
                if rel.endswith('.php'):
                    self._run(self.php_cli_args + ['-l', str(self.app_root / rel)], timeout=15)
                    self.php_linted_files += 1
            self._run(self.php_cli_args + ['-l', str(self.routing / 'native-observer.php')], timeout=15)
            self.phase = 'FRESH_MYSQL_INITIALIZE'
            data = self.private_dir / 'data'; data.mkdir(mode=0o700)
            self.mysql_port = _port()
            self.mysql_socket = str(self.private_dir / 'mysql.sock')
            self._root_cnf = self.private_dir / 'admin.cnf'
            self._root_cnf.write_text('[client]\nprotocol=SOCKET\nuser=root\nsocket=' + self.mysql_socket + '\n')
            self._root_cnf.chmod(0o600)
            self._run(['/usr/sbin/mysqld', '--no-defaults', '--initialize-insecure', '--user=root',
                       '--datadir=' + str(data), '--log-error=' + str(self.private_dir / 'mysql-init.log'),
                       '--innodb-use-native-aio=OFF'], timeout=90)
            self.phase = 'FRESH_MYSQL_START'
            argv = ['/usr/sbin/mysqld', '--no-defaults', '--user=root', '--datadir=' + str(data),
                    '--bind-address=127.0.0.1', '--port=' + str(self.mysql_port), '--socket=' + self.mysql_socket,
                    '--mysqlx=OFF', '--skip-log-bin', '--skip-name-resolve', '--event-scheduler=OFF',
                    '--default-time-zone=+00:00', '--local-infile=0', '--secure-file-priv=NULL',
                    '--innodb-use-native-aio=OFF', '--tmpdir=' + str(self.private_dir / 'tmp'),
                    '--log-error=' + str(self.private_dir / 'mysql.log'), '--pid-file=' + str(self.private_dir / 'mysql.pid')]
            self._db = subprocess.Popen(argv, cwd=self.private_dir, env=self._env(),
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                if self._db.poll() is not None:
                    raise RuntimeFailure('FRESH_MYSQL_EXITED')
                try:
                    if self.admin('SELECT 1') == '1': break
                except RuntimeFailure:
                    pass
                time.sleep(0.15)
            else:
                raise RuntimeFailure('FRESH_MYSQL_START_TIMEOUT')
            password = secrets.token_hex(32)
            self.admin("ALTER USER 'root'@'localhost' IDENTIFIED BY '" + password + "'")
            self._root_cnf.write_text('[client]\nprotocol=SOCKET\nuser=root\nsocket=' + self.mysql_socket
                                      + '\npassword=' + password + '\n')
            self._root_cnf.chmod(0o600)
            del password
            self.mysql_version = self.admin('SELECT VERSION()')
            if not re.fullmatch(r'8\.0\.\d+[-+.A-Za-z0-9]*', self.mysql_version):
                raise RuntimeFailure('MYSQL_8_0_REQUIRED')
            self.phase = 'RUNTIME_READY_FOR_FIXTURE'
            return self
        except RuntimeFailure:
            self.close(); raise
        except Exception:
            self.close(); raise RuntimeFailure('RUNTIME_PREPARATION_FAILED') from None

    def safe_versions(self):
        return {'profile': 'FRESH_WSL1_SYNTHETIC_SHOP', 'php_cli': self.cli_profile,
                'php_cgi': 'PENDING_HTTP_MEASUREMENT', 'mysql': self.mysql_version,
                'mysql_datadir': 'FRESH_EMPTY', 'mysql_native_aio': False,
                'php_linted_original_files': self.php_linted_files, 'smtp_listener_started': False,
                'tls_verification': True, 'connections': 'LOOPBACK_ONLY',
                'external_php_network_functions_disabled': True, 'real_provider_configuration': False}

    def start_site(self):
        if self._server is not None:
            raise RuntimeFailure('SITE_ALREADY_STARTED')
        self.phase = 'NATIVE_ROUTE_OBSERVER_SETUP'
        observer = self.private_dir / 'native-observer.php'
        shutil.copyfile(self.routing / 'native-observer.php', observer); observer.chmod(0o600)
        self.trace_path = self.private_dir / 'request-trace.jsonl'
        self.trace_path.write_bytes(b''); self.trace_path.chmod(0o600)
        observer_cfg = {'webroot': str(self.app_root / 'public_html'), 'trace': str(self.trace_path),
                        'pins': {row['path']: row['sha256'] for row in self.manifest['files']
                                 if row['path'] != 'public_html/__viksale_dispatch.php'}}
        cfg = self.private_dir / 'observer.json'
        cfg.write_text(json.dumps(observer_cfg)); cfg.chmod(0o600)
        self.php_flags += ['-d', 'auto_prepend_file=' + str(observer)]
        self.phase = 'PRIVATE_TLS_CERTIFICATE'
        self._crt, key = self.private_dir / 'tls.crt', self.private_dir / 'tls.key'
        self._run(['/usr/bin/openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-sha256', '-nodes',
                   '-days', '1', '-subj', '/CN=' + self.host, '-addext', 'subjectAltName=DNS:' + self.host,
                   '-out', str(self._crt), '-keyout', str(key)], timeout=20)
        key.chmod(0o600)
        wrapper = self.private_dir / 'php-cgi-wrapper'
        wrapper.write_text('#!/bin/sh\nexec ' + shlex.join([self.php_cgi, *self.php_flags,
                                                          '-d', 'cgi.force_redirect=0']) + '\n')
        wrapper.chmod(0o700)
        self.tls_port = _port()
        replacements = {'@WEBROOT@': str(self.app_root / 'public_html'), '@PORT@': str(self.tls_port),
                        '@PRIVATE@': str(self.private_dir), '@WRAPPER@': str(wrapper)}
        text = (self.routing / 'lighttpd.conf.in').read_text()
        for marker, value in replacements.items(): text = text.replace(marker, value)
        if '@' in text or not re.fullmatch(r'/tmp/qa743-shop-[a-zA-Z0-9_-]+', str(self.private_dir)):
            raise RuntimeFailure('LIGHTTPD_TEMPLATE_SHAPE')
        config = self.private_dir / 'lighttpd.conf'
        config.write_text(text); config.chmod(0o600)
        self._tls_context = ssl.create_default_context(cafile=str(self._crt))
        self.phase = 'CGI_TLS_START'
        self._run(['/usr/sbin/lighttpd', '-tt', '-f', config], timeout=10)
        self._server = subprocess.Popen(['/usr/sbin/lighttpd', '-D', '-f', str(config)],
                                        cwd=self.private_dir, env=self._env(), stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, start_new_session=True)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self._server.poll() is not None: raise RuntimeFailure('CGI_TLS_EXITED')
            try:
                with socket.create_connection(('127.0.0.1', self.tls_port), timeout=1) as raw:
                    with self._tls_context.wrap_socket(raw, server_hostname=self.host):
                        self.phase = 'CGI_TLS_READY'; return
            except OSError:
                time.sleep(0.1)
        raise RuntimeFailure('CGI_TLS_START_TIMEOUT')
