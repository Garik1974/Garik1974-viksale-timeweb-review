"""QA66: exact approved three-file operation in the fixed Timeweb test root."""
import copy
import hashlib
import json
import os
import re
import stat
import subprocess
import sys

BASE = "/home/c/cc131013/viksale-review-20261203"
OPERATION = "qa66-guest-route-20261205-001"
BACKUP = "qa66-rollback-20261205-001"
UID, GID = 24227, 600
FILES = [
    {"path": "public_html/__viksale_dispatch.php", "label": "dispatch", "mode": 0o644,
     "before_size": 1378, "before": "a65145b48bd1a88c3492a0c91678fd8dd0881d82e442edd6d04fbb854f0cf826",
     "after_size": 1530, "after": "83c8ae624d50a6984b5b726b22808cab8d29e0cfad1809855c1dfa156781ee31"},
    {"path": "config/source-pins.json", "label": "source-pins", "mode": 0o600,
     "before_size": 73843, "before": "b1339787ad55e90cc9c8d6e4a5646a79ede7bcdcb42fb7c94273f76230857797",
     "after_size": 73843, "after": "93ceda5c1b29ed47abf46bf0be95862bd3d253d814a50c6ab54b4a1799e958cb"},
    {"path": "public_html/.htaccess", "label": "htaccess", "mode": 0o644,
     "before_size": 5153, "before": "152b0b813a2442fdc7b397e9e9c02c17b3db62b60946daa9c24e0ed4e3751a57",
     "after_size": 5293, "after": "7905f296dfb067b2444611ea02acf1836b83fd51dc3710ac58776ecd83181dab"},
]
ROLLBACK_ORDER = [2, 0, 1]
INSERT = (b"RewriteCond %{REQUEST_METHOD} ^(?:GET|HEAD)$\n"
          b"RewriteCond %{QUERY_STRING} ^$\n"
          b"RewriteRule ^account/api/overview$ __viksale_dispatch.php [END]\n")
WRAPPER_OLD = (b"        && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'\n"
               b"        && in_array($path ?? '', ['/account/api/enter/send', '/account/api/enter/check'], true)) {")
WRAPPER_NEW = (b"        && ((($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'\n"
               b"            && in_array($path ?? '', ['/account/api/enter/send', '/account/api/enter/check'], true))\n"
               b"            || (in_array($_SERVER['REQUEST_METHOD'] ?? '', ['GET', 'HEAD'], true)\n"
               b"                && ($path ?? '') === '/account/api/overview'))) {")
PINS = {
    "www/.htaccess": ("d726490c289a2f5af91e146f4731faf2abb32bd4e1174eb4cef399d288b8be82", FILES[2]["after"]),
    "www/__viksale_dispatch.php": ("da4602f886bd42fc253a271404bc99cac7aae5f6b7b12cecc1a283160b7d53bf", FILES[0]["after"]),
}


class Blocked(RuntimeError):
    pass


