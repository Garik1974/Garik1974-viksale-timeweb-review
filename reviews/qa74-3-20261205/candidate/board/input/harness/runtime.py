"""Fresh private CGI/MySQL/TLS process orchestration; no old scenario imports."""
import importlib.util,json,os,re,secrets,shlex,socket,ssl,subprocess,tempfile,time
from pathlib import Path
from common import Blocked,need,pin,safe_relative,write_private,digest,PACKAGES

def load_runtime(root):
    path=root/'runtime/native_runtime.py'
    need(digest(path.read_bytes())=='e7cc2d252c699f13ac432beb4a324184a20c058a8a5a750184ad1dc92cfcee80','RUNTIME_SOURCE_PIN')
    spec=importlib.util.spec_from_file_location('qa743_pinned_native_runtime',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def runtime_type(native):
    class Runtime(native.NativeRuntime):
        host='viksale-review-cc131013.tw1.ru'
        origin='https://'+host
        shop_origin='https://qa743-shop.example.test'

        def __init__(self,source_dir,manifest):
            super().__init__(source_dir,manifest)
            self.last_child_failure=None

        def _copy_source(self):
            for entry in self.manifest["app"]:
                path = safe_relative(entry["path"])
                need(path.parts[0] in ("private", "public_html"), "BOARD_APP_SCOPE")
                body = pin(self.source_dir, entry)
                target = self.app_root.joinpath(*path.parts)
                write_private(target, body)
                if path.parts[0] == "public_html":
                    target.chmod(0o644)
            self._source_paths = []  # prior QA72/QA73 source lint is inherited.
            self.app_source_files = len(self.manifest["app"])

        def _run(self, argv, **kwargs):
            check = kwargs.pop("check", True)
            result = super()._run(argv, check=False, **kwargs)
            if check and result.returncode:
                self.last_child_failure = {"binary": Path(str(argv[0])).name, "exit_code": result.returncode}
                match = re.search(rb"ERROR ([0-9]{3,5}) \(([A-Z0-9]{5})\)", result.stderr)
                if match:
                    self.last_child_failure.update(mysql_error=int(match[1]), sqlstate=match[2].decode("ascii"))
                    missing = re.search(rb"Field '([A-Za-z_][A-Za-z0-9_]{0,63})' doesn't have a default value", result.stderr)
                    if int(match[1]) == 1364 and missing:
                        self.last_child_failure["missing_required_column"] = missing[1].decode("ascii")
                raise native.RuntimeFailure("PRIVATE_CHILD_NONZERO")
            if check:
                self.last_child_failure = None
            return result

        def __enter__(self):
            # Same pinned runtime process/HTTP implementation, with a narrow
            # fresh-MySQL setup. The previous SMTP listener is never started.
            self.private_dir = Path(tempfile.mkdtemp(prefix="qa743-board-", dir="/tmp")).resolve()
            self.private_dir.chmod(0o700)
            self.app_root = self.private_dir / "app"
            self.app_root.mkdir(mode=0o700)
            (self.private_dir / "tmp").mkdir(mode=0o700)
            try:
                self.phase = "SOURCE_RESTORE"
                self._copy_source()
                self.php_flags = ["-n", "-d", "display_errors=0", "-d", "log_errors=0",
                                  "-d", "error_log=/dev/null"]
                for module in (*native.PHP_MODULES, "gd"):
                    self.php_flags += ["-d", "extension=" + module]
                self.php_flags += ["-d", "allow_url_fopen=0", "-d", "allow_url_include=0",
                                   "-d", "sendmail_path=/bin/false", "-d", "disable_functions=mail,mb_send_mail,fsockopen,pfsockopen,socket_connect,curl_exec,curl_multi_exec,exec,passthru,shell_exec,system,popen,proc_open"]
                self.php_cli_args = [self.php_cli, *self.php_flags]
                self.phase = "PHP_CAPABILITIES"
                raw = self._run(self.php_cli_args + ["-r", "echo json_encode(['version'=>PHP_VERSION,'sapi'=>PHP_SAPI,'required'=>array_map('extension_loaded',['PDO','pdo_mysql','mbstring','ctype','json','session','hash','openssl','filter','fileinfo','gd']),'webp'=>(bool)(imagetypes() & IMG_WEBP)]);"]).stdout
                caps = json.loads(raw)
                need(re.fullmatch(r"8\.3\.\d+", caps.get("version", "")) and caps.get("sapi") == "cli"
                     and caps.get("required") == [True] * 11 and caps.get("webp") is True, "PHP_CAPABILITIES")
                self.php_version = caps["version"]
                self.php_linted_files = 0
                self.phase = "FRESH_MYSQL_INITIALIZE"
                data = self.private_dir / "data"
                data.mkdir(mode=0o700)
                self.mysql_port = native._port()
                while self.mysql_port == 13316:
                    self.mysql_port = native._port()
                self.mysql_socket = str(self.private_dir / "mysql.sock")
                self._root_cnf = self.private_dir / "admin.cnf"
                write_private(self._root_cnf, ("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket + "\n").encode())
                self._run(["/usr/sbin/mysqld", "--no-defaults", "--initialize-insecure", "--user=root",
                           "--datadir=" + str(data), "--log-error=" + str(self.private_dir / "mysql-init.log"),
                           "--innodb-use-native-aio=OFF"], timeout=90)
                self.phase = "FRESH_MYSQL_START"
                args = ["/usr/sbin/mysqld", "--no-defaults", "--user=root", "--datadir=" + str(data),
                        "--bind-address=127.0.0.1", "--port=" + str(self.mysql_port), "--socket=" + self.mysql_socket,
                        "--mysqlx=OFF", "--skip-log-bin", "--skip-name-resolve", "--event-scheduler=OFF",
                        "--default-time-zone=+00:00", "--local-infile=0", "--secure-file-priv=NULL",
                        "--innodb-use-native-aio=OFF", "--tmpdir=" + str(self.private_dir / "tmp"),
                        "--log-error=" + str(self.private_dir / "mysql.log"), "--pid-file=" + str(self.private_dir / "mysql.pid")]
                self._db = subprocess.Popen(args, cwd=self.private_dir, env=self._env(),
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                deadline = time.monotonic() + 40
                while time.monotonic() < deadline:
                    need(self._db.poll() is None, "FRESH_MYSQL_EXITED")
                    try:
                        if self.admin("SELECT 1;") == "1":
                            break
                    except native.RuntimeFailure:
                        pass
                    time.sleep(0.15)
                else:
                    raise Blocked("FRESH_MYSQL_START_TIMEOUT")
                password = secrets.token_hex(32)
                self.admin("ALTER USER 'root'@'localhost' IDENTIFIED BY '" + password + "';")
                self._root_cnf.write_text("[client]\nprotocol=SOCKET\nuser=root\nsocket=" + self.mysql_socket + "\npassword=" + password + "\n")
                self._root_cnf.chmod(0o600)
                del password
                self.mysql_version = self.admin("SELECT VERSION();")
                need(re.fullmatch(r"8\.0\.\d+[-+.A-Za-z0-9]*", self.mysql_version) is not None, "MYSQL_80_REQUIRED")
                ident = self.admin("SELECT @@datadir, @@port;").split("\t")
                need(len(ident) == 2 and Path(ident[0]).resolve(strict=True).is_relative_to(self.private_dir)
                     and ident[1] == str(self.mysql_port) and Path(self.mysql_socket).resolve().is_relative_to(self.private_dir), "NONPRIVATE_MYSQL")
                self.phase = "FRESH_PRIVATE_RUNTIME_READY"
                return self
            except Exception:
                self.close()
                raise

        def start_site(self):
            if self._server is not None:
                raise native.RuntimeFailure("SITE_ALREADY_STARTED")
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
            self.tls_port = native._port()
            config = self.private_dir / "lighttpd.conf"
            # Paths are generated solely by mkdtemp; no config/application values.
            config.write_text(
                'server.modules=( "mod_openssl", "mod_rewrite", "mod_cgi" )\n'
                'server.document-root="' + str(self.app_root / "public_html") + '"\n'
                'server.bind="127.0.0.1"\nserver.port=' + str(self.tls_port) + '\n'
                'server.errorlog="' + "/dev/null" + '"\n'
                'server.pid-file="' + str(self.private_dir / "web.pid") + '"\n'
                'ssl.engine="enable"\nssl.pemfile="' + str(self._crt) + '"\n'
                'ssl.privkey="' + str(key) + '"\n'
                'cgi.assign=( ".php" => "' + str(wrapper) + '" )\n'
                'url.rewrite-once=( "^/[^?]*(\\\\?.*)?$" => "/__qa743_board_router.php$1" )\n',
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
                    raise native.RuntimeFailure("CGI_TLS_EXITED")
                try:
                    # Socket/TLS readiness only; no application request before harness.
                    with socket.create_connection(("127.0.0.1", self.tls_port), timeout=1) as raw:
                        with self._tls_context.wrap_socket(raw, server_hostname=self.host):
                            self.phase = "CGI_TLS_READY"
                            return
                except OSError:
                    time.sleep(0.1)
            raise native.RuntimeFailure("CGI_TLS_START_TIMEOUT")
    return Runtime

def versions(runtime):
    raw=runtime._run([runtime.php_cgi,'-n','-v'],timeout=15).stdout
    match=re.search(rb'^PHP (8\.3\.[0-9]+) \(cgi-fcgi\)',raw)
    need(match is not None,'CGI_VERSION_SHAPE')
    measured={'php_cli':runtime.php_version,'php_cli_sapi':'cli','php_cgi':match[1].decode('ascii'),
              'php_cgi_sapi':'cgi-fcgi','mysql':runtime.mysql_version,
              'prior_source_php_lint_repeated':False,'new_attachment_php_lint_files':3,
              'timeweb_web_runtime_proven':False,'php_ini_loaded':False}
    raw=runtime._run(['/usr/bin/dpkg-query','-W','-f','${Package}\t${Version}\n',*PACKAGES],timeout=20).stdout
    packages={}
    for line in raw.decode('ascii','strict').splitlines():
        p=line.split('\t')
        need(len(p)==2 and p[0] in PACKAGES and re.fullmatch(r'[A-Za-z0-9.+:~_-]{1,100}',p[1]),'PACKAGE_VERSION_SHAPE')
        packages[p[0]]=p[1]
    need(set(packages)==set(PACKAGES),'PACKAGE_VERSION_SET')
    measured['packages']=packages
    return measured
