"""Standard private QA72 inbox entry, verified commit and allowlisted child environment."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

TASK = "qa72-candidate-native-20261205-002"
NAME = "qa72-native-candidate-input.zip"


def require(value, label):
    if not value:
        raise RuntimeError(label)


def main():
    require(sys.platform == "win32" and Path(__file__).name == "_cloud_task.py", "WINDOWS_INBOX_REQUIRED")
    dest=Path(os.environ.get("CLOUD_TASK_ARTIFACTS","")).resolve()
    require(dest.name=="artifacts" and dest.parent.name==TASK,"INBOX_TASK_CONTEXT")
    path=Path(NAME).resolve(strict=True)
    pin=os.environ.get("QA72_NATIVE_INPUT_SHA256","")
    require(re.fullmatch(r"[a-f0-9]{64}",pin) and path.stat().st_size<=4194304
            and hashlib.sha256(path.read_bytes()).hexdigest()==pin,"INBOX_INPUT_PIN")
    allowed={"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","COMSPEC","PATHEXT","USERPROFILE","LOCALAPPDATA","APPDATA",
             "PROGRAMDATA","PROGRAMFILES","PROGRAMFILES(X86)","PROCESSOR_ARCHITECTURE","PROCESSOR_ARCHITEW6432",
             "CLOUD_TASK_WORKSPACE","CLOUD_TASK_ARTIFACTS","CLOUD_SHARED_WORKSPACE","CLOUD_SANDBOX_HELPERS",
             "GITHUB_WORKSPACE","GITHUB_SHA"}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    checkout=Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve().parent
    proc=subprocess.run(["git","-C",str(checkout),"rev-parse","HEAD"],stdin=subprocess.DEVNULL,capture_output=True,env=env,timeout=15)
    commit=proc.stdout.decode("ascii").strip()
    require(proc.returncode==0 and re.fullmatch(r"[a-f0-9]{40}",commit) and
            (not os.environ.get("GITHUB_SHA") or os.environ["GITHUB_SHA"]==commit),"CHECKOUT_COMMIT_PIN")
    env["QA72_NATIVE_VERIFIED_COMMIT"]=commit
    with tempfile.TemporaryDirectory(prefix="qa72-native-windows-") as temp, zipfile.ZipFile(path) as archive:
        chosen=("windows_flow.py","windows_owned.py","wsl_bootstrap.py","chrome_flow.py")
        require(len(archive.namelist())==len(set(archive.namelist()))<=800,"INPUT_ARCHIVE_NAMES")
        for name in chosen:
            b=archive.read(name)
            require(len(b)<=32768,"WINDOWS_HELPER_BOUND")
            (Path(temp)/name).write_bytes(b)
        proc=subprocess.run([sys.executable,"-I",str(Path(temp)/"windows_flow.py"),str(path),pin],stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=1740)
        require(len(proc.stdout)<=4096,"WORKFLOW_SUMMARY_BOUND")
        result=json.loads(proc.stdout.decode("utf-8"))
        print(json.dumps({"task_id":TASK,"status":result.get("status"),"phase":result.get("phase"),
                          "timeweb_requests":0,"wsl_cleanup_ok":result.get("wsl_cleanup_ok")},separators=(",",":")))
        return proc.returncode


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        label=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r"[A-Z0-9_]{1,80}",str(exc)) else "INBOX_RUNTIME_FAILED"
        print(json.dumps({"task_id":TASK,"status":"BLOCKED","reason":label},separators=(",",":")))
        raise SystemExit(2)