def require(ok, label):
    if not ok:
        raise Blocked(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def ds(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid)


def fs(s):
    return ds(s) + (s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def pairs(values):
    out = {}
    for key, value in values:
        require(key not in out, "JSON_DUPLICATE_KEY")
        out[key] = value
    return out


def bad_constant(value):
    raise Blocked("JSON_NONFINITE_CONSTANT")


def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad_constant)


def derive(before):
    wrapper, manifest, htaccess = before
    require(wrapper.count(WRAPPER_OLD) == 1, "WRAPPER_EXACT_SPAN")
    wrapper = wrapper.replace(WRAPPER_OLD, WRAPPER_NEW)
    catchall = b"RewriteRule ^ __viksale_reference.php [END,QSA]\n"
    require(htaccess.count(catchall) == 1, "ROUTE_EXACT_SPAN")
    htaccess = htaccess.replace(catchall, INSERT + catchall)
    original = parse(manifest)
    require(set(original) == {"schema", "files"} and len(original["files"]) == 617, "MANIFEST_SHAPE")
    expected = copy.deepcopy(original)
    for path, (old, new) in PINS.items():
        require(original["files"].get(path) == old, "ORIGINAL_PIN_VALUE")
        a = ('"' + path + '": "' + old + '"').encode("ascii")
        b = ('"' + path + '": "' + new + '"').encode("ascii")
        require(manifest.count(a) == 1, "MANIFEST_EXACT_SPAN")
        manifest = manifest.replace(a, b)
        expected["files"][path] = new
    require(parse(manifest) == expected, "ONLY_TWO_MANIFEST_VALUES")
    result = [wrapper, manifest, htaccess]
    for item, body in zip(FILES, result):
        require(len(body) == item["after_size"] and sha(body) == item["after"], "DERIVED_CANDIDATE_PIN")
    return result


class Operation:
    def __init__(self):
        self.fds, self.anchors = [], []
        self.root = self.backup = None
        self.dirs = {}
        self.journal = None
        self.wrote_targets = False
        self.phase = "PREFLIGHT"

    def directory(self, parent, name):
        fd = os.open(name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        self.fds.append(fd)
        self.anchors.append((parent, name, ds(os.fstat(fd))))
        return fd

    def open(self):
        require(os.geteuid() == UID, "EXPECTED_HOST_USER")
        fd = os.open("/", os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.fds.append(fd)
        for name in BASE.strip("/").split("/"):
            fd = self.directory(fd, name)
        self.root = fd
        require(os.fstat(fd).st_uid == UID, "ROOT_OWNER")
        for name in ("public_html", "config"):
            self.dirs[name] = self.directory(self.root, name)
            s = os.fstat(self.dirs[name])
            require(s.st_uid == UID and s.st_dev == os.fstat(self.root).st_dev, "TARGET_DIRECTORY_IDENTITY")
        self.anchor_check()

    def anchor_check(self):
        for parent, name, expected in self.anchors:
            require(ds(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected, "DIRECTORY_CHANGED")

    def sync_dir(self, fd):
        sync = os.open(".", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        try:
            os.fsync(sync)
        finally:
            os.close(sync)

    def read(self, parent, name, maximum=100000):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK, dir_fd=parent)
        try:
            a = os.fstat(fd)
            require(stat.S_ISREG(a.st_mode) and a.st_uid == UID and a.st_gid == GID
                    and a.st_nlink == 1 and a.st_size <= maximum, "FILE_TYPE_OWNER_SIZE")
            chunks, length = [], 0
            while True:
                part = os.read(fd, min(65536, maximum + 1 - length))
                if not part:
                    break
                chunks.append(part)
                length += len(part)
                require(length <= maximum, "READ_LIMIT")
            body = b"".join(chunks)
            require(len(body) == a.st_size and fs(a) == fs(os.fstat(fd))
                    == fs(os.stat(name, dir_fd=parent, follow_symlinks=False)), "FILE_CHANGED_DURING_READ")
            require(os.listxattr(fd) == [], "UNEXPECTED_XATTR")
            return body, a
        finally:
            os.close(fd)

    def target(self, index, state=None, identity=None):
        item = FILES[index]
        parent, name = item["path"].split("/")
        body, s = self.read(self.dirs[parent], name)
        require(stat.S_IMODE(s.st_mode) == item["mode"] and s.st_dev == os.fstat(self.root).st_dev,
                "TARGET_METADATA")
        if state:
            require(len(body) == item[state + "_size"] and sha(body) == item[state], "TARGET_VERSION_CHANGED")
        if identity:
            require(tuple(identity) == ds(s), "TARGET_REPLACED_BY_OTHER")
        return body, s

    def create(self, name, body, mode):
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=self.backup)
        try:
            s = os.fstat(fd)
            require(s.st_uid == UID and s.st_nlink == 1, "NEW_FILE_OWNER")
            if s.st_gid != GID:
                os.fchown(fd, -1, GID)
            view = memoryview(body)
            while view:
                written = os.write(fd, view)
                require(written > 0, "WRITE_FAILED")
                view = view[written:]
            os.fchmod(fd, mode)
            os.fsync(fd)
        finally:
            os.close(fd)
        actual, result = self.read(self.backup, name)
        require(actual == body and stat.S_IMODE(result.st_mode) == mode, "STAGED_BYTES_OR_MODE")
        return result

    def backup_open(self, create=False):
        if create:
            os.mkdir(BACKUP, mode=0o700, dir_fd=self.root)
        self.backup = self.directory(self.root, BACKUP)
        s = os.fstat(self.backup)
        require(s.st_uid == UID and s.st_dev == os.fstat(self.root).st_dev
                and stat.S_IMODE(s.st_mode) == 0o700, "PRIVATE_BACKUP_DIRECTORY")
        if create:
            self.sync_dir(self.root)

    def write_journal(self):
        body = (json.dumps(self.journal, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        temporary = "receipt.pending.json"
        self.create(temporary, body, 0o600)
        try:
            old, _ = self.read(self.backup, "receipt.json")
            require(parse(old).get("operation") == OPERATION, "JOURNAL_IDENTITY")
        except FileNotFoundError:
            pass
        self.anchor_check()
        os.replace(temporary, "receipt.json", src_dir_fd=self.backup, dst_dir_fd=self.backup)
        self.sync_dir(self.backup)

    def row(self, index, body, s):
        return {"path": FILES[index]["path"], "bytes": len(body), "sha256": sha(body),
                "mode": oct(stat.S_IMODE(s.st_mode)), "uid": s.st_uid, "gid": s.st_gid,
                "device": s.st_dev, "inode": s.st_ino, "nlink": s.st_nlink}

    def verify_all(self, state, identities=None):
        rows = []
        for index in range(3):
            expected = identities[FILES[index]["label"]] if identities is not None else None
            body, s = self.target(index, state, expected)
            rows.append(self.row(index, body, s))
        self.anchor_check()
        return rows

    def restore(self):
        self.phase = "ROLLBACK"
        require(self.journal and self.journal.get("operation") == OPERATION, "ROLLBACK_JOURNAL")
        require(self.journal.get("paths") == [x["path"] for x in FILES], "ROLLBACK_SCOPE")
        outcomes = []
        for index in ROLLBACK_ORDER:
            item = FILES[index]
            current, s = self.target(index)
            if len(current) == item["before_size"] and sha(current) == item["before"]:
                outcomes.append({"path": item["path"], "status": "ALREADY_ORIGINAL"})
                continue
            require(len(current) == item["after_size"] and sha(current) == item["after"]
                    and ds(s) == tuple(self.journal["staged_identity"][item["label"]]), "ROLLBACK_UNKNOWN_CURRENT_STOP")
            original, backup_stat = self.read(self.backup, item["label"] + ".before")
            require(len(original) == item["before_size"] and sha(original) == item["before"]
                    and stat.S_IMODE(backup_stat.st_mode) == item["mode"], "ROLLBACK_BACKUP_PIN")
            temporary = item["label"] + ".restore"
            self.create(temporary, original, item["mode"])
            self.anchor_check()
            check, check_stat = self.target(index, "after", ds(s))
            require(fs(check_stat) == fs(s), "ROLLBACK_CONCURRENT_CHANGE")
            parent, name = item["path"].split("/")
            os.replace(temporary, name, src_dir_fd=self.backup, dst_dir_fd=self.dirs[parent])
            self.wrote_targets = True
            self.sync_dir(self.dirs[parent])
            self.sync_dir(self.backup)
            self.target(index, "before")
            outcomes.append({"path": item["path"], "status": "RESTORED"})
        rows = self.verify_all("before")
        self.journal.update(status="ROLLED_BACK_VERIFIED", rollback=outcomes, final_files=rows)
        self.write_journal()
        return rows

    def apply(self):
        before, original_stats = [], []
        for index in range(3):
            raw, s = self.target(index, "before")
            before.append(raw)
            original_stats.append(s)
        self.anchor_check()
        after = derive(before)
        self.phase = "PRIVATE_BACKUP_AND_STAGE"
        self.backup_open(create=True)
        identities = {}
        for index, item in enumerate(FILES):
            self.create(item["label"] + ".before", before[index], item["mode"])
            staged = self.create(item["label"] + ".after", after[index], item["mode"])
            identities[item["label"]] = list(ds(staged))
        self.sync_dir(self.backup)
        self.phase = "PHP_SYNTAX_ONLY"
        staged_wrapper, _ = self.read(self.backup, "dispatch.after")
        lint = subprocess.run(["/usr/bin/php", "-n", "-l"], input=staged_wrapper,
                              capture_output=True, timeout=20,
                              env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
        require(lint.returncode == 0 and b"No syntax errors detected" in lint.stdout, "PHP_SYNTAX_FAILED")
        self.journal = {"schema": "viksale.qa66.host-three-file-operation/v1", "operation": OPERATION,
                        "test_root": BASE, "backup_directory": BACKUP, "status": "STAGED_VERIFIED",
                        "paths": [x["path"] for x in FILES], "staged_identity": identities,
                        "original_files": [self.row(i, before[i], original_stats[i]) for i in range(3)],
                        "php_n_l_exit_code": 0, "application_executed": False,
                        "sql_executed": False, "http_executed": False, "protected_config_db_accessed": False}
        self.write_journal()
        self.phase = "REPLACE_THREE"
        for index, item in enumerate(FILES):
            prepared, prepared_stat = self.read(self.backup, item["label"] + ".after")
            require(prepared == after[index] and ds(prepared_stat) == tuple(identities[item["label"]]),
                    "STAGED_CHANGED")
            self.anchor_check()
            raw, current = self.target(index, "before", ds(original_stats[index]))
            require(fs(current) == fs(original_stats[index]), "PRE_REPLACE_CONCURRENT_CHANGE")
            parent, name = item["path"].split("/")
            os.replace(item["label"] + ".after", name, src_dir_fd=self.backup, dst_dir_fd=self.dirs[parent])
            self.wrote_targets = True
            self.sync_dir(self.dirs[parent])
            self.sync_dir(self.backup)
            self.target(index, "after", identities[item["label"]])
        rows = self.verify_all("after", identities)
        self.journal.update(status="DEPLOYED_VERIFIED", final_files=rows)
        self.write_journal()
        return rows

    def close(self):
        for fd in reversed(self.fds):
            os.close(fd)


def main():
    require(len(sys.argv) == 2 and sys.argv[1] in ("apply", "rollback", "inspect"), "EXPLICIT_OPERATION_MODE")
    mode = sys.argv[1]
    operation = Operation()
    result = {"operation": OPERATION, "mode": mode, "test_root": BASE,
              "backup_directory": BASE + "/" + BACKUP, "status": "BLOCKED",
              "application_executed": False, "sql_executed": False, "http_executed": False,
              "protected_config_db_accessed": False, "target_files_written": False}
    try:
        operation.open()
        if mode == "apply":
            result["files"] = operation.apply()
            result["status"] = "DEPLOYED_VERIFIED"
            result["php_n_l_exit_code"] = 0
        elif mode == "rollback":
            operation.backup_open()
            raw, _ = operation.read(operation.backup, "receipt.json")
            operation.journal = parse(raw)
            result["files"] = operation.restore()
            result["status"] = "ROLLED_BACK_VERIFIED"
        else:
            result["files"] = []
            for index in range(3):
                body, s = operation.target(index)
                row = operation.row(index, body, s)
                row["state"] = ("BEFORE" if sha(body) == FILES[index]["before"] else
                                "AFTER" if sha(body) == FILES[index]["after"] else "UNKNOWN")
                result["files"].append(row)
            operation.anchor_check()
            result["status"] = "INSPECTED"
    except Exception as error:
        result["reason"] = str(error) if isinstance(error, Blocked) else type(error).__name__
        result["failed_phase"] = operation.phase
        if mode == "apply" and operation.wrote_targets:
            try:
                result["files"] = operation.restore()
                result["status"] = "APPLY_FAILED_ROLLED_BACK_VERIFIED"
            except Exception as rollback_error:
                result["status"] = "STOP_PARTIAL_REQUIRES_INSPECTION"
                result["rollback_reason"] = (str(rollback_error) if isinstance(rollback_error, Blocked)
                                             else type(rollback_error).__name__)
        elif mode == "rollback" and operation.wrote_targets:
            result["status"] = "STOP_PARTIAL_REQUIRES_INSPECTION"
    finally:
        result["target_files_written"] = operation.wrote_targets
        operation.close()
    print("QA66_HOST_OPERATION " + json.dumps(result, ensure_ascii=True, separators=(",", ":")), flush=True)
    return 0 if result["status"] in ("DEPLOYED_VERIFIED", "ROLLED_BACK_VERIFIED", "INSPECTED") else 2


if __name__ == "__main__":
    raise SystemExit(main())
