"""Future QA66 acceptance: one unauthenticated GET and HEAD in the inbox runner.

Preparation does not execute this file or assign a new task ID. A later reviewed
manifest must supply QA66_TASK_ID and QA66_EXPECTED_STATUS=401. No redirects,
retries, cookies, credentials, route overrides or other endpoints are used.
"""
import hashlib
import http.client
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

TASK_ID = os.environ.get("QA66_TASK_ID", "")
HOST = "viksale-review-cc131013.tw1.ru"
PATH = "/account/api/overview"
URL = "https://" + HOST + PATH
TOTAL_BODY_LIMIT = 16384
GET_BODY_LIMIT = TOTAL_BODY_LIMIT - 1  # Reserve one raw octet to detect an illegal HEAD body.
SOCKET_TIMEOUT_SECONDS = 15
EXPECTED_JSON = {
    "error": {"code": "AUTH", "message": "Войдите в клиентский профиль", "details": {}}
}
PUBLIC_ERROR_CODES = frozenset({"AUTH", "UNAVAILABLE", "OVERVIEW_UNAVAILABLE"})


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def safe_exception_category(error):
    if isinstance(error, ssl.SSLCertVerificationError):
        return "TLS_CERTIFICATE_VERIFICATION_FAILED"
    if isinstance(error, ssl.SSLError):
        return "TLS_ERROR"
    if isinstance(error, (TimeoutError, socket.timeout)):
        return "TIMEOUT"
    if isinstance(error, socket.gaierror):
        return "DNS_ERROR"
    if isinstance(error, http.client.HTTPException):
        return "HTTP_PROTOCOL_ERROR"
    if isinstance(error, OSError):
        return "CONNECTION_OR_IO_ERROR"
    return "UNEXPECTED_ERROR_REDACTED"


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def invalid_constant(_):
        raise ValueError("non-JSON constant")

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid_constant)


def header_facts(response):
    # Header values (especially cookies and Location) never enter an artifact.
    types = response.headers.get_all("Content-Type", [])
    encodings = response.headers.get_all("Content-Encoding", [])
    lengths = response.headers.get_all("Content-Length", [])
    transfers = response.headers.get_all("Transfer-Encoding", [])
    media_type = types[0].split(";", 1)[0].strip().lower() if len(types) == 1 else None
    media_type_is_json = media_type == "application/json"
    identity_encoding = not encodings or (len(encodings) == 1 and encodings[0].strip().lower() == "identity")
    declared_length = None
    length_valid = not lengths
    if len(lengths) == 1 and re.fullmatch(r"[0-9]{1,12}", lengths[0].strip()):
        declared_length = int(lengths[0].strip())
        length_valid = True
    return {
        "content_type_classification": media_type if media_type in {"application/json", "text/html", "text/plain"} else "OTHER_OR_ABSENT",
        "content_type_is_application_json": media_type_is_json,
        "content_encoding_is_identity_or_absent": identity_encoding,
        "content_length_header_valid_or_absent": length_valid,
        "declared_content_length": declared_length,
        "content_length_header_present": bool(lengths),
        "transfer_encoding_classification": ("ABSENT" if not transfers else
                                             "CHUNKED" if len(transfers) == 1 and transfers[0].strip().lower() == "chunked" else
                                             "OTHER_OR_DUPLICATED"),
        "set_cookie_header_count": len(response.headers.get_all("Set-Cookie", [])),
        "redirect_location_header_present": bool(response.headers.get_all("Location", [])),
        "raw_header_values_saved": False,
    }


def get_body_framing(headers, returned_bytes, at_limit):
    transfer = headers["transfer_encoding_classification"]
    declared = headers["declared_content_length"]
    valid_length = headers["content_length_header_valid_or_absent"]
    if not valid_length or transfer == "OTHER_OR_DUPLICATED" or (transfer == "CHUNKED" and headers["content_length_header_present"]):
        return {"kind": "AMBIGUOUS_OR_UNSUPPORTED_HEADERS", "complete": False,
                "declared_length_matches_read": None}
    if at_limit:
        return {"kind": "BOUNDED_READ_LIMIT_REACHED", "complete": False,
                "declared_length_matches_read": None}
    if transfer == "CHUNKED":
        # A successful bounded _read_chunked returning fewer than requested
        # bytes reached the terminal chunk; a missing chunk raises IncompleteRead.
        return {"kind": "CHUNKED_COMPLETE", "complete": True,
                "declared_length_matches_read": None}
    if declared is not None:
        matches = returned_bytes == declared
        return {"kind": "CONTENT_LENGTH_COMPLETE" if matches else "PREMATURE_EOF_BEFORE_CONTENT_LENGTH",
                "complete": matches, "declared_length_matches_read": matches}
    return {"kind": "CLOSE_DELIMITED_EOF", "complete": True,
            "declared_length_matches_read": None}


