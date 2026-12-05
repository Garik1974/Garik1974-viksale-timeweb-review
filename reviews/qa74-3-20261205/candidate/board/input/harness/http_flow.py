"""One-ID native HTTP flow. Cookies, CSRF, OTP and raw bodies remain in RAM."""
import hashlib,json,re,secrets,zlib
from html.parser import HTMLParser
from http.cookies import SimpleCookie
from urllib.parse import urlencode
from common import need,require,Failed,digest
from fixtures import OWNER_ID,STAFF_ID,RECIPIENTS,DRAFT,TITLE

PREFIX='/account/api/addad'
UA='VikSale QA743 synthetic native HTTP acceptance'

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


def obj(raw):
    try:
        value = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise Failed('HTTP_JSON_SHAPE') from None
    require(type(value) is dict, 'HTTP_JSON_OBJECT')
    return value


def positive(value):
    require(type(value) is int and 0 < value <= 2147483647, 'NATIVE_ID_SHAPE')
    return value


def revision(value):
    require(isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value), 'NATIVE_REVISION_SHAPE')
    return value


class CsrfMeta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'meta' and attrs.get('name') == 'csrf-token':
            self.values.append(attrs.get('content'))


def csrf_from_page(raw):
    parser = CsrfMeta()
    parser.feed(raw.decode('utf-8', 'strict'))
    require(len(parser.values) == 1, 'NATIVE_PAGE_CSRF_MISSING')
    return revision(parser.values[0])


class Jar:
    """Host-only HTTPS cookie jar; never creates a cookie or exports its value."""
    def __init__(self, session_name, path):
        self.cookies = {}
        self.session_name, self.path = session_name, path
        self.secure_attributes_verified = False

    def absorb(self, headers):
        for key, value in headers:
            if key.lower() != 'set-cookie':
                continue
            parsed = SimpleCookie()
            parsed.load(value)
            require(bool(parsed), 'NATIVE_COOKIE_PARSE')
            for name, morsel in parsed.items():
                require(not morsel['domain'], 'CROSS_HOST_COOKIE_FORBIDDEN')
                path = morsel['path'] or '/'
                require(path.startswith('/') and '\r' not in path and '\n' not in path, 'COOKIE_PATH_SHAPE')
                if name == self.session_name:
                    require(path == self.path and bool(morsel['secure']) and bool(morsel['httponly'])
                            and morsel['samesite'].lower() == 'strict', 'NATIVE_SESSION_COOKIE_GUARDS')
                    self.secure_attributes_verified = True
                if morsel['max-age'] == '0' or morsel.value == '':
                    self.cookies.pop(name, None)
                else:
                    self.cookies[name] = (morsel.value, path)

    def header(self, path):
        route = path.split('?', 1)[0]
        return '; '.join(name + '=' + value for name, (value, scope) in self.cookies.items()
                         if route == scope or route.startswith(scope.rstrip('/') + '/'))

    def session(self):
        value = self.cookies.get(self.session_name)
        require(value is not None, 'NATIVE_SESSION_COOKIE_MISSING')
        return value[0]

    def clear(self):
        self.cookies.clear()


