"""QA73 continuation: pinned old QA72 archive plus two pinned test-only overlays."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

TASK = "qa73-native-account-20261205-001"
NAME = "qa72-native-candidate-input.zip"
SOURCE_SHA = "68f2c64ff6504631c62a8a4531081d6654a66fe1cbe7f12236be1a8fe6c4d39e"


def require(value, label):
    if not value:
        raise RuntimeError(label)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def main():
    require(sys.platform == "win32" and Path(__file__).name == "_cloud_task.py", "WINDOWS_INBOX_REQUIRED")
    dest=Path(os.environ.get("CLOUD_TASK_ARTIFACTS","")).resolve()
    require(dest.name=="artifacts" and dest.parent.name==TASK,"INBOX_TASK_CONTEXT")
    path=Path(NAME).resolve(strict=True)
    require(path.stat().st_size==1378916 and digest(path.read_bytes())==SOURCE_SHA,"INBOX_SOURCE_PIN")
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
    pins=json.loads(Path("overlay-pins.json").read_text(encoding="utf-8"))
    require(set(pins)=={"chrome_flow.py","windows_flow.py"},"OVERLAY_NAMES")
    with tempfile.TemporaryDirectory(prefix="qa73-native-windows-") as temp, zipfile.ZipFile(path) as old:
        require(len(old.namelist())==len(set(old.namelist()))<=800,"INPUT_ARCHIVE_NAMES")
        payload={name:old.read(name) for name in old.namelist()}
        for name,pin in pins.items():
            value=Path("overlay/"+name).read_bytes()
            require(len(value)<=32768 and digest(value)==pin,"OVERLAY_PIN")
            payload[name]=value
        manifest=json.loads(payload['MANIFEST.json'])
        manifest['task_id']=TASK
        manifest['continuation_of']={"task_id":"qa72-candidate-native-20261205-005","archive_sha256":SOURCE_SHA,"actions_run_id":47531345524}
        manifest['files']=[{"path":name,"bytes":len(value),"sha256":digest(value)}
                           for name,value in sorted(payload.items()) if name!='MANIFEST.json']
        payload['MANIFEST.json']=(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n').encode()
        derived=Path(temp)/"qa73-native-account-input.zip"
        with zipfile.ZipFile(derived,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for name,value in sorted(payload.items()):
                info=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                info.external_attr=(0o100600<<16)
                archive.writestr(info,value)
        derived_sha=digest(derived.read_bytes())
        chosen=("windows_flow.py","windows_owned.py","wsl_bootstrap.py","chrome_flow.py")
        for name in chosen:
            value=payload[name]
            require(len(value)<=32768,"WINDOWS_HELPER_BOUND")
            (Path(temp)/name).write_bytes(value)
        receipt={"schema":"viksale.qa73.native-input-materialization/v1","task_id":TASK,
                 "source_archive_sha256":SOURCE_SHA,"derived_archive_sha256":derived_sha,"overlay_pins":pins,
                 "application_files_changed":0,"workflow_commit":commit}
        dest.mkdir(parents=True,exist_ok=True)
        (dest/"QA73-NATIVE-INPUT-RECEIPT.json").write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        proc=subprocess.run([sys.executable,"-I",str(Path(temp)/"windows_flow.py"),str(derived),derived_sha],
                            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=1740)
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
