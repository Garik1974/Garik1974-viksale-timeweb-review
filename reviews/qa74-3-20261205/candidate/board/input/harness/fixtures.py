"""Synthetic principals, exact source schema and explicit test-only mail wiring.

No session, code, draft, listing, moderation or media row is seeded. Those
records must be produced by the unchanged native HTTP code in this run.
"""
import json
from pathlib import Path
import re
import secrets

from common import BOARD_ORDER, REQUIRED_RELATIONS, need, digest, pin, read_file, write_private, guard_sql

OWNER_ID, STAFF_ID = 74311, 74312
RECIPIENTS = {'customer_login': 'qa743-author@viksale-test.invalid',
              'staff_login': 'qa743-moderator@viksale-test.invalid'}
TITLE = 'QA743 synthetic indoor plant'
DRAFT = {'category_id': 33002, 'title': TITLE,
         'description': 'Synthetic indoor plant for the isolated QA743 HTTP publication scenario.',
         'kind': 'own', 'cond': 'used', 'f': {}, 'price': 100, 'bargain': False,
         'multi': False, 'qty': '', 'photos': [], 'video': '', 'videos': [],
         'contact': 'chat', 'consent': False, 'autorenew': False, 'placement': ''}

REFERENCE_SQL = """
INSERT INTO ad_categories(id,parent_id,title,slug,is_active,level,path) VALUES
(33000,NULL,'Для дома и дачи','dlya-doma-i-dachi',1,0,'33000/'),
(33001,33000,'Растения','rasteniya',1,1,'33000/33001/'),
(33002,33001,'Комнатные растения','komnatnye-rasteniya',1,2,'33000/33001/33002/');
INSERT INTO geo_areas(id,kind,parent_id,region_code,name,name_show,name_norm) VALUES
(33000,'region',NULL,'99','QA743 Synthetic Region','QA743 Synthetic Region','qa743 synthetic region'),
(33001,'district',33000,'99','QA743 Synthetic District','QA743 Synthetic District','qa743 synthetic district');
INSERT INTO geo_settlements(id,name,name_norm,type_gar,type_short,level,region_code,region_name,region_norm,district_id,city_id,status,suggest_off)
VALUES(33001,'QA743 Synthetic Town','qa743 synthetic town','г','г',1,'99','QA743 Synthetic Region','qa743 synthetic region',33001,NULL,'active',0);
"""

COUNT_TABLES = ('vs_reg_codes', 'vs_user_sessions', 'vs_login_log', 'vs_sec_sessions',
                'vs_dash_login_codes', 'ads', 'vs_addad_drafts', 'vs_addad_photos',
                'ad_moderation', 'vs_ad_review_photos')


