"""QA69 isolated filesystem transactions on the unchanged standard inbox workflow."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True

TASK_ID = "qa69-three-file-transaction-20261205-001"


def main():
    if sys.platform != "win32" or Path(__file__).name != "_cloud_task.py":
        raise RuntimeError("EXISTING_WINDOWS_INBOX_REQUIRED")
    artifacts = Path(os.environ.get("CLOUD_TASK_ARTIFACTS", "")).resolve()
    if artifacts.name != "artifacts" or artifacts.parent.name != TASK_ID:
        raise RuntimeError("INBOX_CONTEXT_MISMATCH")
    archive = Path("qa69-three-file-inputs.zip").resolve(strict=True)
    pin = os.environ.get("QA69_INPUTS_SHA256", "")
    if (not re.fullmatch(r"[a-f0-9]{64}", pin) or archive.stat().st_size > 8 * 1024 * 1024
            or hashlib.sha256(archive.read_bytes()).hexdigest() != pin):
        raise RuntimeError("INPUT_PACKAGE_PIN_MISMATCH")
    selected = ("runtime/windows_transaction_bridge.py", "runtime/wsl_bootstrap.py")
    helpers_dir = Path("qa69-transaction-tools")
    helpers_dir.mkdir(mode=0o700)
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or len(names) > 256:
            raise RuntimeError("INPUT_PACKAGE_MEMBERS")
        for name in selected:
            raw = z.read(name)
            if len(raw) > 30000:
                raise RuntimeError("BRIDGE_SOURCE_LIMIT")
            with (helpers_dir / Path(name).name).open("xb") as out:
                out.write(raw)
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT",
               "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "PROGRAMFILES",
               "PROGRAMFILES(X86)", "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432",
               "CLOUD_TASK_WORKSPACE", "CLOUD_TASK_ARTIFACTS", "CLOUD_SHARED_WORKSPACE",
               "CLOUD_SANDBOX_HELPERS", "GITHUB_WORKSPACE", "GITHUB_SHA"}
    environment = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
    checkout = subprocess.run(["git", "-C", str(helpers.parent), "rev-parse", "HEAD"],
                              stdin=subprocess.DEVNULL, capture_output=True, env=environment, timeout=15)
    commit = checkout.stdout.decode("ascii").strip()
    if (checkout.returncode != 0 or not re.fullmatch(r"[a-f0-9]{40}", commit)
            or (os.environ.get("GITHUB_SHA") and os.environ["GITHUB_SHA"] != commit)):
        raise RuntimeError("CHECKOUT_COMMIT_MISMATCH")
    environment["QA69_VERIFIED_COMMIT"] = commit
    child = subprocess.run([sys.executable, "-I", str(helpers_dir / "windows_transaction_bridge.py"),
                            "--input-archive", str(archive), "--sha256", pin],
                           stdin=subprocess.DEVNULL, capture_output=True, env=environment, timeout=1700)
    if len(child.stdout) > 4096:
        raise RuntimeError("BRIDGE_SUMMARY_LIMIT")
    try:
        summary = json.loads(child.stdout.decode("utf-8"))
    except Exception:
        raise RuntimeError("BRIDGE_SUMMARY_INVALID") from None
    print(json.dumps({"task_id": TASK_ID, "status": summary.get("status"), "exit_code": child.returncode,
                      "workflow_commit": commit, "input_package_sha256": pin,
                      "timeweb_changed": False, "application_tests_executed": False}, separators=(",", ":")))
    return child.returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        reason = str(error) if isinstance(error, RuntimeError) and re.fullmatch(r"[A-Z0-9_]+", str(error)) else "INBOX_ENTRYPOINT_FAILED"
        print(json.dumps({"task_id": TASK_ID, "status": "BLOCKED", "reason": reason}, separators=(",", ":")))
        raise SystemExit(2)
