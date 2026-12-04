BOOTSTRAP_PINS = {'runtime/wsl_bootstrap.py': 'a28503b26d9a837e233091c8a0dd00c614d4c0948412a727facb87382e47e415', 'runtime/windows_http_bridge.py': '4907e90217889a723d43efd5eb71006e381ecb2780a65f092a4e42b074ceaf7d'}
ARCHIVE_SHA = 'db02c828e3eb9f9cfc038020b78b2e9f5c30be2135a4d91e1fc60a3e76e18a7b'
from pathlib import Path
import hashlib
import os
import sys

workspace = Path(os.environ["CLOUD_TASK_WORKSPACE"]).resolve(strict=True)
for relative, expected in BOOTSTRAP_PINS.items():
    body = (workspace / relative).read_bytes()
    if hashlib.sha256(body).hexdigest() != expected:
        print('{"status":"BLOCKED","reason":"BOOTSTRAP_PIN_MISMATCH"}')
        raise SystemExit(2)
sys.path.insert(0, str(workspace / "runtime"))
from windows_http_bridge import main
sys.argv = ["qa63-board-http", "--input-archive", str(workspace / "qa63-board-http-inputs.zip"), "--sha256", ARCHIVE_SHA]
raise SystemExit(main())
