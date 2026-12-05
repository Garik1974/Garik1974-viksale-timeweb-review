"""One documented read-only capability request; no native factories are executed."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient

origin = 'https://viksale-review-cc131013.tw1.ru'
report = {
    'schema': 'viksale.qa73.timeweb-readonly-runtime/v1',
    'origin': origin,
    'observed_utc': datetime.now(timezone.utc).isoformat(),
    'status': 'BLOCKED',
    'mode': 'documented handler_capabilities_v2 read-only metadata',
    'requests': [],
    'business_rows_requested': False,
    'database_queries_requested': False,
    'temporary_php_uploaded': False,
    'site_files_write_requested': False,
    'site_database_write_requested': False,
    'mail_send_requested': False,
    'protected_config_content_requested': False,
    'credentials_emitted': False,
    'native_application_bindings_observed': False,
    'closed_mail_route_observed': False,
    'limits': [
        'The handler runtime is not proof of the Board or shop native factory bindings.',
        'The documented capability response does not return native DB principal/grant scope or MTA routing.',
        'execute_php writes a temporary script and was excluded by the current no-write instruction.'
    ],
    'missing_facts': [
        'Board web-PHP native client and security writer: effective selected schema/principal and resolved grant patterns.',
        'Shop web-PHP config/shop.php native connection: effective selected schema/principal and complete grant scope.',
        'Background producer/scheduler coverage and actual connection identity for every active entrypoint.',
        'Web-PHP customer/staff mail transport to a test-only receiver with recipient restriction and no external relay, forwarding or fallback.'
    ],
}
try:
    api = SiteFilesApiClient.from_environment()
    endpoint = api.transport.endpoint
    if urlsplit(endpoint).scheme != 'https' or urlsplit(endpoint).hostname != urlsplit(origin).hostname:
        raise RuntimeError('TARGET_ORIGIN_MISMATCH')
    report['requests'].append({'operation': 'handler_capabilities_v2', 'endpoint': origin + '/cloud-agent/handler.php'})
    value = api.handler_capabilities()
    caps = value.get('capabilities', {})
    if value.get('ok') is not True or not isinstance(caps, dict):
        raise RuntimeError('CAPABILITIES_RESPONSE_INVALID')
    php = caps.get('php', {})
    features = caps.get('features', {})
    report['metadata_observation'] = 'PASS'
    report['handler'] = {'name': caps.get('handler', {}).get('name'), 'version': caps.get('handler', {}).get('version')}
    report['handler_web_php'] = {
        'version': php.get('version'), 'sapi': php.get('sapi'),
        'extensions': php.get('extensions', {}),
        'open_basedir_configured': php.get('limits', {}).get('open_basedir_configured'),
    }
    report['handler_advertised_features'] = {name: features.get(name) for name in (
        'file_api', 'database', 'database_write', 'database_idempotency')}
    report['application_connection_equivalence_proven'] = False
except Exception as exc:
    report['metadata_observation'] = 'BLOCKED'
    report['exception_class'] = type(exc).__name__
    if isinstance(exc, RuntimeError) and str(exc) in {'TARGET_ORIGIN_MISMATCH', 'CAPABILITIES_RESPONSE_INVALID'}:
        report['reason'] = str(exc)
    else:
        report['reason'] = 'DOCUMENTED_METADATA_REQUEST_UNAVAILABLE'
dest = Path(os.environ['CLOUD_TASK_ARTIFACTS'])
dest.mkdir(parents=True, exist_ok=True)
(dest / 'QA73-TIMEWEB-READONLY.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'metadata_observation': report['metadata_observation'],
                  'site_writes_requested': False, 'mail_send_requested': False}, separators=(',', ':')))
