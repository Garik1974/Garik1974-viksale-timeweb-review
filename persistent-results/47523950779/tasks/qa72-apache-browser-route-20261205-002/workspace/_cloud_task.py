"""One new QA72 task in the unchanged existing Windows inbox workflow."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

TASK_ID = "qa72-apache-browser-route-20261205-002"


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    require(sys.platform == "win32" and Path(__file__).name == "_cloud_task.py", "EXISTING_WINDOWS_INBOX_REQUIRED")
    artifacts = Path(os.environ.get("CLOUD_TASK_ARTIFACTS", "")).resolve()
    require(artifacts.name == "artifacts" and artifacts.parent.name == TASK_ID, "INBOX_CONTEXT_MISMATCH")
    archive = Path("qa72-route-inputs.zip").resolve(strict=True)
    pin = os.environ.get("QA72_INPUTS_SHA256", "")
    require(re.fullmatch(r"[a-f0-9]{64}", pin) and archive.stat().st_size <= 4194304
            and hashlib.sha256(archive.read_bytes()).hexdigest() == pin, "INPUT_PACKAGE_PIN")
    selected = ("windows_route.py", "contracts.py", "loopback_http.py", "wsl_bootstrap.py")
    private = Path(tempfile.mkdtemp(prefix="qa72-inbox-tools-"))
    child = None
    cleanup = False
    summary = {"task_id": TASK_ID, "status": "BLOCKED"}
    code = 2
    try:
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            require(len(names) <= 64 and len(names) == len(set(names)), "INPUT_MEMBERS")
            manifest = json.loads(z.read("SOURCE-MANIFEST.json"))
            expected = {x["path"]: x for x in manifest["files"]}
            require(set(names) == set(expected) | {"SOURCE-MANIFEST.json"}
                    and manifest.get("task_id") == TASK_ID, "INPUT_MANIFEST")
            for name in selected:
                raw = z.read(name)
                require(len(raw) <= 65536 and len(raw) == expected[name]["bytes"]
                        and hashlib.sha256(raw).hexdigest() == expected[name]["sha256"], "BRIDGE_SOURCE_PIN")
                with (private / name).open("xb") as out:
                    out.write(raw)
        allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT",
                   "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "PROGRAMFILES",
                   "PROGRAMFILES(X86)", "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432",
                   "CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS", "CLOUD_SHARED_WORKSPACE",
                   "CLOUD_SANDBOX_HELPERS", "GITHUB_WORKSPACE", "GITHUB_SHA"}
        env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
        helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
        checkout = subprocess.run(["git", "-C", str(helpers.parent), "rev-parse", "HEAD"],
                                  stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=15)
        commit = checkout.stdout.decode("ascii").strip()
        require(checkout.returncode == 0 and re.fullmatch(r"[a-f0-9]{40}", commit)
                and (not os.environ.get("GITHUB_SHA") or os.environ["GITHUB_SHA"] == commit), "CHECKOUT_COMMIT_MISMATCH")
        env["QA72_VERIFIED_COMMIT"] = commit
        child = subprocess.Popen([sys.executable, "-I", str(private / "windows_route.py"),
                                  "--input-archive", str(archive), "--sha256", pin],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
        raw, _ = child.communicate(timeout=1600)
        require(len(raw) <= 4096, "BRIDGE_SUMMARY_BOUND")
        summary = json.loads(raw.decode("utf-8"))
        require(summary.get("task_id") == TASK_ID, "BRIDGE_SUMMARY_TASK")
        code = child.returncode
        summary.update(workflow_commit=commit, input_archive_sha256=pin, exit_code=code)
    except Exception as error:
        summary["reason"] = str(error) if isinstance(error, RuntimeError) and re.fullmatch(r"[A-Z0-9_]+", str(error)) else "INBOX_ENTRYPOINT_FAILED"
    finally:
        if child is not None and child.poll() is None:
            child.kill()
            try:
                child.wait(timeout=10)
            except Exception:
                pass
        try:
            shutil.rmtree(private)
            cleanup = True
        except OSError:
            cleanup = False
        summary["inbox_private_tools_cleanup_ok"] = cleanup
        if not cleanup:
            summary["status"] = "FAIL_CLEANUP"
            code = 2
    print(json.dumps(summary, separators=(",", ":")))
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print('{"task_id":"qa72-apache-browser-route-20261205-002","status":"BLOCKED","reason":"INBOX_CONTEXT_FAILED"}')
        raise SystemExit(2)
