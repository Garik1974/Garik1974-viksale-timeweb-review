"""One forced overlap in the disposable QA72 MySQL; application PHP stays pinned.

Two distinct synthetic PHP sessions belong to the same buyer. A third, local
test connection holds the already seeded stock row. The first request waits
there; the other waits on that request's unique idempotency-key record. A single
Performance Schema snapshot must show this chain before the test releases it.
Only fixed metadata and timings are published; keys, cookies and DB credentials
remain inside the disposable private directory.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import threading
import time

CONTROLLER_PHP = r'''<?php
declare(strict_types=1);
$pdo = null;
try {
    if ($argc !== 5 || !preg_match('/^qa72shop_[a-f0-9]{14}$/', $argv[2])) exit(2);
    $cfg = parse_ini_file($argv[1], true, INI_SCANNER_RAW)['client'];
    $pdo = new PDO('mysql:unix_socket=' . $cfg['socket'] . ';dbname=' . $argv[2],
                   $cfg['user'], $cfg['password'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
    $pdo->beginTransaction();
    $row = $pdo->query('SELECT qty FROM vs_biz_stock WHERE product_id=32055 AND wh_id=32100 FOR UPDATE')->fetchColumn();
    if ($row === false) throw new RuntimeException('NO_FIXTURE_ROW');
    $cid = (int)$pdo->query('SELECT CONNECTION_ID()')->fetchColumn();
    file_put_contents($argv[3], json_encode(['connection_id'=>$cid,'locked_stock_rows'=>1]), LOCK_EX);
    $deadline = microtime(true) + 12;
    while (!is_file($argv[4])) {
        if (microtime(true) > $deadline) throw new RuntimeException('GATE_TIMEOUT');
        usleep(10000);
        clearstatcache(true, $argv[4]);
    }
    $pdo->commit();
    exit(0);
} catch (Throwable $e) {
    if ($pdo instanceof PDO && $pdo->inTransaction()) $pdo->rollBack();
    exit(2);
}
'''


def wait_edges(runtime, database):
    if not re.fullmatch(r'qa72shop_[a-f0-9]{14}', database):
        raise ValueError('PRIVATE_DATABASE_NAME')
    sql = """
    SELECT rt.TRX_MYSQL_THREAD_ID, bt.TRX_MYSQL_THREAD_ID,
           dl.OBJECT_NAME, IFNULL(dl.INDEX_NAME,''), dl.LOCK_TYPE,
           dl.LOCK_MODE, dl.LOCK_STATUS,
           IF(tw.PROCESSLIST_DB = '%s','CURRENT_FIXTURE','OTHER'),
           IF(tw.PROCESSLIST_USER = 'root','CONTROLLER','APP'),
           w.REQUESTING_ENGINE_TRANSACTION_ID, w.BLOCKING_ENGINE_TRANSACTION_ID,
           dl.ENGINE_TRANSACTION_ID, bl.ENGINE_TRANSACTION_ID,
           rt.TRX_STATE, bt.TRX_STATE,
           bl.OBJECT_NAME, IFNULL(bl.INDEX_NAME,''), bl.LOCK_TYPE, bl.LOCK_MODE, bl.LOCK_STATUS,
           w.REQUESTING_THREAD_ID, w.BLOCKING_THREAD_ID,
           IF(tb.PROCESSLIST_USER = 'root','CONTROLLER','APP')
    FROM performance_schema.data_lock_waits w
    JOIN performance_schema.data_locks dl
      ON dl.ENGINE = w.ENGINE AND dl.ENGINE_LOCK_ID = w.REQUESTING_ENGINE_LOCK_ID
    JOIN performance_schema.data_locks bl
      ON bl.ENGINE = w.ENGINE AND bl.ENGINE_LOCK_ID = w.BLOCKING_ENGINE_LOCK_ID
    JOIN information_schema.innodb_trx rt ON rt.TRX_ID = w.REQUESTING_ENGINE_TRANSACTION_ID
    JOIN information_schema.innodb_trx bt ON bt.TRX_ID = w.BLOCKING_ENGINE_TRANSACTION_ID
    JOIN performance_schema.threads tw ON tw.PROCESSLIST_ID = rt.TRX_MYSQL_THREAD_ID
    JOIN performance_schema.threads tb ON tb.PROCESSLIST_ID = bt.TRX_MYSQL_THREAD_ID
    WHERE dl.OBJECT_SCHEMA = '%s'
      AND dl.OBJECT_NAME IN ('vs_biz_stock','vs_shop_checkouts')
    ORDER BY tw.PROCESSLIST_ID, dl.OBJECT_NAME
    """ % (database, database)
    raw = runtime.admin(sql)
    rows = []
    for line in raw.splitlines():
        cells = line.split('\t')
        if len(cells) != 23:
            raise ValueError('LOCK_WAIT_SHAPE')
        rows.append(dict(zip(('requesting_connection_id','blocking_connection_id',
                              'object','index','lock_type','lock_mode','lock_status',
                              'schema_scope','requesting_role',
                              'requesting_transaction_id','blocking_transaction_id',
                              'requested_lock_transaction_id','blocking_lock_transaction_id',
                              'requesting_transaction_state','blocking_transaction_state',
                              'blocking_object','blocking_index','blocking_lock_type','blocking_lock_mode','blocking_lock_status',
                              'requesting_lock_creator_thread_id','blocking_lock_creator_thread_id','blocking_role'),
                             [int(cells[0]),int(cells[1]),*cells[2:]], strict=True)))
    return rows


def lock_chain(rows, controller):
    stock = [r for r in rows if r['object'] == 'vs_biz_stock'
             and r['blocking_connection_id'] == controller
             and r['requesting_role'] == 'APP'
             and r['blocking_role'] == 'CONTROLLER'
             and r['schema_scope'] == 'CURRENT_FIXTURE'
             and r['lock_status'] == 'WAITING'
             and r['requesting_transaction_state'] == 'LOCK WAIT'
             and r['blocking_object'] == 'vs_biz_stock'
             and r['blocking_lock_status'] == 'GRANTED'
             and r['requesting_transaction_id'] == r['requested_lock_transaction_id']
             and r['blocking_transaction_id'] == r['blocking_lock_transaction_id']]
    for first in stock:
        dup = [r for r in rows if r['object'] == 'vs_shop_checkouts'
               and r['index'] == 'uq_idem'
               and r['blocking_connection_id'] == first['requesting_connection_id']
               and r['requesting_connection_id'] != first['requesting_connection_id']
               and r['requesting_role'] == 'APP'
               and r['blocking_role'] == 'APP'
               and r['schema_scope'] == 'CURRENT_FIXTURE'
               and r['lock_status'] == 'WAITING'
               and r['requesting_transaction_state'] == 'LOCK WAIT'
               and r['blocking_transaction_state'] == 'LOCK WAIT'
               and r['blocking_transaction_id'] == first['requesting_transaction_id']
               and r['requesting_transaction_id'] != first['requesting_transaction_id']
               and r['blocking_object'] == 'vs_shop_checkouts'
               and r['blocking_index'] == 'uq_idem'
               and r['blocking_lock_status'] == 'GRANTED'
               and r['requesting_transaction_id'] == r['requested_lock_transaction_id']
               and r['blocking_transaction_id'] == r['blocking_lock_transaction_id']]
        if dup:
            return [first, dup[0]]
    return []


def simultaneous_checkout(runtime, database, buyer_cookie, csrf, body, idem,
                          request, need, failure_code, report):
    sessions = runtime.app_root / 'private' / 'sessions'
    second_cookie = secrets.token_hex(24)
    second_session = sessions / ('sess_' + second_cookie)
    with second_session.open('xb') as f:
        f.write((sessions / ('sess_' + buyer_cookie)).read_bytes())
    second_session.chmod(0o600)
    gate = runtime.private_dir / 'qa73-stock-gate.php'
    ready = runtime.private_dir / 'qa73-stock-gate-ready.json'
    release = runtime.private_dir / 'qa73-stock-gate-release'
    gate.write_text(CONTROLLER_PHP, encoding='utf-8')
    gate.chmod(0o600)
    controller = subprocess.Popen(
        [*runtime.php_cli_args, str(gate), str(runtime._root_cnf), database,
         str(ready), str(release)], env=runtime._env(), cwd=runtime.private_dir,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    timings = [{}, {}]
    responses = []
    pool = None
    report['concurrency'] = {
        'session_context':'two independent synthetic PHP sessions of one buyer',
        'same_buyer':True, 'same_idempotency_key':True, 'same_request_body':True,
        'server':'lighttpd mod_cgi with independent PHP-CGI processes',
        'application_php_modified':False,
        'gate':'temporary lock of one synthetic stock row by a separate local test connection',
        'overlap_proven':False,
        'owner_resolution':'ENGINE_TRANSACTION_ID -> INNODB_TRX.TRX_MYSQL_THREAD_ID; P_S THREAD_ID identifies lock-object creator',
        'request_body_sha256': [hashlib.sha256(json.dumps(body, separators=(',', ':')).encode()).hexdigest()] * 2,
    }
    try:
        deadline = time.monotonic() + 3
        while not ready.is_file() and time.monotonic() < deadline:
            need(controller.poll() is None, 'CONCURRENCY_GATE_EXITED')
            time.sleep(0.02)
        need(ready.is_file(), 'CONCURRENCY_GATE_NOT_READY')
        gate_info = json.loads(ready.read_text())
        need(gate_info.get('locked_stock_rows') == 1, 'CONCURRENCY_GATE_NOT_ONE_ROW')
        cid = gate_info['connection_id']
        report['concurrency']['controller_connection_id'] = cid
        barrier = threading.Barrier(3)
        origin_ns = time.monotonic_ns()

        def worker(n, cookie):
            barrier.wait(timeout=3)
            timings[n]['request_started_ms'] = round((time.monotonic_ns()-origin_ns)/1e6, 3)
            try:
                result = request(runtime, 'POST', '/api/v7/shop/checkout',
                                 cookie='vssid=' + cookie, csrf=csrf, body=body, idem=idem)
                timings[n]['http_status'] = result[0]
                return result
            finally:
                timings[n]['request_finished_ms'] = round((time.monotonic_ns()-origin_ns)/1e6, 3)

        pool = ThreadPoolExecutor(max_workers=2)
        futures = [pool.submit(worker, n, cookie)
                   for n,cookie in enumerate((buyer_cookie,second_cookie))]
        barrier.wait(timeout=3)
        chain = []
        last_rows = []
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            last_rows = wait_edges(runtime, database)
            chain = lock_chain(last_rows, cid)
            if chain:
                break
            if any(f.done() for f in futures):
                break
            time.sleep(0.025)
        observed_ms = round((time.monotonic_ns()-origin_ns)/1e6, 3)
        report['concurrency'].update(
            snapshot_observed_ms=observed_ms,
            lock_waits_snapshot=last_rows,
            overlap_proven=bool(chain),
            snapshot_contains_two_app_connections=len({r['requesting_connection_id'] for r in last_rows if r['requesting_role'] == 'APP'}) == 2,
            session_lock_did_not_serialize=bool(chain),
            unique_key_contention_observed=bool(chain))
        release.write_bytes(b'release only this synthetic row lock\n')
        report['concurrency']['gate_released_ms'] = round((time.monotonic_ns()-origin_ns)/1e6,3)
        for future in futures:
            responses.append(future.result(timeout=12))
        report['concurrency']['http_request_timings'] = timings
        report['checkout_http'] = [r[0] for r in responses]
        report['checkout_codes'] = [None if r[0] == 200 else failure_code(r[2]) for r in responses]
        report['checkout_response_summaries'] = []
        for response in responses:
            try:
                observed = json.loads(response[2])
            except (ValueError,UnicodeDecodeError):
                observed = {}
            report['checkout_response_summaries'].append({
                'http':response[0],
                'checkout_id':observed.get('checkout_id'),
                'orders':[{k:item.get(k) for k in ('id','number')} for item in observed.get('orders',[]) if isinstance(item,dict)],
                'pay_need':observed.get('pay',{}).get('need'),
                'error_code':None if response[0] == 200 else failure_code(response[2]),
            })
        need(chain, 'CONCURRENT_DB_OVERLAP_NOT_PROVEN')
        need(max(x['request_started_ms'] for x in timings)
             < min(x['request_finished_ms'] for x in timings), 'HTTP_INTERVALS_DO_NOT_OVERLAP')
        need(sorted(r[0] for r in responses) == [200,409], 'CONCURRENT_RESPONSE_CONTRACT')
        loser = next(r for r in responses if r[0] == 409)
        need(failure_code(loser[2]) == 'IN_PROGRESS', 'CONCURRENT_DUPLICATE_ERROR_CONTRACT')
        need(controller.wait(timeout=3) == 0, 'CONCURRENCY_GATE_RELEASE_FAILED')
        return next(r[2] for r in responses if r[0] == 200)
    finally:
        if not release.exists():
            release.write_bytes(b'release only this synthetic row lock\n')
        report['concurrency']['gate_release_requested_in_finally'] = release.exists()
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
        if controller.poll() is None:
            try:
                controller.wait(timeout=3)
            except subprocess.TimeoutExpired:
                controller.terminate()
                controller.wait(timeout=3)
        report['concurrency']['controller_stopped_in_finally'] = controller.poll() is not None
        report['concurrency']['controller_exit_code'] = controller.returncode
