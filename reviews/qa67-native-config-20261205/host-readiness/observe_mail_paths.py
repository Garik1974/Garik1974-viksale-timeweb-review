"""Read metadata of the two literal mail paths found in the saved source.

No file content, file hash, PHP, SQL, mail, directory listing or application
execution. The source locator comes from reviewed QA58 VsMailSystem.php.
"""
import datetime
import json
import os
import stat

ROOT = "/home/c/cc131013/viksale-review-20261203"
NAMES = ("VsMailSystem.php", "Integrations.php")


def signature(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid)


def main():
    report = {"schema": "viksale.qa67.host-mail-path-metadata/v1", "status": "BLOCKED",
              "observed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "source_locator_sha256": "6948d2822334ebddfb300a24d88a96c6040ec3268d41dadd5d21a1c6e90097f7",
              "contents_read": False, "files_hashed": False, "files_written": False,
              "php_sql_http_mail_executed": False, "protected_config_db_accessed": False,
              "transport_ready": "NOT_TESTED", "files": []}
    fds = []
    anchors = []
    try:
        uid = os.geteuid()
        current = os.open("/", os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        fds.append(current)
        for component in ROOT.strip("/").split("/"):
            parent = current
            current = os.open(component, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            fds.append(current)
            s = os.fstat(current)
            if not stat.S_ISDIR(s.st_mode):
                raise ValueError()
            anchors.append((parent, component, signature(s)))
        if os.fstat(current).st_uid != uid:
            raise ValueError()
        parent_missing = False
        for component in ("public_html", "lib"):
            parent = current
            try:
                current = os.open(component, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            except FileNotFoundError:
                parent_missing = True
                break
            fds.append(current)
            s = os.fstat(current)
            if not stat.S_ISDIR(s.st_mode) or s.st_uid != uid:
                raise ValueError()
            anchors.append((parent, component, signature(s)))
        for name in NAMES:
            row = {"path": "public_html/lib/" + name, "status": "ABSENT_PARENT" if parent_missing else "UNKNOWN"}
            if not parent_missing:
                try:
                    s = os.stat(name, dir_fd=current, follow_symlinks=False)
                    row.update(status="REGULAR" if stat.S_ISREG(s.st_mode) else "NONREGULAR_NOT_FOLLOWED",
                               bytes=s.st_size, owned_by_test_account=s.st_uid == uid, nlink=s.st_nlink)
                except FileNotFoundError:
                    row["status"] = "ABSENT_AT_OBSERVATION"
            report["files"].append(row)
        for parent, name, expected in anchors:
            if signature(os.stat(name, dir_fd=parent, follow_symlinks=False)) != expected:
                raise ValueError()
        report["status"] = "COMPLETE_METADATA_OBSERVATION"
        report["directory_anchors_unchanged"] = True
    except (OSError, ValueError):
        report["reason"] = "FIXED_PATH_METADATA_UNAVAILABLE_OR_CHANGED"
    finally:
        for fd in reversed(fds):
            os.close(fd)
    print(json.dumps(report, separators=(",", ":")), flush=True)
    return 0 if report["status"] == "COMPLETE_METADATA_OBSERVATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