def run(runtime, fixture, sink, report, emit_media):
    database = fixture['database']
    customer = Jar('vs_client_full_preview', '/account')
    staff = Jar('vs_board_adm_full_preview', '/admin2')
    events = report.setdefault('http', [])
    auth = report.setdefault('authentication', {})
    chain = report.setdefault('chain', {})

    def step(name):
        report['outcome']['steps'].append({'name': name, 'status': 'PASS'})

    def call(label, method, path, *, jar=None, csrf=None, data=None, extra=None, expected=200):
        runtime.phase = label
        headers = {'User-Agent': UA, 'Accept': 'application/json, text/html, image/webp'}
        if jar is not None:
            cookie = jar.header(path)
            if cookie:
                headers['Cookie'] = cookie
        if method == 'POST':
            headers.update({'Origin': runtime.origin, 'Sec-Fetch-Site': 'same-origin'})
            if csrf is not None:
                headers['X-CSRF-Token'] = csrf
        if isinstance(data, dict):
            headers['Content-Type'] = 'application/json'
            data = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        headers.update(extra or {})
        status, response_headers, raw = runtime.exchange(method, path, headers=headers, data=data)
        if jar is not None:
            jar.absorb(response_headers)
        versions = (header(response_headers, 'X-QA743-Worker-SAPI'),
                    header(response_headers, 'X-QA743-Worker-Version'),
                    header(response_headers, 'X-QA743-Worker-Modules'))
        require(versions == ('cgi-fcgi', runtime.php_version, '1' * 11), 'ACTUAL_HTTP_WORKER_PROFILE')
        report['runtime']['http_worker'] = {'sapi': versions[0], 'php_version': versions[1],
                                           'required_modules_all_loaded': True,
                                           'observed_from_actual_http_response': True,
                                           'tls_certificate_verified': True,
                                           'tcp_destination': '127.0.0.1',
                                           'target_hostname_used_only_for_local_host_and_sni': True}
        accepted = (expected,) if isinstance(expected, int) else tuple(expected)
        events.append({'name': label, 'method': method, 'status': status, 'expected_status': list(accepted),
                       'actual_cgi_worker_verified': True, 'request_body_saved': False,
                       'response_body_or_digest_saved': False})
        if status not in accepted:
            try:
                error = json.loads(raw).get('error')
                code = error.get('code') if isinstance(error, dict) else None
                if code in ('UNAVAILABLE', 'SEND_FAILED', 'CHANNEL_OFF', 'MAIL', 'CSRF', 'ORIGIN',
                            'AUTH', 'TWOFA', 'LOGIN_BAD', 'CODE_BAD', 'FORBIDDEN', 'PLACEMENT_NOT_READY'):
                    report['native_error_code'] = code
            except Exception:
                pass
            raise Failed(label + '_HTTP_STATUS')
        return response_headers, raw

    count_sql = ('SELECT (SELECT COUNT(*) FROM ads), (SELECT COUNT(*) FROM vs_addad_drafts), '
                 '(SELECT COUNT(*) FROM vs_addad_photos), (SELECT COUNT(*) FROM ad_moderation), '
                 '(SELECT COUNT(*) FROM vs_ad_review_photos);')
    try:
        _, raw = call('CUSTOMER_LOGIN_PAGE', 'GET', '/account/login', jar=customer)
        csrf = csrf_from_page(raw)
        initial = customer.session()
        _, raw = call('CUSTOMER_CODE_SEND', 'POST', '/account/api/enter/send', jar=customer, csrf=csrf,
                      data={'login': RECIPIENTS['customer_login'], 'privacy': True})
        sent = obj(raw)
        require(sent.get('sent') is True and sent.get('channel') == 'email' and sent.get('length') == 6,
                'CUSTOMER_NATIVE_CODE_SEND_RECEIPT')
        code = sink.take('customer_login')
        try:
            _, raw = call('CUSTOMER_CODE_CHECK', 'POST', '/account/api/enter/check', jar=customer, csrf=csrf,
                          data={'login': RECIPIENTS['customer_login'], 'code': code})
        finally:
            code = ''
        checked = obj(raw)
        require(checked.get('known') is True and checked.get('next') == '/account/', 'CUSTOMER_NATIVE_IDENTITY_BOUND')
        rotated = initial != customer.session()
        initial = ''
        require(rotated, 'CUSTOMER_SESSION_NOT_ROTATED')
        _, raw = call('CUSTOMER_ACCOUNT', 'GET', '/account/', jar=customer)
        csrf = csrf_from_page(raw)
        auth_counts = runtime.admin(
            "SELECT (SELECT COUNT(*) FROM vs_reg_codes WHERE channel='email' AND status='used' AND used_at IS NOT NULL),"
            f"(SELECT COUNT(*) FROM vs_user_sessions WHERE user_id={OWNER_ID} AND revoked_at IS NULL),"
            f"(SELECT COUNT(*) FROM vs_login_log WHERE user_id={OWNER_ID} AND method='email_code' AND result='ok');", database)
        require(auth_counts == '1\t1\t1', 'CUSTOMER_NATIVE_AUTH_RECORDS')
        auth['customer'] = {'status': 'PASS', 'login_scope': 'KNOWN_VERIFIED_SYNTHETIC_CUSTOMER',
                            'normal_http_code_send_and_check': True, 'code_from_actual_closed_smtp_data': True,
                            'session_rotated': rotated, 'native_session_cookie_guards': customer.secure_attributes_verified,
                            'otp_used_rows': 1, 'live_session_rows': 1, 'successful_login_audit_rows': 1,
                            'session_injection': False, 'otp_or_cookie_or_csrf_value_or_digest_saved': False}
        step('CUSTOMER_NATIVE_HTTP_OTP_LOGIN')

        _, raw = call('DRAFT_SCOPE', 'GET', PREFIX + '/scope-v3', jar=customer)
        scope = obj(raw).get('intent_scope')
        require(isinstance(scope, str) and 1 <= len(scope) <= 128, 'NATIVE_DRAFT_SCOPE')
        _, raw = call('DRAFT_CREATE', 'POST', PREFIX + '/create-v3', jar=customer, csrf=csrf,
                      data={'create_nonce': secrets.token_hex(16), 'data': DRAFT, 'listing_id': None,
                            'location': {'settlement': 's33001'}})
        draft = obj(raw)
        draft_id, before = positive(draft.get('draftId')), revision(draft.get('revision'))
        chain['draft_id'] = draft_id
        png = png_fixture()
        emit_media('uploaded-source.png', png)
        _, raw = call('PHOTO_UPLOAD', 'POST', PREFIX + '/photo-upload-v1', jar=customer, csrf=csrf, data=png,
                      extra={'Content-Type': 'image/png', 'X-Draft-Id': str(draft_id),
                             'If-Match': '"' + before + '"', 'X-Upload-Nonce': secrets.token_hex(16)})
        receipt = obj(raw)
        snapshot, photo = receipt['snapshot'], receipt['photo']
        photo_id, after = positive(photo.get('id')), revision(snapshot.get('revision'))
        chain['photo_id'] = photo_id
        preview = f'{PREFIX}/photo-preview-v1?draft_id={draft_id}&photo_id={photo_id}'
        require(snapshot.get('draftId') == draft_id and before != after and photo.get('url') == preview, 'NATIVE_PHOTO_BOUND')
        headers, owner_image = call('OWNER_PHOTO_PREVIEW', 'GET', preview, jar=customer)
        require(header(headers, 'Content-Type') == 'image/webp' and webp(owner_image), 'OWNER_PHOTO_WEBP')
        emit_media('owner-preview.webp', owner_image)
        _, raw = call('SUBMIT_MODERATION', 'POST', PREFIX + '/publish', jar=customer, csrf=csrf,
                      data={'draft_id': draft_id, 'intent_scope': scope}, extra={'If-Match': '"' + after + '"'})
        placed = obj(raw)
        ad_id = positive(placed.get('id'))
        chain['listing_id'] = ad_id
        require(placed.get('draftId') == draft_id and placed.get('state') == 'bound'
                and placed.get('status') == 'pending' and placed.get('replayed') is False, 'PENDING_ONE_ID_BOUND')
        require(runtime.admin(count_sql, database) == '1\t1\t1\t0\t0', 'PENDING_LINKAGE_COUNTS')
        require(runtime.admin(f'SELECT status FROM ads WHERE id={ad_id} AND user_account_id={OWNER_ID};', database) == 'pending',
                'PENDING_DB_STATUS')
        card, image = f'/ad/{ad_id}/', f'/ad/{ad_id}/photo/{photo_id}.webp'
        call('PENDING_PUBLIC_CARD', 'GET', card, expected=404)
        call('PENDING_PUBLIC_PHOTO', 'GET', image, expected=404)
        chain['before_approval'] = {'database_status': 'pending', 'public_card_http': 404, 'public_photo_http': 404,
                                    'counts': {'ads': 1, 'drafts': 1, 'photos': 1, 'moderation': 0, 'review_photos': 0}}
        step('PHOTO_DRAFT_SUBMITTED_AND_PUBLICLY_HIDDEN')

        review = f'/admin2/review.php?id={ad_id}'
        headers, _ = call('STAFF_GUEST_REVIEW_DENIED', 'GET', review, jar=staff, expected=(302, 303))
        location = header(headers, 'Location')
        require(isinstance(location, str) and location.startswith('/admin2/login.php'), 'NATIVE_STAFF_GUEST_GATE')
        _, raw = call('STAFF_LOGIN_PAGE', 'GET', '/admin2/login.php', jar=staff)
        staff_csrf = csrf_from_page(raw)
        initial = staff.session()
        _, raw = call('STAFF_PASSWORD_CHECK', 'POST', '/admin2/api/login?action=password', jar=staff, csrf=staff_csrf,
                      data={'login': 'qa743_moderator', 'password': fixture['staff_password']})
        fixture['staff_password'] = ''
        require(obj(raw).get('need_code') is True, 'STAFF_NATIVE_SECOND_FACTOR_REQUIRED')
        password_rotated = initial != staff.session()
        initial = staff.session()
        require(password_rotated, 'STAFF_PASSWORD_SESSION_NOT_ROTATED')
        require(runtime.admin(f'SELECT COUNT(*) FROM vs_sec_sessions WHERE admin_id={STAFF_ID};', database) == '0',
                'STAFF_SESSION_BEFORE_VERIFIED_OTP')
        require(runtime.admin(f"SELECT COUNT(*) FROM vs_dash_login_codes WHERE admin_id={STAFF_ID} AND scope='login';", database) == '1',
                'STAFF_NATIVE_CHALLENGE_NOT_CREATED')
        code = sink.take('staff_login')
        try:
            _, raw = call('STAFF_CODE_CHECK', 'POST', '/admin2/api/login?action=code', jar=staff, csrf=staff_csrf,
                          data={'code': code})
        finally:
            code = ''
        require(obj(raw).get('ok') is True, 'STAFF_NATIVE_IDENTITY_BOUND')
        code_rotated = initial != staff.session()
        initial = ''
        require(code_rotated, 'STAFF_CODE_SESSION_NOT_ROTATED')
        staff_counts = runtime.admin(
            f"SELECT (SELECT COUNT(*) FROM vs_sec_sessions WHERE admin_id={STAFF_ID} AND role='moderator' AND killed_at IS NULL),"
            f"(SELECT COUNT(*) FROM vs_dash_login_codes WHERE admin_id={STAFF_ID}),"
            f"(SELECT COUNT(*) FROM vs_dash_log WHERE admin_id={STAFF_ID} AND action='auth_code_sent'),"
            f"(SELECT COUNT(*) FROM vs_dash_log WHERE admin_id={STAFF_ID} AND action='auth_code_ok'),"
            f"(SELECT COUNT(*) FROM vs_dash_log WHERE admin_id={STAFF_ID} AND action='auth_login');", database)
        require(staff_counts == '1\t0\t1\t1\t1', 'STAFF_NATIVE_AUTH_RECORDS')
        auth['staff'] = {'status': 'PASS', 'permission_role': 'moderator', 'password_then_mail_otp_http': True,
                         'guest_review_redirected_to_native_login': True, 'no_authenticated_session_before_code': True,
                         'password_session_rotated': password_rotated, 'otp_session_rotated': code_rotated,
                         'native_session_cookie_guards': staff.secure_attributes_verified,
                         'live_session_rows': 1, 'remaining_challenge_rows': 0,
                         'code_sent_audit_rows': 1, 'code_ok_audit_rows': 1, 'login_audit_rows': 1,
                         'code_from_actual_closed_smtp_data': True, 'session_injection': False,
                         'otp_or_cookie_or_csrf_value_or_digest_saved': False}
        step('STAFF_NATIVE_HTTP_PASSWORD_AND_OTP_LOGIN')

        _, raw = call('STAFF_MODERATION_FORM', 'GET', review, jar=staff)
        parser = ApprovalForm(review)
        parser.feed(raw.decode('utf-8', 'strict'))
        require(len(parser.forms) == 1, 'NATIVE_APPROVAL_FORM_MISSING')
        fields = parser.forms[0]
        revision(fields.get('csrf'))
        revision(fields.get('photo_revision'))
        require(fields.get('expected_status') == 'pending' and fields.get('decision_version') == '0'
                and fields.get('photos_checked') == '1', 'NATIVE_APPROVAL_FORM_FIELDS')
        headers, raw = call('STAFF_PHOTO_PREVIEW', 'GET', review + f'&photo={photo_id}', jar=staff)
        require(header(headers, 'Content-Type') == 'image/webp' and webp(raw), 'STAFF_PHOTO_WEBP')
        headers, _ = call('STAFF_APPROVE', 'POST', review, jar=staff, data=urlencode(fields).encode(),
                          extra={'Content-Type': 'application/x-www-form-urlencoded'}, expected=303)
        fields.clear()
        require(header(headers, 'Location') == review, 'APPROVAL_REDIRECT_SAME_ID')
        _, raw = call('APPROVED_PUBLIC_CARD', 'GET', card)
        require(TITLE.encode('utf-8') in raw and image.encode('ascii') in raw, 'PUBLIC_CARD_SAME_ID_PHOTO')
        headers, public_image = call('APPROVED_PUBLIC_PHOTO', 'GET', image)
        require(header(headers, 'Content-Type') == 'image/webp' and webp(public_image), 'APPROVED_PHOTO_WEBP')
        public_hash = digest(public_image)
        emit_media('approved-public.webp', public_image)
        linked = runtime.admin(
            'SELECT a.id,a.status,d.id,p.id,m.action,r.file_sha256,p.file_sha256,r.source_sha256,'
            'r.owner_id,r.draft_id,r.source_rotation '
            'FROM ads a JOIN vs_addad_drafts d ON d.listing_id=a.id AND d.user_id=a.user_account_id '
            'JOIN vs_addad_photos p ON p.draft_id=d.id AND p.listing_id=a.id AND p.user_id=d.user_id '
            'JOIN ad_moderation m ON m.ad_id=a.id '
            'JOIN vs_ad_review_photos r ON r.ad_id=a.id AND r.moderation_id=m.id AND r.photo_id=p.id '
            f'WHERE a.id={ad_id} AND a.user_account_id={OWNER_ID} AND m.moderator_id={STAFF_ID};', database)
        expected = '\t'.join(map(str, (ad_id, 'active', draft_id, photo_id, 'approve', public_hash,
                                       digest(owner_image), digest(owner_image), OWNER_ID, draft_id, 0)))
        require(linked == expected, 'APPROVED_SAME_ID_MEDIA_JOIN')
        require(runtime.admin(count_sql, database) == '1\t1\t1\t1\t1', 'APPROVED_LINKAGE_COUNTS')
        quota = runtime.admin(f'SELECT COUNT(*),MIN(status),MIN(source) FROM vs_placement_quota WHERE listing_id={ad_id} AND user_id={OWNER_ID};', database)
        require(quota == '1\tused\tfree', 'FINAL_QUOTA_STATE')
        privacy = runtime.admin(f"SELECT chat_only_private,settlement_id,COALESCE(JSON_UNQUOTE(JSON_EXTRACT(custom_data,'$.local_test')),'false') FROM ads WHERE id={ad_id};", database)
        require(privacy == '1\t33001\tfalse', 'NORMAL_MODERATED_PATH_REQUIRED')
        chain.update({'status': 'PASS', 'same_id': True, 'application_created_all_flow_records': True,
                      'source_png_sha256': digest(png), 'owner_preview_sha256': digest(owner_image),
                      'public_image_sha256': public_hash, 'public_image_bytes': len(public_image),
                      'after_approval': {'database_status': 'active', 'public_card_http': 200, 'public_photo_http': 200,
                                         'counts': {'ads': 1, 'drafts': 1, 'photos': 1, 'moderation': 1, 'review_photos': 1}},
                      'quota': {'count': 1, 'status': 'used', 'source': 'free'},
                      'local_test_branch_used': False, 'settlement_id': 33001,
                      'native_approval_form_posted': True, 'media_source_and_review_join_verified': True})
        step('NATIVE_MODERATION_AND_SAME_ID_PUBLIC_CARD_PHOTO')
        closed = sink.snapshot()
        require(all(closed['counts'][key] == 2 for key in ('tcp_connections', 'auth_attempts', 'mail_from_commands',
                                                         'rcpt_commands', 'data_commands', 'accepted_messages'))
                and closed['counts']['denied_recipients'] == 0 and closed['counts']['protocol_errors'] == 0
                and closed['pending_codes_in_ram'] == 0 and closed['codes_consumed_by_http_harness'] == 2,
                'CLOSED_MAIL_EXACT_TWO_NATIVE_DELIVERIES')
        report['closed_mail'] = closed
        step('EXACT_TWO_CLOSED_NATIVE_MAIL_DELIVERIES')
    finally:
        fixture['staff_password'] = ''
        customer.clear()
        staff.clear()
        report['http_private_memory'] = {'cookie_jars_cleared': True,
                                         'otp_values_bodies_and_digests_exported': False}
