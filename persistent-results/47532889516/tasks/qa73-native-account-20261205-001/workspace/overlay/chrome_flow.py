"""Fresh Chrome, TLS tunnel to the owned Apache only, real browser controls."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import select
import socket
import socketserver
import sys
import tempfile
import threading
from urllib.parse import urlsplit

HOST = "viksale-review-cc131013.tw1.ru"
ORIGIN = "https://" + HOST
HOME_SHA = "9fd61576f1a76ff5c8a3dcc5fe7c2c30e62f21659d755de7fd6dfa9f6644ad86"


def require(value, label):
    if not value:
        raise RuntimeError(label)


def ipc_read(limit=8192):
    raw = sys.stdin.buffer.readline(limit + 1)
    require(0 < len(raw) <= limit and raw.endswith(b"\n"), "CHROME_PRIVATE_INPUT_BOUND")
    return json.loads(raw)


def emit(frame):
    print(json.dumps(frame, separators=(",", ":"), ensure_ascii=True), flush=True)


class Tunnel(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, apache_port):
        self.apache_port = apache_port
        self.accepted = 0
        self.denied = 0
        super().__init__(("127.0.0.1", 0), TunnelConnection)


class TunnelConnection(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            raw = b""
            while b"\r\n\r\n" not in raw and len(raw) < 8192:
                part = self.request.recv(4096)
                if not part:
                    return
                raw += part
            end = raw.find(b"\r\n\r\n")
            first = raw.split(b"\r\n", 1)[0].split(b" ")
            target = HOST.encode("ascii") + b":443"
            if end < 0 or first not in ([b"CONNECT", target, b"HTTP/1.1"], [b"CONNECT", target, b"HTTP/1.0"]):
                self.server.denied += 1
                self.request.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                return
            with socket.create_connection(("127.0.0.1", self.server.apache_port), timeout=5) as upstream:
                self.server.accepted += 1
                self.request.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                if raw[end + 4:]:
                    upstream.sendall(raw[end + 4:])
                sockets = {self.request: upstream, upstream: self.request}
                total = 0
                while total < 12 * 1024 * 1024:
                    available = select.select(list(sockets), [], [], 28)[0]
                    if not available:
                        break
                    for source in available:
                        block = source.recv(65536)
                        if not block:
                            return
                        total += len(block)
                        sockets[source].sendall(block)
        except OSError:
            self.request.close()


def check_json(response, predicate, label):
    require(response.status == 200 and predicate(response.json()), label)


def run(frame, report):
    from importlib.metadata import version
    from playwright.sync_api import sync_playwright, expect
    report['playwright_version'] = version('playwright')
    require(type(frame["port"]) is int and 1024 <= frame["port"] <= 65535
            and re.fullmatch(r"[A-Za-z0-9+/]{43}=", frame["spki"])
            and frame["recipient"] == "qa31-author@board.example.test", "CHROME_READY_FRAME")
    source_assets = {urlsplit(value).path for value in frame["asset_cases"]}
    require(len(source_assets) == 9, "CHROME_EXPECTED_ASSET_COUNT")
    tunnel = Tunnel(frame["port"])
    worker = threading.Thread(target=tunnel.serve_forever, daemon=True)
    worker.start()
    try:
        with tempfile.TemporaryDirectory(prefix="qa72-chrome-owned-") as profile_dir, sync_playwright() as pw:
            profile = Path(profile_dir)
            (profile / "Default").mkdir()
            (profile / "Default/Preferences").write_text('{"net":{"network_prediction_options":2}}', encoding="utf-8")
            browser = pw.chromium.launch_persistent_context(str(profile), channel="chrome", headless=True,
                proxy={"server": f"http://127.0.0.1:{tunnel.server_address[1]}", "bypass": "<-loopback>"},
                args=["--disable-background-networking", "--disable-component-update", "--disable-quic",
                      "--disable-domain-reliability", "--disable-sync", "--no-first-run", "--no-default-browser-check",
                      "--dns-prefetch-disable", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                      "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                      "--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication",
                      "--ignore-certificate-errors-spki-list=" + frame["spki"]],
                service_workers="block", accept_downloads=False, viewport={"width":1280,"height":900}, timeout=18000)
            report["chrome_version"] = browser.browser.version
            try:
                page = browser.pages[0]
                page.set_default_timeout(12000)
                requests, asset_statuses, overview, account_documents = [], {}, [], []

                def response(item):
                    url = urlsplit(item.url)
                    if url.hostname == HOST:
                        if url.path in source_assets:
                            asset_statuses[url.path] = item.status
                        if url.path == "/account/api/overview":
                            overview.append(item)
                        if item.request.resource_type == "document":
                            requests.append(item.status)
                            if url.path == '/account/' and item.status == 200:
                                account_documents.append(item)

                page.on("response", response)
                # QA72 already accepted the actual storefront login button.
                # Create one fresh synthetic session only to reach this continuation.
                report["phase"] = "FIXTURE_SESSION_SETUP_NATIVE_FORM"
                report["qa72_home_button_repeated"] = False
                native_doc = page.goto(ORIGIN + "/account/login", wait_until="domcontentloaded")
                native_body = native_doc.body()
                require(len(native_body) <= 524288, "NATIVE_FORM_BODY_BOUND")
                report["native_form_diagnostic"] = {
                    "status": native_doc.status, "mime": native_doc.header_value("content-type"),
                    "body_bytes": len(native_body),
                    "html_document": bool(re.search(rb"<!doctype\s+html|<html(?:\s|>)", native_body, re.I)),
                    "native_shell_in_response": b"client-login-header" in native_body,
                    "native_widget_in_response": bool(re.search(rb"\bdata-vse(?:\s|>|=)", native_body)),
                    "csrf_meta_tag_in_response": bool(re.search(rb"<meta\s+name=[\"']csrf-token[\"']", native_body, re.I)),
                    "native_script_in_response": b"/account/assets/vs-enter.min.js" in native_body,
                    "demo_login_title_in_response": b"(\xd0\xb4\xd0\xb5\xd0\xbc\xd0\xbe)" in native_body,
                }
                del native_body
                require(native_doc.status == 200, "NATIVE_FORM_NOT_OPENED")
                page.wait_for_url(ORIGIN + "/account/login", wait_until="domcontentloaded")
                page.wait_for_load_state("domcontentloaded")
                report["native_form_diagnostic"]["title_class"] = (
                    "VIKSALE_NATIVE_LOGIN" if re.match(r"^Вход(?:\s|$)", page.title()) and "ВикСейл" in page.title()
                    else "OTHER_TITLE")
                csrf_meta = page.locator('meta[name="csrf-token"]')
                widget = page.locator('[data-vse]')
                try:
                    csrf_meta.wait_for(state="attached", timeout=10000)
                    widget.wait_for(state="attached", timeout=10000)
                finally:
                    report["native_form_diagnostic"]["csrf_meta_dom_count"] = csrf_meta.count()
                    report["native_form_diagnostic"]["native_widget_dom_count"] = widget.count()
                require(csrf_meta.count() == 1 and widget.count() == 1, "NATIVE_FORM_OR_CSRF_MISSING_AFTER_DOM_LOAD")
                report["native_form_status"] = native_doc.status
                email = page.locator('[data-f="id"]')
                email.fill(frame["recipient"])
                page.locator('[data-f="privacy"]').check()
                report["phase"] = "NATIVE_SEND"
                with page.expect_response(lambda item: urlsplit(item.url).path == "/account/api/enter/send"
                                          and item.request.method == "POST") as send_wait:
                    page.locator('[data-f="go1"]').click()
                sent = send_wait.value
                sent_raw = sent.body()
                require(len(sent_raw) <= 16384, "NATIVE_SEND_RESPONSE_LIMIT")
                sent_mime = (sent.header_value("content-type") or "").split(";", 1)[0].lower()
                sent_data = json.loads(sent_raw) if sent_mime == "application/json" and sent_raw else {}
                sent_data = sent_data if isinstance(sent_data, dict) else {}
                safe_errors = {"SEND_FAILED", "UNAVAILABLE", "BAD_INPUT", "CONSENT_REQUIRED", "CSRF", "NO_CODE",
                               "RATE_LIMIT", "ALREADY_LOGGED", "REGISTRATION_UNAVAILABLE", "BAD_JSON", "INVALID_EMAIL",
                               "INVALID_LOGIN", "LOGIN_DISABLED", "MAIL_UNAVAILABLE", "HOST_MISMATCH"}
                err = sent_data.get("error")
                err = err.get("code") if isinstance(err, dict) else None
                request_headers = sent.request.all_headers()
                post = sent.request.post_data_json
                post = post if isinstance(post, dict) else {}
                report["native_send_diagnostic"] = {"status": sent.status, "mime": sent_mime, "body_bytes": len(sent_raw),
                    "allowlisted_error": err if err in safe_errors else ("OTHER" if err is not None else None),
                    "same_origin": request_headers.get("origin") == ORIGIN,
                    "csrf_header_present": len(request_headers.get("x-csrf-token", "")) == 64,
                    "session_cookie_header_present": "vs_client_full_preview=" in request_headers.get("cookie", ""),
                    "synthetic_email_match": post.get("login") == frame["recipient"], "privacy_true": post.get("privacy") is True,
                    "path_exact": urlsplit(sent.url).path == "/account/api/enter/send" and not urlsplit(sent.url).query}
                del sent_raw, request_headers, post
                require(sent.status == 200 and sent_data.get("sent") is True and sent_data.get("channel") == "email",
                        "NATIVE_SEND_NOT_ACCEPTED")
                del sent_data
                report["native_send_status"] = sent.status
                report["phase"] = "CLOSED_RECEIVER_CODE"
                emit({"event": "OTP_REQUEST"})
                reply = ipc_read(512)
                require(reply.get("event") == "OTP" and re.fullmatch(r"[0-9]{6}", reply.get("code", "")), "OWNED_OTP_INVALID")
                report["phase"] = "OTP_FIELD_READY"
                code_input = page.locator('[data-f="code"]')
                code_input.wait_for(state="visible")
                report["phase"] = "OTP_AUTOSUBMIT_NETWORK"
                # The exact checked-in native JS calls re() on the sixth digit.
                # Its response can immediately navigate, so don't query the old
                # form or read its expiring response body after filling the field.
                with page.expect_response(lambda item: urlsplit(item.url).path == "/account/api/enter/check"
                                          and item.request.method == "POST") as check_wait:
                    code_input.fill(reply["code"])
                del reply
                checked = check_wait.value
                report["native_check_status"] = checked.status
                require(checked.status == 200, "NATIVE_CHECK_HTTP_STATUS")
                report["phase"] = "NATIVE_ACCOUNT_NAVIGATION"
                page.wait_for_url(ORIGIN + "/account/", wait_until="domcontentloaded")
                report["account_url_exact"] = urlsplit(page.url).path == "/account/" and not urlsplit(page.url).query
                require(report["account_url_exact"], "NATIVE_ACCOUNT_URL")
                report["phase"] = "NATIVE_ACCOUNT_WIDGET_VISIBLE"
                widget = page.locator('#vslOverview')
                widget.wait_for(state="visible")
                report["account_widget_count"] = widget.count()
                require(report["account_widget_count"] == 1, "NATIVE_WIDGET_NOT_UNIQUE")
                report["phase"] = "NATIVE_ACCOUNT_LOGOUT_CONTROL_VISIBLE"
                logout_form = page.locator('form[action="/account/logout"]')
                logout_form.wait_for(state="visible")
                report["logout_form_count"] = logout_form.count()
                require(report["logout_form_count"] == 1, "NATIVE_LOGOUT_FORM_NOT_UNIQUE")
                require(account_documents, "NATIVE_ACCOUNT_DOCUMENT_NOT_OBSERVED")
                csp = account_documents[-1].header_value('content-security-policy') or ''
                require(0 < len(csp) <= 2048, "NATIVE_ACCOUNT_CSP_BOUND")
                report["account_document"] = {"status": account_documents[-1].status,
                    "content_security_policy": csp,
                    "native_shell_visible": page.locator('.client-header.lk-header').is_visible()}
                report["phase"] = "REPRODUCE_QA72_WAIT_FOR_FUNCTION"
                legacy = {"source": "chrome_flow.py:229 in QA72 input",
                          "operation": "page.wait_for_function",
                          "expression": "document.querySelector('#vslOverview') && !document.querySelector('.vsl-skel')"}
                report["qa72_exception_reproduction"] = legacy
                try:
                    page.wait_for_function(legacy["expression"], timeout=12000)
                    legacy.update(status="PASS", historical_error_reproduced=False)
                except Exception as exc:
                    message = str(exc)
                    legacy.update(status="FAIL", historical_error_reproduced=True,
                                  exception_type=type(exc).__name__,
                                  exception_message_sha256=hashlib.sha256(message.encode()).hexdigest())
                    csp_eval = ('unsafe-eval' in message and
                                ('Content Security Policy' in message or 'Content-Security-Policy' in message))
                    legacy["csp_eval_rejected"] = csp_eval
                    if csp_eval:
                        legacy["cause"] = "PLAYWRIGHT_STRING_EVALUATION_REJECTED_BY_NATIVE_CSP"
                        first = message.splitlines()[0]
                        # The allowlisted error line contains only the operation and static CSP directive.
                        if len(first) <= 1500 and 'csrf' not in first.lower() and '@' not in first and 'http' not in first.lower():
                            legacy["message_excerpt"] = first
                    else:
                        legacy["cause"] = "OTHER_PLAYWRIGHT_ERROR"
                        legacy["strict_mode_violation"] = 'strict mode violation' in message
                        legacy["execution_context_destroyed"] = 'Execution context was destroyed' in message
                        raise
                report["phase"] = "NATIVE_ACCOUNT_DOM_WITHOUT_EVAL"
                # DOM-based retries preserve the application's original CSP.
                expect(page.locator('#vslOverview .vsl-skel')).to_have_count(0, timeout=12000)
                expect(page.locator('#vslOverview .vsl-h1')).to_contain_text('QA63 A')
                report["native_account_visible"] = True
                report["native_account_dom"] = {"overview_widget": widget.count(),
                    "loading_skeletons": page.locator('#vslOverview .vsl-skel').count(),
                    "expected_synthetic_owner_heading": 'QA63 A' in page.locator('#vslOverview .vsl-h1').inner_text(),
                    "logout_buttons": logout_form.locator('button[type="submit"]').count(),
                    "csp_changed": False, "bypass_csp_enabled": False, "sentinel": False}
                report["qa72_assets_reused"] = {"run_id": 47529459722,
                    "dedicated_get_head_checks_repeated": False, "new_resource_acceptance_claimed": False}
                report["phase"] = "NATIVE_ACCOUNT_OVERVIEW"
                report["native_overview_response_count"] = len(overview)
                require(overview and overview[-1].status == 200, "NATIVE_OVERVIEW_API_NOT_200")
                last = overview[-1]
                customer = last.json()
                require(customer.get("user", {}).get("first_name") == "QA63 A" and customer.get("tiles", {}).get("ads_total") == 2,
                        "NATIVE_OVERVIEW_OWNER_MISMATCH")
                del customer
                report.update(overview_owner_confirmed=True, native_overview_status=last.status)
                report["phase"] = "NATIVE_SESSION_COOKIE"
                cookies = browser.cookies(ORIGIN + "/account/")
                report["protected_session_cookie"] = any(c.get("secure") and c.get("httpOnly") and
                                                           c.get("sameSite") == "Strict" and c.get("path") == "/account"
                                                           for c in cookies)
                del cookies
                require(report["protected_session_cookie"], "NATIVE_SESSION_COOKIE_BOUNDARY")
                report["phase"] = "NATIVE_LOGOUT"
                with page.expect_response(lambda item: urlsplit(item.url).path == "/account/logout"
                                          and item.request.method == "POST") as logout:
                    page.locator('form[action="/account/logout"] button[type="submit"]').click()
                report["native_logout_status"] = logout.value.status
                require(logout.value.status == 303 and logout.value.header_value("location") == "/account/login",
                        "NATIVE_LOGOUT_NOT_ACCEPTED")
                page.wait_for_url(ORIGIN + "/account/login")
                report["phase"] = "RETURNED_GUEST"
                with page.expect_response(lambda item: urlsplit(item.url).path == "/account/"
                                          and item.request.resource_type == "document") as guest:
                    page.goto(ORIGIN + "/account/")
                require(guest.value.status == 303 and guest.value.header_value("location") == "/account/login"
                        and urlsplit(page.url).path == "/account/login", "NATIVE_GUEST_REDIRECT_MISSING")
                report.update(logged_out_guest_status=guest.value.status, browser_redirect_observations=requests[:20])
                report["phase"] = "LOGGED_OUT_GUEST_API_DENIED"
                guest_api = page.goto(ORIGIN + "/account/api/overview", wait_until="domcontentloaded")
                require(guest_api.status == 401, "NATIVE_GUEST_OVERVIEW_NOT_DENIED")
                report["logged_out_guest_api_status"] = guest_api.status
                report["logout_trigger"] = "native visible form submit button"
                report["native_sequence"] = ["native /account/ DOM", "native logout button", "POST /account/logout 303",
                    "GET /account/ 303 to /account/login", "GET /account/api/overview 401"]
                report["status"] = "PASS"
                report["phase"] = "COMPLETE"
            finally:
                browser.close()
    finally:
        tunnel.shutdown()
        tunnel.server_close()
        worker.join(timeout=3)
        report["owned_loopback_tunnels"] = tunnel.accepted
        report["denied_other_tunnels"] = tunnel.denied
        report["tunnel_cleanup_ok"] = not worker.is_alive()


def main():
    report = {"schema":"viksale.qa73.chrome-native-account-continuation/v1", "status":"BLOCKED", "phase":"INPUT",
              "fixture_only":True, "actual_home_dom":False, "qa72_home_evidence_reused":True, "stateful_actions_local_only":True,
              "browser_tls_to_owned_apache":True, "network_transport":"CONNECT_TO_FIXED_OWNED_IPV4_LOOPBACK_ONLY",
              "secrets_logged":False, "sentinel_pages":False, "timeweb_requests":0,
              "fixture_session_setup_only":True, "qa72_full_suites_repeated":False}
    try:
        run(ipc_read(), report)
    except RuntimeError as exc:
        report["status"] = "FAIL"
        report["reason"] = str(exc) if re.fullmatch(r"[A-Z0-9_]{1,80}", str(exc)) else "CHROME_RUNTIME_FAILURE"
    except Exception as exc:
        report["status"] = "FAIL"
        report["reason"] = "CHROME_ACTION_OR_ASSERTION_FAILED"
        report["exception_type"] = type(exc).__name__ if type(exc).__name__ in (
            "TimeoutError", "Error", "TargetClosedError", "JSONDecodeError", "OSError") else "OTHER"
    emit({"event":"BROWSER_STOPPED", "report":report})
    return 0 if report["status"] == "PASS" and report.get("tunnel_cleanup_ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
