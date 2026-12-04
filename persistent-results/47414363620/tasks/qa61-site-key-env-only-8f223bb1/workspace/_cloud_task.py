import json
import os
from pathlib import Path

result = {
    "name": "SITE_HANDLER_API_KEY",
    "configured": bool(os.environ.get("SITE_HANDLER_API_KEY", "")),
    "no_site_writes": True,
}
encoded = json.dumps(result, ensure_ascii=False, sort_keys=True)
output = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
output.mkdir(parents=True, exist_ok=True)
(output / "site-key-env-availability.json").write_text(encoded + "\n", encoding="utf-8")
print(encoded)
