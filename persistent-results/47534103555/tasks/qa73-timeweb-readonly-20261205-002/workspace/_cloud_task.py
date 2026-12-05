"""Diagnose the documented handler client without exposing key or configured host.

At most one read-only handler_capabilities_v2 request, only to the exact target.
No native connection/config reads, PHP execution, database query, site write or mail.
"""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import sys
from urllib.parse import urlsplit
import urllib.request
import urllib.error

sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient, domain_from_api_key

ORIGIN = 'https://viksale-review-cc131013.tw1.ru'
TARGET_HOST = urlsplit(ORIGIN).hostname
SAFE_VALUE_ERRORS = {
    'The per-site API key must be a string.': 'API_KEY_TYPE_INVALID',
    'The per-site API key must contain three segments: 64-hex, Base64 domain, 64-hex.': 'API_KEY_THREE_SEGMENT_FORMAT_INVALID',
    'The middle API-key segment must be standard Base64 containing an ASCII DNS hostname.': 'API_KEY_MIDDLE_SEGMENT_ENCODING_INVALID',
    'The hostname embedded in the API key is not a valid lowercase DNS domain.': 'API_KEY_HOSTNAME_FORMAT_INVALID',
    'A non-empty per-site API key is required.': 'API_KEY_MISSING_OR_EMPTY',
    'SITE_HANDLER_TIMEOUT_SECONDS must be an integer.': 'ENV_TIMEOUT_NOT_INTEGER',
    'timeout_seconds must be an integer from 1 to 300.': 'ENV_TIMEOUT_OUT_OF_RANGE',
    'base_url must be an absolute URL with a hostname.': 'BASE_URL_NOT_ABSOLUTE',
    'base_url must not contain credentials, query parameters or a fragment.': 'BASE_URL_FORBIDDEN_COMPONENTS',
    'base_url must contain only the site origin; handler path is fixed to /cloud-agent/handler.php.': 'BASE_URL_NOT_ORIGIN_ONLY',
    'The PHP handler must use HTTPS. HTTP is allowed only for loopback tests.': 'BASE_URL_NOT_HTTPS',
}


def safe_value_error(exc):
    value = str(exc)
    if value in SAFE_VALUE_ERRORS:
        return SAFE_VALUE_ERRORS[value]
    # This constructor error embeds the key's host: classify, never retain it.
    if value.startswith('base_url hostname must match the domain embedded in the API key ('):
        return 'BASE_URL_KEY_HOST_MISMATCH'
    return 'UNCLASSIFIED_CLIENT_VALUE_ERROR'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirect must not forward the site key or create a second request.
        raise urllib.error.HTTPError(req.full_url, code, 'REDIRECT_NOT_FOLLOWED', headers, fp)


def require(value, label):
    if not value:
        raise RuntimeError(label)


def safe_text(value, pattern):
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


