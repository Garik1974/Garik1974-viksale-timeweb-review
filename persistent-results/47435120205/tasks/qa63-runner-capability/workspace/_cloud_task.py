"""QA63: inspect the disposable Actions runner; no site calls or database access."""
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

def command(args, encoding='utf-8'):
    try:
        run = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        out = run.stdout.decode(encoding, errors='replace').replace('\x00', '').strip()
        err = run.stderr.decode(encoding, errors='replace').replace('\x00', '').strip()
        return {'exit_code':run.returncode,'stdout':out[:2500],'stderr':err[:1500]}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {'error_type':type(exc).__name__}

result = {'scope':'Disposable GitHub runner capability inspection only',
          'os':platform.system(),'python':platform.python_version(),
          'site_requests':0,'database_connections':0,'software_installed':False,
          'business_http_test_executed':False,'tools':{}}
for name in ('php','mysql','mysqld','wsl.exe'):
    exe = shutil.which(name)
    entry = {'found':exe is not None}
    if exe:
        entry['path'] = exe
        if name == 'php':
            entry['version'] = command([exe,'-n','-r','echo PHP_VERSION;'])
        elif name == 'wsl.exe':
            entry['distributions'] = command([exe,'--list','--quiet'],'utf-16-le')
            entry['status'] = command([exe,'--status'],'utf-16-le')
        else:
            entry['version'] = command([exe,'--version'])
    result['tools'][name] = entry
out = Path(os.environ['CLOUD_TASK_ARTIFACTS']) / 'runner-capability.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('QA63_RUNNER_CAPABILITY_OBSERVED; BUSINESS_HTTP_NOT_RUN')
