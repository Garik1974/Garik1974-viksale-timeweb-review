"""Private path for one standard-inbox Windows/WSL Chrome application run."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from windows_owned import BrowserJob, Frames, require, small_json
from wsl_bootstrap import DisposableWSL, RuntimeBlocked

TASK_ID = "qa73-native-account-20261205-001"
WINDOWS_ALLOWED = {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
                   "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROCESSOR_ARCHITECTURE",
                   "PROCESSOR_ARCHITEW6432", "PATH"}
EXTRACT = r'''
import hashlib,json,pathlib,re,stat,sys,tempfile,zipfile
source,sha=sys.argv[1:]
archive=pathlib.Path(source)
body=archive.read_bytes()
assert re.fullmatch(r"[a-f0-9]{64}",sha) and len(body)<=4194304 and hashlib.sha256(body).hexdigest()==sha
root=pathlib.Path(tempfile.mkdtemp(prefix="qa72-candidate-",dir="/tmp")); root.chmod(0o700)
payload=root/"payload"; payload.mkdir(mode=0o700)
with zipfile.ZipFile(archive) as z:
    names=set(); total=0
    items=z.infolist()
    assert 0<len(items)<=800
    manifest=json.loads(z.read("MANIFEST.json"))
    assert manifest["schema"]=="viksale.qa72.native-candidate-input/v1"
    expected={row["path"]:row for row in manifest["files"]}
    for item in items:
        name=item.filename; p=pathlib.PurePosixPath(name)
        assert not p.is_absolute() and p.as_posix()==name and not item.is_dir() and "\\" not in name
        assert all(x not in ("", ".", "..") and ":" not in x for x in name.split("/")) and name not in names
        assert stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG) and not item.flag_bits&1
        names.add(name);total+=item.file_size
        assert item.file_size<=2097152 and total<=16777216
        data=z.read(item)
        if name!="MANIFEST.json":
            spec=expected[name]
            assert spec["bytes"]==len(data) and spec["sha256"]==hashlib.sha256(data).hexdigest()
        dst=payload.joinpath(*p.parts); dst.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with dst.open("xb") as out:out.write(data)
        dst.chmod(0o600)
    assert names==set(expected)|{"MANIFEST.json"}
print(json.dumps({"payload":str(payload),"files":len(names),"pins":True},separators=(",",":")))
'''


def stop(p):
    if p is not None and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=6)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256")
    opts = parser.parse_args()
    target = Path(os.environ.get("CLOUD_TASK_ARTIFACTS", "")).resolve()
    archive = opts.archive.resolve(strict=True)
    verify_commit = os.environ.get("QA72_NATIVE_VERIFIED_COMMIT", "")
    require(sys.platform == "win32" and target.name == "artifacts" and target.parent.name == TASK_ID
            and re.fullmatch(r"[a-f0-9]{40}", verify_commit) and not opts.archive.is_symlink()
            and archive.stat().st_size <= 4194304 and hashlib.sha256(archive.read_bytes()).hexdigest() == opts.sha256,
            "WINDOWS_ENTRY_SCOPE")
    report = {"schema":"viksale.qa73.native-account-continuation-workflow/v1", "status":"BLOCKED", "phase":"OWNED_WSL",
              "task_id":TASK_ID,"workflow_commit":verify_commit,"archive_sha256":opts.sha256,
              "timeweb_requests":0,"external_messages":0,"production_config_used":False,
              "fixture_secret_output":False,"windows_features_changed":False}
    linux = browser = owned_browser = None
    runtime = DisposableWSL(budget=1570)
    try:
        with runtime:
            for key in ("CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS", "CLOUD_SHARED_WORKSPACE", "GITHUB_WORKSPACE"):
                value = os.environ.get(key)
                if value:
                    stored = Path(value).resolve()
                    owned = runtime.private_dir.resolve()
                    require(not (stored.is_relative_to(owned) or owned.is_relative_to(stored)), "OWNED_ROOT_PERSISTED")
            report["phase"] = "SEALED_INPUT_TRANSFER"
            mapped = runtime.linux(["/usr/bin/wslpath", "-a", str(archive)], timeout=15).stdout.decode("utf-8").strip()
            require(mapped.startswith("/mnt/") and not any(c in mapped for c in "\r\n\0"), "ARCHIVE_MOUNT_PATH")
            extracted = small_json(runtime.linux(["/usr/bin/python3", "-I", "-c", EXTRACT, mapped, opts.sha256],
                                                 timeout=40).stdout, 2048)
            payload = extracted.get("payload", "")
            require(re.fullmatch(r"/tmp/qa72-candidate-[A-Za-z0-9_-]+/payload", payload) and extracted.get("pins") is True,
                    "OWNED_PAYLOAD_PATH")
            report["input_file_count"] = extracted["files"]
            report["phase"] = "OFFICIAL_PHP_APACHE_MYSQL"
            provision = runtime.linux(["/usr/bin/python3", "-I", payload + "/provision_flow.py", "--qa63-disposable-wsl1"],
                                      timeout=700, check=False)
            report["provision"] = small_json(provision.stdout, 16384)
            require(provision.returncode == 0 and report["provision"].get("status") == "PASS", "OFFICIAL_PACKAGES_BLOCKED")
            report["phase"] = "NATIVE_APP_START"
            linux_args = [str(runtime.wsl), "--distribution", runtime.name, "--user", "root", "--exec",
                          "/usr/bin/env", "-i", "PATH=/usr/sbin:/usr/bin:/sbin:/bin", "LANG=C.UTF-8", "LC_ALL=C.UTF-8",
                          "HOME=/root", "/usr/bin/python3", "-I", payload + "/linux_flow.py", "--qa72-owned-wsl1"]
            linux = subprocess.Popen(linux_args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     cwd=runtime.private_dir, env=runtime.env)
            lf = Frames(linux)
            ready = lf.get(runtime.remaining(280))
            if ready.get("event") == "STOPPED":
                report["native"] = ready.get("report")
                raise RuntimeError("NATIVE_FIXTURE_START_FAILED")
            require(ready.get("event") == "READY", "UNEXPECTED_NATIVE_FIXTURE_FRAME")
            report["phase"] = "REAL_CHROME_USER_FLOW"
            private = runtime.private_dir / "chrome"
            private.mkdir()
            browser_env = {k:v for k,v in os.environ.items() if k.upper() in WINDOWS_ALLOWED}
            browser_env.update(TEMP=str(private),TMP=str(private),PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1")
            browser = subprocess.Popen([sys.executable, "-I", str(Path(__file__).with_name("chrome_flow.py"))],
                                       stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                       cwd=private,env=browser_env)
            owned_browser = BrowserJob(browser)
            bf = Frames(browser)
            bf.send(ready)
            first = bf.get(runtime.remaining(135))
            if first.get("event") == "OTP_REQUEST":
                lf.send({"op":"otp"})
                reply = lf.get(runtime.remaining(20))
                require(reply.get("event") == "OTP" and re.fullmatch(r"\d{6}", reply.get("code", "")), "NATIVE_OTP_FRAME")
                bf.send(reply)
                del reply
                result = bf.get(runtime.remaining(110))
            else:
                result = first
            require(result.get("event") == "BROWSER_STOPPED" and isinstance(result.get("report"), dict), "BROWSER_REPORT_FRAME")
            report["chrome"] = result["report"]
            lf.send({"op":"finish"})
            stopped = lf.get(runtime.remaining(60))
            require(stopped.get("event") == "STOPPED" and isinstance(stopped.get("report"), dict), "NATIVE_REPORT_FRAME")
            report["native"] = stopped["report"]
            brc, lrc = browser.wait(timeout=15), linux.wait(timeout=15)
            report["browser_exit_code"], report["native_exit_code"] = brc, lrc
            report["chrome_job_cleanup_ok"] = owned_browser.close()
            owned_browser = None
            report["status"] = "PASS" if brc == lrc == 0 and report["chrome_job_cleanup_ok"] else "FAIL"
            report["phase"] = "COMPLETE"
    except (RuntimeError, RuntimeBlocked) as exc:
        report["reason"] = str(exc) if re.fullmatch(r"[A-Z0-9_]{1,80}", str(exc)) else "WORKFLOW_RUNTIME_FAILED"
    except Exception:
        report["reason"] = "WORKFLOW_RUNTIME_FAILED"
    finally:
        if owned_browser is not None:
            report["chrome_job_cleanup_ok"] = owned_browser.close()
        stop(browser)
        stop(linux)
        report["wsl_cleanup_ok"] = runtime.cleanup_ok
        if not runtime.cleanup_ok and report["status"] == "PASS":
            report["status"] = "FAIL"
        target.mkdir(parents=True, exist_ok=True)
        (target / "QA73-NATIVE-CONTINUATION.json").write_text(json.dumps(report,indent=2,ensure_ascii=True)+"\n",encoding="utf-8")
        print(json.dumps({k:report[k] for k in ("task_id","status","phase","wsl_cleanup_ok")},separators=(",",":")))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print('{"status":"BLOCKED","reason":"WINDOWS_ENTRY_FAILED"}')
        raise SystemExit(2)