def inspect_get_json(body):
    result = {"json_valid": False, "error_code_classification": None,
              "expected_error_json_exact_match": False, "verified_public_body_sha256": None}
    try:
        document = strict_json(body)
    except (ValueError, UnicodeError, RecursionError):
        return result
    result["json_valid"] = True
    code = document.get("error", {}).get("code") if isinstance(document, dict) and isinstance(document.get("error"), dict) else None
    result["error_code_classification"] = code if isinstance(code, str) and code in PUBLIC_ERROR_CODES else "OTHER_OR_ABSENT"
    result["expected_error_json_exact_match"] = document == EXPECTED_JSON
    # Only the already-known, public AUTH message is eligible for a body hash.
    # Unexpected response values and their hashes are never retained.
    if result["expected_error_json_exact_match"]:
        result["verified_public_body_sha256"] = sha(body)
    return result


def observe_once(method):
    require(method in {"GET", "HEAD"}, "QA66_METHOD_NOT_ALLOWED")
    result = {
        "method": method, "url": URL, "request_call_attempts": 0,
        "request_send_completed": False, "response_received": False,
        "status_code": None, "redirect_followed": False, "request_retries": 0,
        "authorization_sent": False, "cookie_sent": False,
        "body_octets_returned_to_probe": 0, "body_read_limit": GET_BODY_LIMIT if method == "GET" else 1,
        "body_observation_complete": False, "body_limit_reached": False,
        "head_body_octet_present": None, "raw_body_saved": False,
        "transport_error_category": None, "meets_401_contract": False,
        "started_at_utc": utc_now(),
    }
    started = time.monotonic()
    connection = response = None
    try:
        context = ssl.create_default_context()
        require(context.check_hostname is True and context.verify_mode == ssl.CERT_REQUIRED,
                "QA66_TLS_DEFAULT_VALIDATION_REQUIRED")
        # http.client does not follow redirects, manage cookies, consult proxy
        # environment variables, or automatically retry these requests.
        connection = http.client.HTTPSConnection(HOST, port=443, timeout=SOCKET_TIMEOUT_SECONDS, context=context)
        connection.set_debuglevel(0)
        result["request_call_attempts"] = 1
        connection.request(method, PATH, body=None,
                           headers={"Accept": "application/json", "Accept-Encoding": "identity", "Connection": "close"})
        result["request_send_completed"] = True
        response = connection.getresponse()
        result["response_received"] = True
        result["status_code"] = response.status
        result["headers"] = header_facts(response)
        if method == "GET":
            declared = result["headers"]["declared_content_length"]
            if declared is not None and declared > GET_BODY_LIMIT:
                result["body_limit_reached"] = True
                result["body_read_skipped_reason"] = "DECLARED_BODY_EXCEEDS_BOUNDED_READ"
            else:
                body = response.read(GET_BODY_LIMIT)
                result["body_octets_returned_to_probe"] = len(body)
                result["body_limit_reached"] = len(body) == GET_BODY_LIMIT
                result["body_framing"] = get_body_framing(result["headers"], len(body), result["body_limit_reached"])
                result["body_observation_complete"] = result["body_framing"]["complete"]
                result["json"] = inspect_get_json(body)
                result["meets_401_contract"] = (
                    response.status == 401 and result["body_observation_complete"]
                    and result["headers"]["content_type_is_application_json"]
                    and result["headers"]["content_encoding_is_identity_or_absent"]
                    and result["headers"]["content_length_header_valid_or_absent"]
                    and result["json"]["expected_error_json_exact_match"]
                )
        else:
            # HTTPResponse.read() suppresses a HEAD body by design. Inspect the
            # raw buffered stream instead, with at most ONE octet, after asking
            # the server to close the connection. EOF proves no trailing octet;
            # a timeout is UNKNOWN/failure, never a false empty-body PASS.
            require(response.fp is not None, "QA66_HEAD_STREAM_UNAVAILABLE")
            trailing = response.fp.read(1)
            result["body_octets_returned_to_probe"] = len(trailing)
            result["head_body_octet_present"] = bool(trailing)
            result["body_observation_complete"] = not trailing
            headers = result["headers"]
            transfer = headers["transfer_encoding_classification"]
            result["head_header_framing_valid"] = (
                headers["content_length_header_valid_or_absent"]
                and transfer in {"ABSENT", "CHUNKED"}
                and not (transfer == "CHUNKED" and headers["content_length_header_present"])
            )
            # HEAD may legitimately declare the GET representation length.
            # Validate unambiguous header syntax without comparing that length to zero.
            result["meets_401_contract"] = response.status == 401 and not trailing and result["head_header_framing_valid"]
    except Exception as error:
        result["transport_error_category"] = safe_exception_category(error)
    finally:
        if response is not None:
            response.close()
        if connection is not None:
            connection.close()
        result["duration_seconds"] = round(time.monotonic() - started, 3)
        result["finished_at_utc"] = utc_now()
    return result