report = {
    'schema': 'viksale.qa73.timeweb-readonly-runtime/v2', 'origin': ORIGIN,
    'observed_utc': datetime.now(timezone.utc).isoformat(), 'status': 'BLOCKED',
    'phase': 'CLIENT_LOCAL_DIAGNOSTICS', 'requests': [], 'request_attempt_count': 0,
    'metadata_observation': 'BLOCKED', 'credentials_emitted': False,
    'key_or_config_hostnames_emitted': False, 'api_key_environment_present': 'SITE_HANDLER_API_KEY' in os.environ,
    'api_key_nonempty': bool(os.environ.get('SITE_HANDLER_API_KEY', '').strip()),
    'api_key_format_valid': False, 'api_key_matches_exact_target': False,
    'endpoint_matches_exact_target': False,
    'business_rows_requested': False, 'database_queries_requested': False,
    'temporary_php_uploaded': False, 'site_files_write_requested': False,
    'site_database_write_requested': False, 'mail_send_requested': False,
    'protected_config_content_requested': False, 'native_application_bindings_observed': False,
    'closed_mail_route_observed': False,
    'limits': [
        'API key validity is structural only; server authentication is observed only if the metadata request succeeds.',
        'Handler capability metadata is not evidence of Board/shop/background native DB identity or grant scope.',
        'Handler capability metadata is not evidence of a test-only MTA receiver or absence of external forwarding.',
        'No execute_php, native factory invocation, DB query, configuration-file read, site write or mail call.'
    ],
    'missing_facts': [
        'Board and shop web-PHP effective native schema/principal and resolved complete grant scope.',
        'Every background producer/scheduler entrypoint and its actual connection identity.',
        'Web-PHP native mail route to a test-only receiver without external relay, forwarding or fallback.'
    ],
}
try:
    require(report['api_key_nonempty'], 'API_KEY_MISSING_OR_EMPTY')
    key_host = domain_from_api_key(os.environ.get('SITE_HANDLER_API_KEY', ''))
    report['api_key_format_valid'] = True
    report['api_key_matches_exact_target'] = key_host == TARGET_HOST
    del key_host
    require(report['api_key_matches_exact_target'], 'API_KEY_TARGET_HOST_MISMATCH')
    report['phase'] = 'CLIENT_FROM_ENVIRONMENT'
    api = SiteFilesApiClient.from_environment()
    endpoint = urlsplit(api.transport.endpoint)
    report['endpoint_matches_exact_target'] = (
        endpoint.scheme == 'https' and endpoint.hostname == TARGET_HOST and endpoint.port in (None, 443)
        and endpoint.path == '/cloud-agent/handler.php' and not endpoint.username and not endpoint.password
        and not endpoint.query and not endpoint.fragment)
    del endpoint
    require(report['endpoint_matches_exact_target'], 'TARGET_ENDPOINT_MISMATCH')
    # Keep the existing documented client method. Disable redirects only in this task.
    urllib.request.install_opener(urllib.request.build_opener(NoRedirect()))
    report['phase'] = 'HANDLER_CAPABILITIES_REQUEST'
    report['request_attempt_count'] = 1
    report['requests'].append({'operation': 'handler_capabilities_v2', 'endpoint': ORIGIN + '/cloud-agent/handler.php'})
    value = api.transport.handler_capabilities()
    caps = value.get('capabilities', {})
    require(value.get('ok') is True and isinstance(caps, dict), 'CAPABILITIES_RESPONSE_INVALID')
    php = caps.get('php', {})
    features = caps.get('features', {})
    handler = caps.get('handler', {})
    require(all(isinstance(x, dict) for x in (php, features, handler)), 'CAPABILITIES_RESPONSE_INVALID')
    limits = php.get('limits', {})
    require(isinstance(limits, dict), 'CAPABILITIES_RESPONSE_INVALID')
    report['handler'] = {
        'name': safe_text(handler.get('name'), r'[A-Za-z0-9 _.-]{1,80}'),
        'version': safe_text(handler.get('version'), r'[0-9][A-Za-z0-9.+_-]{0,40}')}
    report['handler_web_php'] = {
        'version': safe_text(php.get('version'), r'[0-9][A-Za-z0-9.+_-]{0,40}'),
        'sapi': safe_text(php.get('sapi'), r'[a-z0-9_-]{1,40}'),
        'open_basedir_configured': limits.get('open_basedir_configured') if type(limits.get('open_basedir_configured')) is bool else None}
    report['handler_advertised_features'] = {name: features.get(name) if type(features.get(name)) is bool else None
        for name in ('file_api', 'database', 'database_write', 'database_idempotency')}
    report['metadata_observation'] = 'PASS'
    report['phase'] = 'COMPLETE_METADATA_ONLY'
    report['application_connection_equivalence_proven'] = False
except ValueError as exc:
    report.update(exception_class='ValueError', reason=safe_value_error(exc))
except Exception as exc:
    report['exception_class'] = type(exc).__name__ if type(exc).__name__ in ('RuntimeError', 'SiteHandlerError', 'AttributeError') else 'OTHER'
    safe_runtime = {'API_KEY_MISSING_OR_EMPTY', 'API_KEY_TARGET_HOST_MISMATCH', 'TARGET_ENDPOINT_MISMATCH', 'CAPABILITIES_RESPONSE_INVALID'}
    report['reason'] = str(exc) if type(exc) is RuntimeError and str(exc) in safe_runtime else 'DOCUMENTED_METADATA_REQUEST_UNAVAILABLE'
    status = getattr(exc, 'http_status', None)
    if type(status) is int and 100 <= status <= 599:
        report['http_status'] = status
dest = Path(os.environ['CLOUD_TASK_ARTIFACTS'])
dest.mkdir(parents=True, exist_ok=True)
(dest / 'QA73-TIMEWEB-READONLY-002.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'metadata_observation': report['metadata_observation'],
                  'phase': report['phase'], 'reason': report.get('reason'),
                  'request_attempt_count': report['request_attempt_count'],
                  'site_writes_requested': False, 'mail_send_requested': False}, separators=(',', ':')))
