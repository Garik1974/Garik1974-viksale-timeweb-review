"""Prepare an explicit safe Git checkpoint inventory; no network or application run."""
import base64
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFIX = "reviews/qa68-native-mail-20261205/"
FILES = [
    "VikSale-QA68-RESULT.md", "CHECKPOINT.json", "ACTIONS-COMPLETION.json",
    "ARTIFACT-VERIFICATION.json", "DISPATCH-RECEIPT.json",
    "INPUT-PREPARATION-RECEIPT.json", "PERSISTENCE_MANIFEST.json",
    "host-readiness/README.md", "host-readiness/SOURCE-PROVENANCE.json",
    "host-readiness/TIMEWEB-SECURITY-METADATA.json",
    "host-readiness/TIMEWEB-SECURITY-METADATA-provenance.json",
    "host-readiness/native_security_metadata.py", "host-readiness/security_metadata_functions.php",
    "host-change-plan/README.md", "host-change-plan/ROLLBACK-DESIGN.md",
    "host-change-plan/PREPARATION-RECEIPT.json", "host-change-plan/plan_host_change.py",
    "host-change-plan/TIMEWEB-HOST-CHANGE-PLAN.json",
    "host-change-plan/TIMEWEB-HOST-CHANGE-PLAN-provenance.json",
    "review/QA68-ACTUAL-RESULT-REVIEW.json", "review/QA68-BRIDGE-SOURCE-REVIEW.json",
    "review/QA68-HARNESS-SOURCE-REVIEW.json", "review/QA68-HOST-CHANGE-PLAN-SOURCE-REVIEW.json",
    "review/QA68-HOST-CHANGE-PLAN-ACTUAL-REVIEW.json",
    "review/QA68-HOST-METADATA-ROOT-SOURCE-REVIEW.json", "review/QA68-MAIL-CANDIDATE-SOURCE-REVIEW.json",
    "review/QA68-SECURITY-METADATA-INTERPRETATION.json", "review/QA68-SOURCE-PACKAGE-SCAN.json",
    "candidate/README.md", "candidate/candidate-manifest.json", "candidate/source.patch",
    "candidate/rollback-plan.json", "candidate/integration/INTEGRATION.md",
    "candidate/private/customer-mail/CustomerLoginMail.php", "candidate/rollback/ROLLBACK.md",
    "candidate/rollback/customer-mail.reverse.patch", "finish_report.py", "verify_artifacts.py",
    "prepare_publication.py",
]
PATTERNS = {
    "private_key": rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "github_token": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
    "aws_key": rb"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "signed_download": rb"(?i)(?:X-Amz-Signature|X-Goog-Signature|[?&]sig)=[a-zA-Z0-9%+/]{12,}",
    "literal_password": rb"(?i)(?:password|passwd|smtp_pass|api_key)\s*['\"]?\s*(?:=>|=|:)\s*['\"][^'\"\s]{12,}['\"]",
}


def main():
    assert len(FILES) == len(set(FILES))
    inventory = []
    payload = []
    findings = []
    emails = []
    for name in FILES:
        path = ROOT / name
        assert path.is_file() and not path.is_symlink(), name
        assert not name.endswith('.log') and name != 'artifact-download-private.json'
        data = path.read_bytes()
        data.decode('utf-8')
        for label, pattern in PATTERNS.items():
            if re.search(pattern, data):
                findings.append({'path': name, 'class': label})
        # Report locations only; never export a discovered address value.
        if re.search(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", data):
            emails.append(name)
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        entry = {'path': PREFIX + name, 'source': name, 'bytes': len(data),
                 'sha256': hashlib.sha256(data).hexdigest(), 'git_blob_sha': blob}
        inventory.append(entry)
        payload.append({**entry, 'content_base64': base64.b64encode(data).decode('ascii')})
    scan = {'schema': 'viksale.qa68.checkpoint-publication-scan/v1',
            'status': 'PASS_BOUNDED_EXPLICIT_INVENTORY_SCAN' if not findings and not emails else 'REVIEW_REQUIRED',
            'explicit_source_file_count': len(FILES), 'patterns': list(PATTERNS),
            'findings': findings, 'email_pattern_file_locations': emails,
            'private_host_configs_included': False, 'live_record_exports_included': False,
            'host_or_runtime_logs_included': False, 'signed_download_receipt_included': False,
            'scope': 'Explicit reviewed source, sanitized metadata and result receipts; bounded patterns are not a universal detector.'}
    (ROOT / 'PUBLICATION-SCAN.json').write_text(json.dumps(scan, ensure_ascii=False, indent=2) + '\n')
    if findings or emails:
        print(json.dumps(scan, ensure_ascii=False))
        raise SystemExit(2)
    scan_data = (ROOT / 'PUBLICATION-SCAN.json').read_bytes()
    scan_blob = hashlib.sha1(b'blob ' + str(len(scan_data)).encode() + b'\0' + scan_data).hexdigest()
    scan_entry = {'path': PREFIX + 'PUBLICATION-SCAN.json', 'source': 'PUBLICATION-SCAN.json',
                  'bytes': len(scan_data), 'sha256': hashlib.sha256(scan_data).hexdigest(), 'git_blob_sha': scan_blob}
    inventory.append(scan_entry)
    payload.append({**scan_entry, 'content_base64': base64.b64encode(scan_data).decode('ascii')})
    (ROOT / 'PUBLICATION-INVENTORY.json').write_text(json.dumps({'files': inventory}, ensure_ascii=False, indent=2) + '\n')
    (ROOT / 'publication-payload.json').write_text(json.dumps(payload))
    print(json.dumps({'status': scan['status'], 'files': len(inventory),
                      'bytes': sum(x['bytes'] for x in inventory),
                      'protected_or_private_material_included': False}))


if __name__ == '__main__':
    main()