def workflow_context():
    require(Path(__file__).name == "_cloud_task.py", "QA66_EXISTING_INBOX_RUNNER_ONLY")
    require(re.fullmatch(r"qa66-guest-http-[0-9]{8}-[0-9]{3}", TASK_ID)
            and TASK_ID != "qa66-guest-http-20261205-001", "QA66_NEW_ACCEPTANCE_TASK_ID_REQUIRED")
    mode = os.environ.get("QA66_EXPECTED_STATUS")
    require(mode == "401", "QA66_ACCEPTANCE_EXPECTED_STATUS_401_REQUIRED")
    artifacts_value = os.environ.get("CLOUD_TASK_ARTIFACTS")
    helpers_value = os.environ.get("CLOUD_SANDBOX_HELPERS")
    require(artifacts_value and helpers_value, "QA66_INBOX_CONTEXT_REQUIRED")
    artifacts = Path(artifacts_value).resolve()
    require(artifacts.name == "artifacts" and artifacts.parent.name == TASK_ID,
            "QA66_TASK_ARTIFACT_DIRECTORY_MISMATCH")
    source = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
    source_pin = os.environ.get("QA66_SOURCE_SHA256", "")
    require(re.fullmatch(r"[a-f0-9]{64}", source_pin) and sha(source) == source_pin,
            "QA66_REVIEWED_SOURCE_SHA256_MISMATCH")
    environment = {k: v for k, v in os.environ.items()
                   if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT"}}
    head = subprocess.run(["git", "-C", str(Path(helpers_value).resolve().parent), "rev-parse", "HEAD"],
                          env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
    require(head.returncode == 0, "QA66_CHECKOUT_COMMIT_UNAVAILABLE")
    commit = head.stdout.decode("ascii").strip()
    require(re.fullmatch(r"[a-f0-9]{40}", commit), "QA66_CHECKOUT_COMMIT_FORMAT")
    github_sha = os.environ.get("GITHUB_SHA")
    if github_sha:
        require(github_sha == commit, "QA66_WORKFLOW_CHECKOUT_COMMIT_MISMATCH")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[0-9]{1,24}", run_id):
        run_id = None
    artifacts.mkdir(parents=True, exist_ok=True)
    return artifacts, mode, source, commit, run_id


def write_artifacts(artifacts, result, source):
    result_name = "QA66-GUEST-HTTP-RESULT.json"
    report_name = "QA66-GUEST-HTTP-REPORT.md"
    source_name = "QA66-GUEST-HTTP-SOURCE.py"
    raw = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (artifacts / result_name).write_bytes(raw)
    (artifacts / source_name).write_bytes(source)
    rows = []
    for item in result["observations"]:
        json_match = item.get("json", {}).get("expected_error_json_exact_match")
        rows.append(f'| {item["method"]} | {item["status_code"]} | {json_match} | {item["body_octets_returned_to_probe"]} | {item["transport_error_category"] or "none"} |')
    report = "\n".join([
        "# ВикСейл — QA66: гостевой HTTP", "",
        f'Режим: **{result["mode"]}**. Результат: **{result["status"]}**.', "",
        f'Коммит workflow/checkout: `{result["workflow_commit"]}`.',
        f'Единственный адрес: `{URL}`.', "",
        "| Метод | HTTP | Точный JSON AUTH | Прочитано байт тела | Ошибка транспорта |",
        "| --- | ---: | --- | ---: | --- |", *rows, "",
        "Выполнено не более одного GET и одного HEAD; повторов и переходов по redirect нет. "
        "Cookie и Authorization не отправлялись, cookie не переносился между запросами. "
        "Значения заголовков и неожиданных ответов не сохранены. Для HEAD проверялся максимум один "
        "сырой байт после заголовков: отсутствие тела подтверждается EOF, таймаут не считается успехом.", "",
        "OBSERVE_BASELINE фиксирует наблюдение и не является приёмкой исправления. "
        "Только режим 401 и совпадение обоих контрактов дают PASS_GUEST_401. "
        "Ни один режим не подтверждает авторизованную сводку, источник статусов владельца, "
        "изоляцию БД, активность конкретного PHP-маршрута или готовность всего сайта.", "",
        "HTTP-проверка не развёртывает и не откатывает файлы. Сопоставление с квитанцией переноса "
        "и решение об откате выполняются отдельно. Обычная внутренняя обработка HTTP на сервере "
        "может включать журналирование и создание анонимной сессии; это не наблюдается данным клиентом.", "",
        "Сырой структурный результат: QA66-GUEST-HTTP-RESULT.json.", "",
    ]).encode("utf-8")
    (artifacts / report_name).write_bytes(report)
    manifest = {
        "schema": "viksale.qa66.guest-http-artifacts/v1", "task_id": TASK_ID,
        "workflow_commit": result["workflow_commit"], "status": result["status"],
        "files": [{"path": name, "bytes": len(data), "sha256": sha(data)}
                  for name, data in ((result_name, raw), (report_name, report), (source_name, source))],
    }
    (artifacts / "QA66-ARTIFACT-MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    artifacts, mode, source, commit, run_id = workflow_context()
    result = {
        "schema": "viksale.qa66.guest-http-result/v1", "task_id": TASK_ID,
        "status": "INCOMPLETE", "mode": mode, "expected_status": 401 if mode == "401" else None,
        "workflow_commit": commit, "github_run_id_env": run_id,
        "executed_source_normalized_sha256": sha(source),
        "workflow_task_result": "tasks/" + TASK_ID + "/result.json",
        "target_url": URL, "allowed_methods": ["GET", "HEAD"], "automatic_retries": 0,
        "redirects_allowed": False, "authentication_or_cookie_store": False,
        "total_body_octet_limit": TOTAL_BODY_LIMIT, "socket_timeout_seconds": SOCKET_TIMEOUT_SECONDS,
        "tls_default_certificate_and_hostname_validation": True,
        "expected_get_json": EXPECTED_JSON, "observations": [],
        "guest_acceptance_attempted": mode == "401", "guest_acceptance_pass": False,
        "production_ready": False, "deployed_file_hashes_verified_by_http": False,
        "active_php_routing_confirmed": False, "authorized_owner_overview_tested": False,
        "client_deployment_or_sql_or_key_operations": 0, "started_at_utc": utc_now(),
    }
    write_artifacts(artifacts, result, source)
    # These are the only two request call sites; the second connection has no
    # cookie or credential state from the first. There is no retry loop.
    result["observations"].append(observe_once("GET"))
    write_artifacts(artifacts, result, source)
    result["observations"].append(observe_once("HEAD"))
    total_body = sum(item["body_octets_returned_to_probe"] for item in result["observations"])
    require(total_body <= TOTAL_BODY_LIMIT, "QA66_TOTAL_BODY_LIMIT")
    result["total_body_octets_returned_to_probe"] = total_body
    result["request_call_attempts"] = sum(item["request_call_attempts"] for item in result["observations"])
    observations_completed = all(item["response_received"] and item["transport_error_category"] is None
                                 for item in result["observations"])
    contract = all(item["meets_401_contract"] for item in result["observations"])
    result["both_responses_observed_without_transport_error"] = observations_completed
    result["both_observations_meet_401_contract"] = contract
    result["guest_acceptance_pass"] = observations_completed and contract
    result["status"] = "PASS_GUEST_401" if result["guest_acceptance_pass"] else "FAIL_GUEST_401"
    exit_code = 0 if result["guest_acceptance_pass"] else 1
    result["finished_at_utc"] = utc_now()
    result["exit_code"] = exit_code
    write_artifacts(artifacts, result, source)
    print(json.dumps({"task_id": TASK_ID, "mode": mode, "status": result["status"],
                      "workflow_commit": commit, "guest_acceptance_pass": result["guest_acceptance_pass"],
                      "http_statuses": [item["status_code"] for item in result["observations"]],
                      "production_ready": False}, separators=(",", ":")))
    return exit_code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        reason = str(error) if isinstance(error, RuntimeError) and re.fullmatch(r"QA66_[A-Z0-9_]+", str(error)) else safe_exception_category(error)
        print(json.dumps({"status": "QA66_TASK_INCOMPLETE", "reason": reason,
                          "guest_acceptance_pass": False, "production_ready": False}, separators=(",", ":")))
        sys.exit(2)
