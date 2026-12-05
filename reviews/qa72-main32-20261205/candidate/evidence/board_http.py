#!/usr/bin/env python3
"""Verify one synthetic ad through native draft, photo, moderation and public routes."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import secrets
from urllib.parse import urlencode
import zlib


ORIGIN = "https://qa63-board.example.test"
TITLE = "QA72 synthetic listing"
PREFIX = "/account/api/addad"


class ScenarioBlocked(RuntimeError):
    """A fixed diagnostic label without credentials or response body."""


def need(condition, reason):
    if not condition:
        raise ScenarioBlocked(reason)


def webp(body):
    return len(body) >= 16 and body[:4] == b"RIFF" and body[8:12] == b"WEBP"


def png_fixture():
    def chunk(tag, data):
        blob = tag + data
        return len(data).to_bytes(4, "big") + blob + (zlib.crc32(blob) & 0xFFFFFFFF).to_bytes(4, "big")

    size = 64
    header = size.to_bytes(4, "big") * 2 + bytes((8, 2, 0, 0, 0))
    pixels = b"".join(b"\x00" + bytes((40 + y, 65, 130)) * size for y in range(size))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


def header(headers, name):
    values = [value for key, value in headers if key.lower() == name.lower()]
    return values[0] if len(values) == 1 else None


def object_response(raw):
    try:
        value = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ScenarioBlocked("INVALID_RESPONSE_JSON") from None
    need(type(value) is dict, "INVALID_RESPONSE_OBJECT")
    return value


def positive(value):
    need(type(value) is int and 0 < value <= 2147483647, "INVALID_NATIVE_ID")
    return value


def revision(value):
    need(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value), "INVALID_REVISION")
    return value


class ApprovalForm(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.active = None
        self.forms = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "form":
            self.active = {} if attrs.get("method", "").lower() == "post" and attrs.get("action") == self.path else None
        elif tag == "input" and self.active is not None and attrs.get("name"):
            self.active[attrs["name"]] = attrs.get("value", "")

    def handle_endtag(self, tag):
        if tag == "form":
            if self.active is not None and self.active.get("decision") == "approve":
                self.forms.append(self.active)
            self.active = None


def validate_runtime(runtime, database):
    need(runtime.origin == ORIGIN and runtime.host == "qa63-board.example.test", "UNEXPECTED_FIXTURE_ORIGIN")
    temp = Path(runtime.private_dir).resolve(strict=True)
    need(temp.parent == Path("/tmp").resolve() and temp.name.startswith("qa63-native-"), "UNEXPECTED_RUNTIME_ROOT")
    need(Path(runtime.mysql_socket).resolve().is_relative_to(temp), "NONPRIVATE_MYSQL_SOCKET")
    actual = runtime.admin("SELECT @@datadir, @@port, VERSION();").split("\t")
    need(len(actual) == 3 and Path(actual[0]).resolve(strict=True).is_relative_to(temp)
         and actual[1] == str(runtime.mysql_port) and actual[2].startswith("8.0."), "NONPRIVATE_MYSQL")
    need(re.fullmatch(r"qa72board_[a-f0-9]{12}", database) is not None, "UNEXPECTED_FIXTURE_SCHEMA")


def run_scenario(runtime, *, database, owner_id, author_cookie, staff_cookie, author_csrf, user_agent, draft_data, report):
    """The caller supplies closed fixture sessions. This function never initiates login or email."""
    validate_runtime(runtime, database)
    positive(owner_id)
    need(re.fullmatch(r"vs_client_full_preview=[a-zA-Z0-9,-]{24,64}", author_cookie) is not None,
         "INVALID_FIXTURE_AUTHOR_COOKIE")
    need(re.fullmatch(r"vs_board_adm_full_preview=[a-zA-Z0-9,-]{24,64}", staff_cookie) is not None,
         "INVALID_FIXTURE_STAFF_COOKIE")
    revision(author_csrf)
    need(type(draft_data) is dict and draft_data.get("title") == TITLE, "INVALID_SYNTHETIC_DRAFT")
    state = report.setdefault("http", {})

    def call(label, method, path, *, cookie=None, data=None, extra=None, expected=200):
        headers = {"User-Agent": user_agent, "Accept": "application/json, text/html, image/webp"}
        if cookie:
            headers["Cookie"] = cookie
        if method == "POST":
            headers.update({"Origin": ORIGIN, "Sec-Fetch-Site": "same-origin"})
        if cookie == author_cookie and method == "POST":
            headers["X-CSRF-Token"] = author_csrf
        if isinstance(data, dict):
            headers["Content-Type"] = "application/json"
            data = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
        headers.update(extra or {})
        status, response_headers, raw = runtime.exchange(method, path, headers=headers, data=data)
        state[label] = status
        if status != expected:
            try:
                body = object_response(raw)
                error = body.get("error")
                code = error.get("code") if isinstance(error, dict) else None
                if isinstance(code, str) and re.fullmatch(r"[A-Z0-9_]{1,64}", code):
                    report["native_error"] = code
            except ScenarioBlocked:
                pass
            raise ScenarioBlocked(label.upper() + "_STATUS")
        return response_headers, raw

    count_sql = ("SELECT (SELECT COUNT(*) FROM ads), (SELECT COUNT(*) FROM vs_addad_drafts), "
                 "(SELECT COUNT(*) FROM vs_addad_photos), (SELECT COUNT(*) FROM ad_moderation), "
                 "(SELECT COUNT(*) FROM vs_ad_review_photos);")
    need(runtime.admin(count_sql, database=database) == "0\t0\t0\t0\t0", "FIXTURE_NOT_EMPTY")
    cookie = author_cookie
    _, raw = call("scope", "GET", PREFIX + "/scope-v3", cookie=cookie)
    scope = object_response(raw).get("intent_scope")
    need(isinstance(scope, str) and 1 <= len(scope) <= 128, "INVALID_DRAFT_SCOPE")
    _, raw = call("create", "POST", PREFIX + "/create-v3", cookie=cookie,
                  data={"create_nonce": secrets.token_hex(16), "data": draft_data, "listing_id": None})
    draft = object_response(raw)
    draft_id, before = positive(draft.get("draftId")), revision(draft.get("revision"))
    _, raw = call("upload", "POST", PREFIX + "/photo-upload-v1", cookie=cookie, data=png_fixture(),
                  extra={"Content-Type": "image/png", "X-Draft-Id": str(draft_id),
                         "If-Match": f'"{before}"', "X-Upload-Nonce": secrets.token_hex(16)})
    receipt = object_response(raw)
    snapshot, photo = receipt["snapshot"], receipt["photo"]
    photo_id, after = positive(photo.get("id")), revision(snapshot.get("revision"))
    preview = f"{PREFIX}/photo-preview-v1?draft_id={draft_id}&photo_id={photo_id}"
    need(snapshot.get("draftId") == draft_id and before != after and photo.get("url") == preview, "PHOTO_NOT_BOUND")
    headers, raw = call("owner_preview", "GET", preview, cookie=cookie)
    need(header(headers, "Content-Type") == "image/webp" and webp(raw), "OWNER_PREVIEW_INVALID")
    _, raw = call("publish", "POST", PREFIX + "/publish", cookie=cookie,
                  data={"draft_id": draft_id, "intent_scope": scope}, extra={"If-Match": f'"{after}"'})
    placed = object_response(raw)
    ad_id = positive(placed.get("id"))
    need(placed.get("draftId") == draft_id and placed.get("state") == "bound"
         and placed.get("status") == "pending" and placed.get("replayed") is False, "PENDING_ID_NOT_BOUND")
    card, image = f"/ad/{ad_id}/", f"/ad/{ad_id}/photo/{photo_id}.webp"
    call("pending_public_card", "GET", card, expected=404)
    call("pending_public_photo", "GET", image, expected=404)
    review = f"/admin2/review.php?id={ad_id}"
    _, raw = call("review", "GET", review, cookie=staff_cookie)
    parser = ApprovalForm(review)
    parser.feed(raw.decode("utf-8"))
    need(len(parser.forms) == 1, "NATIVE_APPROVAL_FORM_MISSING")
    fields = parser.forms[0]
    revision(fields.get("csrf"))
    revision(fields.get("photo_revision"))
    need(fields.get("expected_status") == "pending" and fields.get("decision_version") == "0"
         and fields.get("photos_checked") == "1", "APPROVAL_FORM_FIELDS")
    headers, raw = call("staff_photo", "GET", review + f"&photo={photo_id}", cookie=staff_cookie)
    need(header(headers, "Content-Type") == "image/webp" and webp(raw), "STAFF_PREVIEW_INVALID")
    headers, _ = call("approve", "POST", review, cookie=staff_cookie,
                      data=urlencode(fields).encode(), extra={"Content-Type": "application/x-www-form-urlencoded"},
                      expected=303)
    need(header(headers, "Location") == review, "APPROVAL_REDIRECT_ID_DIFFERS")
    _, raw = call("approved_public_card", "GET", card)
    need(TITLE.encode() in raw and image.encode() in raw, "PUBLIC_CARD_ID_OR_PHOTO_MISSING")
    headers, raw = call("approved_public_photo", "GET", image)
    need(header(headers, "Content-Type") == "image/webp" and webp(raw), "APPROVED_PHOTO_INVALID")

    results = runtime.admin(
        "SELECT a.id,a.status,d.id,p.id,m.action,r.file_sha256 "
        "FROM ads a JOIN vs_addad_drafts d ON d.listing_id=a.id AND d.user_id=a.user_account_id "
        "JOIN vs_addad_photos p ON p.draft_id=d.id AND p.listing_id=a.id AND p.user_id=d.user_id "
        "JOIN ad_moderation m ON m.ad_id=a.id "
        "JOIN vs_ad_review_photos r ON r.ad_id=a.id AND r.moderation_id=m.id AND r.photo_id=p.id "
        f"WHERE a.id={ad_id} AND a.user_account_id={owner_id};", database=database)
    expected = "\t".join((str(ad_id), "active", str(draft_id), str(photo_id), "approve",
                          hashlib.sha256(raw).hexdigest()))
    need(results == expected, "SAME_ID_OR_APPROVED_PHOTO_DIGEST_DIFFERS")
    need(runtime.admin(count_sql, database=database) == "1\t1\t1\t1\t1", "DUPLICATE_FIXTURE_LINKAGE")
    report.update(ad_id=ad_id, draft_id=draft_id, photo_id=photo_id, approved_photo_sha256=expected.split("\t")[-1],
                  db_status="active", same_id=True, pending_hidden=True, phase="FINISHED")