def prepare(runtime, board_root, manifest, mail_root, package, sink, report):
    runtime.phase = 'FRESH_BOARD_SCHEMA'
    database = 'qa743board_' + secrets.token_hex(6)
    runtime.admin(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    need(runtime.admin('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();', database) == '0',
         'BOARD_SCHEMA_NOT_EMPTY')
    accounts = {}
    for role in ('client', 'placement', 'staff', 'security_writer', 'public'):
        user, password = 'qa743_' + secrets.token_hex(6), secrets.token_hex(32)
        principal = f"'{user}'@'127.0.0.1'"
        runtime.admin(f"CREATE USER {principal} IDENTIFIED BY '{password}';")
        if role != 'public':
            runtime.admin(f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{database}`.* TO {principal};")
        accounts[role] = {'username': user, 'password': password, 'grant_host': '127.0.0.1'}
    bindings = {'viksale_board_20261115': database,
                'vs_board_public_view': 'qa743view_' + secrets.token_hex(6),
                'vs_board_placement_edges': 'qa743edge_' + secrets.token_hex(6),
                **{'vs_new_board_' + r: a['username'] for r, a in accounts.items()}}
    aliases = {'viksale_board_20261115': 'OWNED_BOARD_SCHEMA',
               'vs_board_public_view': 'LOCKED_PUBLIC_VIEW_DEFINER',
               'vs_board_placement_edges': 'LOCKED_PLACEMENT_EDGE_DEFINER',
               **{'vs_new_board_' + r: 'ROLE_' + r.upper() for r in accounts}}
    receipt = {'fresh_empty_schema_verified': True, 'ddl': [], 'binding_adaptations': aliases,
               'source_columns_constraints_and_relations_changed': False,
               'fixture_principal_scope': 'DML on fresh synthetic Board schema; public uses source object grants',
               'target_least_privilege_claimed': False}
    report['board_schema'] = receipt
    entries = {e['path']: e for e in manifest['ddl']}
    for number, name in enumerate(BOARD_ORDER, 1):
        runtime.phase = 'BOARD_DDL_' + str(number)
        raw = pin(board_root, entries['ddl/' + name])
        sql = raw.decode('utf-8-sig')
        for old, new in bindings.items():
            sql = sql.replace(old, new)
        need('viksale_board_20261115' not in sql and 'vs_new_board_' not in sql, 'BOARD_BINDING_NOT_ADAPTED')
        guard_sql(sql)
        runtime.admin(sql, database)
        receipt['ddl'].append({'path': name, 'source_sha256': digest(raw),
                               'executed_adapted_sha256': digest(sql.encode('utf-8')), 'status': 'PASS'})
    relations = runtime.admin('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE();', database).splitlines()
    need(set(REQUIRED_RELATIONS) <= set(relations) and len(relations) == 86, 'BOARD_RELATION_CLOSURE')
    receipt['relation_count'] = len(relations)
    runtime.phase = 'SYNTHETIC_PRINCIPALS'
    runtime.admin(REFERENCE_SQL, database)
    password = secrets.token_hex(32)
    encoded = runtime._run(runtime.php_cli_args + ['-r', 'echo password_hash(stream_get_contents(STDIN), PASSWORD_DEFAULT);'],
                           data=password.encode()).stdout
    need(re.fullmatch(rb'\$2y\$[0-9]{2}\$[./A-Za-z0-9]{53}', encoded), 'SYNTHETIC_PASSWORD_HASH')
    hashed = "CONVERT(X'" + encoded.hex() + "' USING utf8mb4)"
    owner_email, staff_email = RECIPIENTS['customer_login'], RECIPIENTS['staff_login']
    runtime.admin(
        f"INSERT INTO user_accounts(id,email,password_hash,display_name,email_verified_at,phone,phone_verified_at,is_active,seller_type) "
        f"VALUES({OWNER_ID},'{owner_email}',{hashed},'QA743 Fixture Owner','2026-01-01 05:00:00','+70000000000','2026-01-01 05:00:00',1,'private'); "
        f"INSERT INTO users(id,username,name,email,password_hash,role,is_active) VALUES({STAFF_ID},'qa743_moderator','QA743 Fixture Staff',"
        f"'{staff_email}',{hashed},'admin',1); "
        f"INSERT INTO vs_admin_roles(admin_id,role) VALUES({STAFF_ID},'moderator');", database)
    del encoded, hashed
    storage = {}
    for name in ('client-sessions', 'staff-sessions', 'draft-photos', 'tmp', 'logs', 'shop-strip-media'):
        path = runtime.private_dir / 'state' / name
        path.mkdir(mode=0o700, parents=True)
        storage[name] = str(path)
    keys = {name: secrets.token_hex(32) for name in ('customer', 'staff', 'device', 'placement', 'remember', 'customer_sso', 'staff_sso')}
    config = {'version': 1, 'enabled': True, 'board_origin': runtime.origin, 'shop_origin': runtime.shop_origin,
              'storage': storage, 'keys': keys,
              'mail': {'enabled': True, 'test_only': True,
                       'test_policy': {'enabled': True, 'profile': 'viksale.closed-test-smtp/v1',
                                       'host': '127.0.0.1', 'port': sink.server_address[1], 'auth_token': sink.token,
                                       'allowlist': {k: [v] for k, v in RECIPIENTS.items()}}},
              'database': {'name': database, 'host': '127.0.0.1', 'port': runtime.mysql_port,
                           'server_version': runtime.mysql_version, 'accounts': accounts},
              'features': {'customer_security': {'enabled': True, 'device_actions': False, 'login_review': False},
                           'placement': {'enabled': True, 'policy': {'mode': 'force_off',
                                        'start': '2026-01-01 00:00:00', 'until': '2026-01-02 00:00:00'}}},
              'registration': {'enabled': False, 'mode': 'HOSTED_NATIVE_EMAIL'}}
    write_private(runtime.app_root / 'config/qa743-runtime.json', json.dumps(config, separators=(',', ':')).encode())
    for name in manifest['config']:
        write_private(runtime.app_root / 'config' / name, read_file(board_root / 'config', name))
    (runtime.app_root / 'private/web-files').mkdir(mode=0o700, exist_ok=True)
    additions = (
        ('attachment/full-board.php', 'config/full-board.php'),
        ('attachment/board-http-router.php', 'public_html/__qa743_board_router.php'),
        ('attachment/public-database.php', 'public_html/config/database.php'),
    )
    receipt['attachments'] = []
    for origin, target in additions:
        body = read_file(package, origin)
        write_private(runtime.app_root / target, body)
        if target.startswith('public_html/'):
            (runtime.app_root / target).chmod(0o644)
        runtime._run(runtime.php_cli_args + ['-l', str(runtime.app_root / target)], timeout=15)
        receipt['attachments'].append({'input_path': origin, 'runtime_relative_path': target,
                                       'sha256': digest(body), 'additive': True})
    callback = read_file(mail_root, 'candidate/private/test-mail/ClosedTestLoginMail.php')
    need(digest(callback) == '36b609d0463d06476f644b61a94f74656e583141826353ade525abc9201270e4', 'MAIL_CALLBACK_PIN')
    write_private(runtime.app_root / 'private/test-mail/ClosedTestLoginMail.php', callback)
    receipt['closed_mail_callback_sha256'] = digest(callback)
    for role in ('client-sessions', 'staff-sessions'):
        need(not any(Path(storage[role]).iterdir()), 'SESSION_STORE_NOT_EMPTY')
    counts = runtime.admin('SELECT ' + ','.join('(SELECT COUNT(*) FROM ' + t + ')' for t in COUNT_TABLES) + ';', database)
    need(counts == '\t'.join('0' for _ in COUNT_TABLES), 'HTTP_RECORDS_NOT_EMPTY')
    report['fixture'] = {'synthetic_only': True, 'owner_id': OWNER_ID, 'staff_id': STAFF_ID,
                         'staff_permission_role': 'moderator', 'principal_seed_count': 2,
                         'session_injection': False, 'preselected_or_seeded_otp': False,
                         'initial_native_record_counts': dict.fromkeys(COUNT_TABLES, 0),
                         'initial_php_session_stores_empty': True, 'initial_photo_store_empty': True,
                         'test_recipient_domain_is_invalid': True, 'separate_purpose_allowlists': True,
                         'reference_sql_sha256': digest(REFERENCE_SQL.encode('utf-8')),
                         'private_carrier_exported': False, 'password_or_hash_exported': False}
    return {'database': database, 'staff_password': password, 'owner_id': OWNER_ID, 'staff_id': STAFF_ID}
