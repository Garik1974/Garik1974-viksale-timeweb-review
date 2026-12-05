import hashlib
import json
import os
import stat


ROOT = "/home/c/cc131013/viksale-review-20261203"
EXPECTED_UID = 24227
PATHS = (
    "public_html/.htaccess",
    "config/source-pins.json",
    "private/web-files/account/assets/vs-lk-core.min.css",
    "private/web-files/account/assets/vs-lk-core.min.js",
    "private/web-files/account/assets/vs-lk-overview.min.css",
    "private/web-files/account/assets/vs-lk-overview.min.js",
    "private/web-files/account/assets/submit/draft-v3-transport.classic.js",
    "private/web-files/assets/client-overview-theme.css",
    "private/web-files/assets/client-overview-theme.js",
    "private/web-files/assets/account-cabinet.css",
    "private/web-files/assets/account-cabinet.js",
    "public_html/__viksale_dispatch.php",
    "public_html/customer-dispatch.php",
    "public_html/board-dispatch.php",
    "public_html/client-entry.php",
    "public_html/lib/ClientPage.php",
    "public_html/templates/account-overview.php",
)


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def observe():
    if os.geteuid() != EXPECTED_UID:
        return {"error": "OWNER_CONTEXT"}
    dirs = {}
    anchors = []
    files = []
    rows = []
    dir_flags = os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW
    dirs["/"] = os.open("/", dir_flags)
    try:
        for path in PATHS:
            row = {"path": path}
            current = "/"
            try:
                parts = (ROOT + "/" + path).strip("/").split("/")
                for part in parts[:-1]:
                    nested = os.path.join(current, part)
                    if nested not in dirs:
                        fd = os.open(part, dir_flags, dir_fd=dirs[current])
                        actual = os.fstat(fd)
                        if nested.startswith(ROOT) and (actual.st_uid != EXPECTED_UID or actual.st_mode & 0o022):
                            os.close(fd)
                            raise ValueError("DIRECTORY_OWNER_MODE")
                        dirs[nested] = fd
                        anchors.append((dirs[current], part, actual.st_dev, actual.st_ino, actual.st_mode, actual.st_uid, actual.st_gid))
                    current = nested
                fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK, dir_fd=dirs[current])
                with os.fdopen(fd, "rb") as stream:
                    before = os.fstat(stream.fileno())
                    if (not stat.S_ISREG(before.st_mode) or before.st_uid != EXPECTED_UID
                            or before.st_nlink != 1 or before.st_mode & 0o022
                            or not 1 <= before.st_size <= 262144):
                        raise ValueError("FILE_OWNER_TYPE_MODE")
                    data = stream.read(262145)
                    if len(data) != before.st_size or signature(before) != signature(os.fstat(stream.fileno())):
                        raise ValueError("FILE_CHANGED")
                files.append((dirs[current], parts[-1], signature(before)))
                row.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                           owner_match=True, gid=before.st_gid, mode=oct(stat.S_IMODE(before.st_mode)))
            except OSError as error:
                row.update(error="OS_ERROR", errno=error.errno)
            except ValueError as error:
                row.update(error=str(error))
            rows.append(row)
        for parent, name, dev, ino, mode, uid, gid in anchors:
            info = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid) != (dev, ino, mode, uid, gid):
                raise ValueError("DIRECTORY_DRIFT")
        for parent, name, expected in files:
            if signature(os.stat(name, dir_fd=parent, follow_symlinks=False)) != expected:
                raise ValueError("FILE_DRIFT")
        return {"status": "OBSERVED", "rows": rows}
    finally:
        for fd in reversed(list(dirs.values())):
            os.close(fd)


try:
    result = observe()
except (OSError, ValueError):
    result = {"error": "READBACK_GUARD"}
print("QA72RO_BEGIN")
print(json.dumps(result, separators=(",", ":"), ensure_ascii=True))
print("QA72RO_END")
