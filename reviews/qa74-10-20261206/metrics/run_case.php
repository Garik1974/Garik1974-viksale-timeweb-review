<?php
declare(strict_types=1);
/**
 * QA74-10 isolated native metric cases. No application bootstrap, login, cron,
 * publication, notification or payment entry point is loaded.
 * Root owns the disposable mysqld instance/DB and always drops it afterwards.
 */
ini_set('display_errors', '0');
ini_set('log_errors', '0');
date_default_timezone_set('UTC');
umask(0077);
const QA_MANIFEST_SHA = 'a59991be0f63f4e34edbd5e317223b9de5a6b0fff0c569e7b50da21df73b399c';
const QA_PLAN_SHA = '5a16580452ed16a8acd5389552dfd8e1231bf451478978393368e3bdc8fbc689';
const QA_SCHEMA_SHA = '54c1c234aef432c395b2c24982c4f48d9c303c01ccf941e783ba2fbc2e3fd7d1';
const QA_FREEZE_SHA = '876900a665a376e6d2be3c0b8eaa0877a4b87992236c133340653d000a3bebc0';
const QA_NATIVE = [
    'src/lib/dash/VsDash.php' => 'e54b5613f649841abcfcf986155163178a2f4d3f56dd017a0c58068746845571',
    'src/lib/dash/config59.php' => 'c77bb9248add8906940a8069303c1735ab8d33625f1709789ec79a09b5699204',
    'src/lib/growth/Stat.php' => 'a59ce9bb4ae8e2152f7eeb67c3b6f920d06473d17059a845b70bf67c4eda4f2b',
    'src/lib/growth/Core.php' => '6c38186da2ac3117ccfd9c7692c9595547becbaec12e4e2a2df8329112b8703a',
];
final class QaBlocked extends RuntimeException {}
function qaNeed(bool $ok, string $code): void { if (!$ok) throw new QaBlocked($code); }
function qaUtc(): string { return gmdate('Y-m-d\TH:i:s\Z'); }
function qaFile(string $relative, string $sha): string {
    $file = __DIR__ . '/' . $relative;
    $exists = is_file($file) && !is_link($file);
    $actual = $exists ? hash_file('sha256', $file) : null;
    if (!$exists || $actual !== $sha)
        $GLOBALS['qa_result']['observations']['input_failure'] = ['path'=>$relative,'expected_sha256'=>$sha,'observed_sha256'=>$actual];
    qaNeed($exists, 'INPUT_FILE_MISSING');
    qaNeed($actual === $sha, 'INPUT_HASH_MISMATCH');
    $raw = file_get_contents($file);
    qaNeed(is_string($raw), 'INPUT_READ_FAILED');
    return $raw;
}
function qaJson(string $relative, string $sha): array {
    $value = json_decode(qaFile($relative, $sha), true, 64, JSON_THROW_ON_ERROR);
    qaNeed(is_array($value), 'INPUT_JSON_SHAPE');
    return $value;
}
function qaSourceFile(string $file): string {
    foreach (array_keys(QA_NATIVE) as $p) if ($file === __DIR__ . '/' . $p) return $p;
    return $file === __FILE__ ? 'run_case.php' : 'OTHER';
}
function qaStop(Throwable $e): array {
    $out = ['reason' => $e instanceof QaBlocked ? $e->getMessage() : 'UNEXPECTED_THROWABLE',
            'class' => get_class($e), 'source_file' => qaSourceFile($e->getFile()), 'line' => $e->getLine()];
    if ($e instanceof PDOException) {
        $state = (string)($e->errorInfo[0] ?? $e->getCode());
        $out['sqlstate'] = preg_match('/^[A-Z0-9]{5}$/D', $state) ? $state : 'UNCLASSIFIED';
        $out['driver_code'] = is_numeric($e->errorInfo[1] ?? null) ? (int)$e->errorInfo[1] : null;
    }
    return $out;
}
function qaStep(string $name, callable $fn): array {
    $row = ['step' => $name, 'started_utc' => qaUtc()];
    $GLOBALS['qa_current_step'] = $name;
    try {
        $facts = $fn(); qaNeed(is_array($facts), 'STEP_FACTS_SHAPE');
        $row += ['status' => 'PASS', 'facts' => $facts, 'finished_utc' => qaUtc()];
        $GLOBALS['qa_result']['steps'][] = $row;
        return $facts;
    } catch (Throwable $e) {
        $row += ['status' => 'BLOCKED', 'stop' => qaStop($e), 'finished_utc' => qaUtc()];
        $GLOBALS['qa_result']['steps'][] = $row;
        throw $e;
    }
}
/* Explicit module fixture adapters. They are never installed in the app. */
function db(): PDO { return $GLOBALS['qa_pdo']; }
function feature(string $key): bool { return (bool)($GLOBALS['qa_flags'][$key] ?? false); }
function tariff(string $key, $default = null) { return $default; }
function qaTables(): array {
    $rows = db()->query('SHOW TABLES')->fetchAll(PDO::FETCH_COLUMN);
    sort($rows, SORT_STRING); return $rows;
}
function qaCount(string $table): int {
    qaNeed(in_array($table, $GLOBALS['qa_selected_tables'], true), 'TABLE_OUTSIDE_SELECTED_SET');
    return (int)db()->query('SELECT COUNT(*) FROM ' . $table)->fetchColumn();
}
function qaReadActivity(): array {
    $rows = vsdRows('SELECT is_user, COUNT(*) n FROM vs_dash_online WHERE last_seen > :t GROUP BY is_user',
                    ['t' => time() - 300], $onlineOk);
    $seen = vsdOne('SELECT COUNT(*) FROM vs_dash_seen_day WHERE day = :day', ['day' => vsdDay()['day']], $seenOk);
    $groups = [0 => 0, 1 => 0];
    foreach ($rows as $r) {
        qaNeed(in_array((int)$r['is_user'], [0,1], true), 'ACTIVITY_GROUP_SHAPE');
        $groups[(int)$r['is_user']] = (int)$r['n'];
    }
    return ['online_ok' => (bool)$onlineOk, 'seen_ok' => (bool)$seenOk,
            'guest_rows' => $onlineOk ? $groups[0] : null,
            'user_rows' => $onlineOk ? $groups[1] : null,
            'online_rows' => $onlineOk ? array_sum($groups) : null,
            'seen_today' => $seenOk && $seen !== null ? (int)$seen : null];
}
function qaActExpect(int $guests, int $users, int $seen): array {
    $v = qaReadActivity();
    qaNeed($v['online_ok'] && $v['seen_ok'], 'ACTIVITY_CONSUMER_UNAVAILABLE');
    qaNeed($v['guest_rows'] === $guests && $v['user_rows'] === $users && $v['seen_today'] === $seen, 'ACTIVITY_VALUE_MISMATCH');
    return $v;
}
function qaSession(): void {
    if (session_status() === PHP_SESSION_ACTIVE) session_write_close();
    session_id('');
    $_SESSION = [];
    qaNeed(session_start(), 'SESSION_START_FAILED');
    qaNeed($_SESSION === [], 'SESSION_NOT_EMPTY');
}
function qaRunActivity(array $case, string $variant): void {
    $fixture = $case['fixture'];
    $_SERVER['HTTP_USER_AGENT'] = $variant === 'bot' ? $fixture['ua_negative'] : $fixture['ua_positive'];
    if ($variant === 'absent') {
        qaStep('ACT_ABSENT_NATIVE_CONSUMER', function (): array {
            $v = qaReadActivity();
            qaNeed(!$v['online_ok'] && !$v['seen_ok'] && $v['online_rows'] === null && $v['seen_today'] === null, 'ABSENT_SOURCE_BECAME_ZERO');
            return $v;
        });
        return;
    }
    if ($variant === 'no_session') {
        qaStep('ACT_NO_SESSION_NATIVE_GUARD', function (): array {
            qaNeed(session_status() !== PHP_SESSION_ACTIVE, 'UNEXPECTED_ACTIVE_SESSION');
            vsdTouch(32002);
            return qaActExpect(0,0,0);
        });
        return;
    }
    qaSession();
    if ($variant === 'bot') {
        qaStep('ACT_BOT_NATIVE_GUARD', function (): array { vsdTouch(32002); return qaActExpect(0,0,0); });
        return;
    }
    $t0 = time();
    qaStep('ACT_GUEST_NATIVE_TOUCH', function (): array { vsdTouch(0); return qaActExpect(1,0,0); });
    qaStep('ACT_IDENTITY_CHANGE_NATIVE_TOUCH', function () use ($t0): array {
        qaNeed(time() - $t0 < 60, 'ACT_WINDOW_ELAPSED');
        vsdTouch(32002);
        $v = qaActExpect(0,1,1);
        qaNeed(($_SESSION['vsd_t_identity'] ?? '') === vsdDay()['day'] . ':32002', 'ACT_IDENTITY_MARKER_MISMATCH');
        return $v + ['identity_changed_without_wait' => true];
    });
    qaStep('ACT_REPEAT_NATIVE_TOUCH', function () use ($t0): array {
        qaNeed(time() - $t0 < 60, 'ACT_WINDOW_ELAPSED');
        vsdTouch(32002); return qaActExpect(0,1,1) + ['no_duplicate_seen' => true];
    });
    qaSession();
    qaStep('ACT_SECOND_SESSION_NATIVE_TOUCH', function (): array { vsdTouch(0); return qaActExpect(1,1,1); });
    qaStep('ACT_FINAL_NATIVE_SELECT', function (): array { return qaActExpect(1,1,1); });
}
function qaReadAdSource(): array {
    $r = db()->query('SELECT COUNT(*) n, COUNT(DISTINCT user_id) u, COUNT(DISTINCT net_h) h, MIN(OCTET_LENGTH(net_h)) lo, MAX(OCTET_LENGTH(net_h)) hi FROM vs_dash_ad_src')->fetch(PDO::FETCH_ASSOC);
    return ['rows' => (int)$r['n'], 'distinct_user_ids' => (int)$r['u'], 'distinct_network_hashes' => (int)$r['h'],
            'network_hash_bytes_min' => $r['lo'] === null ? null : (int)$r['lo'], 'network_hash_bytes_max' => $r['hi'] === null ? null : (int)$r['hi']];
}
function qaAdEvent(array $event): void {
    $_SERVER['REMOTE_ADDR'] = $event['remote_addr'];
    vsdAdSource((int)$event['ad_id'], (int)$event['user_id']);
}
function qaAdConsumer(bool $expectGroup): array {
    $rows = vsdSuspicious(5, $ok);
    qaNeed($ok === true, 'ADSOURCE_CONSUMER_UNAVAILABLE');
    $uids = array_values(array_filter($rows, static fn($r) => ($r['kind'] ?? '') === 'uid'));
    $nets = array_values(array_filter($rows, static fn($r) => ($r['kind'] ?? '') === 'net'));
    qaNeed(count($uids) === 0, 'ADSOURCE_USER_LOOKUP_OUTSIDE_SCOPE');
    if (!$expectGroup) {
        qaNeed(count($rows) === 0, 'ADSOURCE_THRESHOLD_MISMATCH');
        return ['ok' => true, 'uid_entries' => 0, 'net_entries' => 0];
    }
    qaNeed(count($nets) === 1 && count($rows) === 1, 'ADSOURCE_GROUP_COUNT');
    $r = $nets[0]; $masked = preg_match('/^[0-9a-f]{4}…$/uD', (string)($r['net'] ?? '')) === 1;
    qaNeed((int)$r['n'] === 5 && (int)$r['accounts'] === 2 && $masked, 'ADSOURCE_GROUP_VALUES');
    return ['ok' => true, 'uid_entries' => 0, 'net_entries' => 1, 'net_count' => 5, 'accounts' => 2, 'network_output_mask_valid' => true];
}
function qaRunAdSource(array $case): void {
    $events = $case['fixture']['events'];
    qaNeed(count($events) === 5, 'ADSOURCE_FIXTURE_COUNT');
    qaStep('ADSOURCE_FIRST_FOUR_NATIVE_WRITES', function () use ($events): array {
        foreach (array_slice($events,0,4) as $event) qaAdEvent($event);
        $v = qaReadAdSource();
        qaNeed($v === ['rows'=>4,'distinct_user_ids'=>2,'distinct_network_hashes'=>1,'network_hash_bytes_min'=>8,'network_hash_bytes_max'=>8], 'ADSOURCE_STORAGE_SHAPE');
        return $v;
    });
    qaStep('ADSOURCE_BELOW_THRESHOLD_NATIVE_READ', static fn(): array => qaAdConsumer(false));
    qaStep('ADSOURCE_FIFTH_NATIVE_WRITE_AND_READ', function () use ($events): array { qaAdEvent($events[4]); return qaAdConsumer(true); });
    qaStep('ADSOURCE_DUPLICATE_NATIVE_WRITE_AND_READ', function () use ($events): array {
        qaAdEvent($events[0]); $v = qaAdConsumer(true);
        qaNeed(qaCount('vs_dash_ad_src') === 5, 'ADSOURCE_DUPLICATE_NOT_IGNORED');
        return $v + ['table_rows'=>5,'duplicate_ignored'=>true];
    });
}
function qaStageSpool(array $files): array {
    $out = [];
    foreach ($files as $f) {
        qaNeed(preg_match('/^ev-[0-9]{12}\.log$/D', $f['name']) === 1, 'SPOOL_NAME_INVALID');
        qaNeed($f['name'] !== 'ev-' . gmdate('YmdHi') . '.log', 'SPOOL_CURRENT_MINUTE');
        $raw = qaFile($f['path'], $f['sha256']);
        qaNeed(strlen($raw) === $f['bytes'], 'SPOOL_SIZE_MISMATCH');
        $target = $GLOBALS['qa_spool'] . '/' . $f['name'];
        qaNeed(!file_exists($target) && !file_exists($target . '.work'), 'SPOOL_NOT_FRESH');
        qaNeed(file_put_contents($target, $raw, LOCK_EX) === strlen($raw), 'SPOOL_WRITE_FAILED');
        qaNeed(hash_file('sha256', $target) === $f['sha256'], 'SPOOL_COPY_HASH');
        $out[] = ['name'=>$f['name'],'bytes'=>$f['bytes'],'sha256'=>$f['sha256']];
    }
    return $out;
}
function qaAggregate(): array {
    $r = vsgStatAggregate(30);
    qaNeed(empty($r['busy']) && !isset($r['msg']), 'AGGREGATOR_NOT_READY');
    $out = [];
    foreach (['files','pv','tm','replayed','ms'] as $k) {
        qaNeed(isset($r[$k]) && is_int($r[$k]) && $r[$k] >= 0, 'AGGREGATOR_RESULT_SHAPE');
        $out[$k] = $r[$k];
    }
    return $out;
}
function qaMetricRow(string $section, string $day): ?array {
    $st = db()->prepare('SELECT section,pv,visitors,sec FROM vsg_stat_day WHERE day=? AND section=?');
    $st->execute([$day,$section]); $r = $st->fetch(PDO::FETCH_ASSOC);
    if (!$r) return null;
    return ['section'=>(string)$r['section'],'pv'=>(int)$r['pv'],'visitors'=>(int)$r['visitors'],'sec'=>(int)$r['sec']];
}
function qaReadGrowth(string $day): array {
    $avg = vsdAverageTime($day);
    return ['cohort'=>qaMetricRow('_consented',$day),'all'=>qaMetricRow('_all',$day),
            'average'=>['ok'=>(bool)$avg['ok'],'value'=>$avg['value'] === null ? null : (int)$avg['value']]];
}
function qaNoPendingSpool(): bool {
    return count(glob($GLOBALS['qa_spool'] . '/ev-*.log') ?: []) === 0
        && count(glob($GLOBALS['qa_spool'] . '/ev-*.log.work') ?: []) === 0;
}
function qaRunGrowth(array $case, string $variant, array $manifest): void {
    $files = $manifest['growth_spool_fixtures'][$variant] ?? [];
    qaNeed(count($files) > 0, 'GROWTH_VARIANT_FIXTURE_MISSING');
    $day = $case['fixture']['day'];
    qaNeed(time() > (int)$case['fixture']['time_origin_unix'] + 150, 'FIXTURE_CLOCK_NOT_CLOSED');
    qaStep('GROWTH_STAGE_EXACT_SYNTHETIC_SPOOL', function () use ($files): array {
        return ['files'=>qaStageSpool($files),'synthetic_module_boundary'=>true,'native_http_receiver_executed'=>false];
    });
    qaStep('GROWTH_NATIVE_AGGREGATE', function () use ($files,$variant): array {
        $r = qaAggregate();
        qaNeed($r['files'] === count($files) && $r['replayed'] === 0, 'GROWTH_FILES_OR_REPLAY_MISMATCH');
        if ($variant === 'positive') qaNeed($r['pv'] === 5 && $r['tm'] === 5, 'GROWTH_EVENT_COUNTS');
        qaNeed(qaNoPendingSpool(), 'GROWTH_SPOOL_NOT_RETIRED');
        return $r + ['pending_spool_files'=>0];
    });
    $facts = qaStep('GROWTH_NATIVE_AVERAGE_CONSUMER', function () use ($day,$variant): array {
        $v = qaReadGrowth($day); $co = $v['cohort']; $avg = $v['average'];
        if ($variant === 'positive') {
            qaNeed($co === ['section'=>'_consented','pv'=>3,'visitors'=>2,'sec'=>180], 'GROWTH_COHORT_MISMATCH');
            qaNeed($v['all'] === ['section'=>'_all','pv'=>5,'visitors'=>3,'sec'=>390], 'GROWTH_ALL_MISMATCH');
            qaNeed($avg === ['ok'=>true,'value'=>90], 'GROWTH_AVERAGE_MISMATCH');
        } elseif ($variant === 'legacy_only' || $variant === 'time_flag_off') {
            qaNeed($co === null && $avg === ['ok'=>false,'value'=>null], 'GROWTH_ABSENT_COHORT_BECAME_VALUE');
        } elseif ($variant === 'anonymous_only') {
            qaNeed(is_array($co) && $co['visitors'] === 0 && $co['sec'] === 0 && $avg === ['ok'=>false,'value'=>null], 'GROWTH_NO_VISITORS_BECAME_ZERO');
        } elseif ($variant === 'valid_zero') {
            qaNeed(is_array($co) && $co['visitors'] === 1 && $co['sec'] === 0 && $avg === ['ok'=>true,'value'=>0], 'GROWTH_VALID_ZERO_MISMATCH');
        } else throw new QaBlocked('VARIANT_UNEXPECTED');
        return $v;
    });
    if ($variant === 'positive') {
        qaStep('GROWTH_NATIVE_REPLAY', function () use ($files,$day,$facts): array {
            qaStageSpool($files); $r = qaAggregate();
            qaNeed($r['replayed'] === 3 && $r['files'] === 3, 'GROWTH_REPLAY_COUNT');
            qaNeed(qaReadGrowth($day) === $facts, 'GROWTH_REPLAY_CHANGED_AGGREGATE');
            $markers = (int)db()->query("SELECT COUNT(*) FROM vsg_settings WHERE LEFT(k,11)='stat_spool.'")->fetchColumn();
            qaNeed($markers === 3 && qaNoPendingSpool(), 'GROWTH_REPLAY_RETIRE_OR_MARKERS');
            return $r + ['aggregate_unchanged'=>true,'marker_rows'=>$markers,'retired_files'=>true];
        });
    }
}
function qaRemoveOwned(string $path): bool {
    if (!file_exists($path) && !is_link($path)) return true;
    if (is_link($path)) return false;
    if (is_file($path)) return unlink($path);
    if (!is_dir($path)) return false;
    foreach (scandir($path) ?: [] as $n) {
        if ($n === '.' || $n === '..') continue;
        if (!qaRemoveOwned($path . '/' . $n)) return false;
    }
    return rmdir($path);
}
$caseId = $argv[1] ?? '';
$variant = $argv[2] ?? '';
$output = $argv[3] ?? '';
$GLOBALS['qa_result'] = [
    'schema'=>'viksale.qa7410.metric-case/v1','case'=>$caseId,'variant'=>$variant,
    'status'=>'BLOCKED','started_utc'=>qaUtc(),'steps'=>[],'stop'=>null,
    'plan_commit'=>'c29b64f74c22d48e76c36bba3b5cb381f42616b5',
    'candidate_tree_reference'=>'62e6393008120c15c99452a866ebab237f3404714229ed76ba2d2001ffc4abf3',
    'application_candidate_acceptance'=>false,'new_authentication_or_role_fixture'=>false,
    'network_mail_payment_cron_browser_consent_execution'=>false,
    'observations'=>[],'warnings'=>[],'source_after'=>[],'private_cleanup'=>['status'=>'NOT_STARTED'],
];
$GLOBALS['qa_flags'] = [];
$GLOBALS['qa_selected_tables'] = [];
$GLOBALS['qa_current_step'] = 'START';
$private = ''; $privateReady = false; $outputSafe = false;
set_error_handler(static function (int $severity, string $message, string $file, int $line): bool {
    if (!(error_reporting() & $severity)) return false;
    if (count($GLOBALS['qa_result']['warnings']) < 20)
        $GLOBALS['qa_result']['warnings'][] = ['severity'=>$severity,'source_file'=>qaSourceFile($file),'line'=>$line];
    return true; // no raw warning/message, path, credential or SQL export
});
ob_start();
try {
    $GLOBALS['qa_current_step'] = 'OWNED_OUTPUT_DIRECTORY';
    $private = rtrim((string)getenv('QA7410_METRICS_PRIVATE_DIR'), '/');
    qaNeed($private !== '' && $private[0] === '/' && is_dir($private) && !is_link($private) && realpath($private) === $private, 'PRIVATE_DIR_GATE');
    qaNeed(array_values(array_diff(scandir($private) ?: [], ['.','..'])) === [], 'PRIVATE_DIR_NOT_EMPTY');
    qaNeed(dirname($output) === $private && basename($output) === 'result.json' && !file_exists($output), 'OUTPUT_PATH_GATE');
    $privateReady = true; $outputSafe = true;
    ini_set('error_log', $private . '/native-errors.log');
    $manifest = qaStep('PINNED_INPUTS', function (): array {
        $m = qaJson('CASE-MANIFEST.json', QA_MANIFEST_SHA);
        qaJson('inputs/ISOLATED-TEST-PLAN.json', QA_PLAN_SHA);
        qaJson('inputs/SCHEMA-BLOCKS.json', QA_SCHEMA_SHA);
        qaJson('inputs/DELIVERY-FREEZE.json', QA_FREEZE_SHA);
        foreach (QA_NATIVE as $p=>$h) qaFile($p,$h);
        $GLOBALS['qa_manifest'] = $m;
        return ['manifest_sha256'=>QA_MANIFEST_SHA,'plan_sha256'=>QA_PLAN_SHA,'schema_sha256'=>QA_SCHEMA_SHA,
                'prior_freeze_sha256'=>QA_FREEZE_SHA,'native_sources_exact'=>4];
    });
    $manifest = $GLOBALS['qa_manifest'];
    $entries = array_values(array_filter($manifest['cases'], static fn($x) => $x['case'] === $caseId && $x['variant'] === $variant));
    qaNeed(count($entries) === 1, 'CASE_VARIANT_NOT_ALLOWED'); $entry = $entries[0];
    $plan = qaJson('inputs/ISOLATED-TEST-PLAN.json', QA_PLAN_SHA);
    $caseRows = array_values(array_filter($plan['cases'], static fn($x) => $x['id'] === $caseId));
    qaNeed(count($caseRows) === 1, 'PLAN_CASE_MISSING'); $case = $caseRows[0];
    $schema = qaJson('inputs/SCHEMA-BLOCKS.json', QA_SCHEMA_SHA);
    $expectedDb = (string)getenv('QA7410_METRICS_EXPECTED_DB');
    qaNeed(preg_match('/^' . preg_quote($entry['db_prefix'],'/') . '[a-f0-9]{12}$/D', $expectedDb) === 1, 'DB_NAME_GATE');
    qaStep('RUNTIME_CAPABILITY', function (): array {
        foreach (['pdo_mysql','mbstring','ctype','fileinfo','iconv','session'] as $ext)
            qaNeed(extension_loaded($ext), 'REQUIRED_EXTENSION_MISSING');
        qaNeed(PHP_VERSION_ID >= 80000 && PHP_SAPI === 'cli', 'PHP_VERSION_OR_SAPI');
        qaNeed(!filter_var(ini_get('allow_url_fopen'), FILTER_VALIDATE_BOOLEAN)
            && !filter_var(ini_get('allow_url_include'), FILTER_VALIDATE_BOOLEAN), 'URL_IO_NOT_DISABLED');
        $disabled = array_map('trim', explode(',', (string)ini_get('disable_functions')));
        foreach (['mail','exec','shell_exec','system','passthru','proc_open','popen','fsockopen','pfsockopen','stream_socket_client'] as $name)
            qaNeed(in_array($name,$disabled,true), 'SIDE_EFFECT_FUNCTION_NOT_DISABLED');
        $r = ['php'=>PHP_VERSION,'sapi'=>PHP_SAPI,'pdo_mysql'=>true,'mbstring'=>true,'url_io_disabled'=>true,
              'network_mail_process_functions_disabled'=>true,'network_namespace_receipt'=>'REQUIRED_FROM_ROOT_WRAPPER'];
        $GLOBALS['qa_result']['runtime'] = $r; return $r;
    });
    qaStep('EXACT_UNIX_SOCKET_EMPTY_DATABASE', function () use ($expectedDb): array {
        $dsn = (string)getenv('QA7410_METRICS_DSN');
        qaNeed(str_starts_with($dsn,'mysql:'), 'DSN_DRIVER_GATE');
        $parts=[];
        foreach (explode(';',substr($dsn,6)) as $p) {
            $kv=explode('=',$p,2); qaNeed(count($kv)===2 && !isset($parts[$kv[0]]), 'DSN_FIELDS_GATE'); $parts[$kv[0]]=$kv[1];
        }
        $keys=array_keys($parts); sort($keys);
        qaNeed($keys === ['charset','dbname','unix_socket'], 'DSN_NETWORK_OR_EXTRA_FIELD');
        qaNeed($parts['dbname']===$expectedDb && $parts['charset']==='utf8mb4' && str_starts_with($parts['unix_socket'],'/'), 'DSN_VALUE_GATE');
        qaNeed(is_file($parts['unix_socket']) || filetype($parts['unix_socket']) === 'socket', 'UNIX_SOCKET_MISSING');
        $pdo = new PDO($dsn,(string)getenv('QA7410_METRICS_USER'),(string)getenv('QA7410_METRICS_PASSWORD'),
                       [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
        $GLOBALS['qa_pdo']=$pdo;
        qaNeed($pdo->query('SELECT DATABASE()')->fetchColumn()===$expectedDb, 'DATABASE_IDENTITY_MISMATCH');
        qaNeed(qaTables()===[], 'DATABASE_NOT_EMPTY');
        $version=(string)$pdo->query('SELECT VERSION()')->fetchColumn();
        qaNeed(preg_match('/^8\.[0-9]+\.[0-9]+/', $version)===1, 'MYSQL_VERSION_GATE');
        $pdo->exec("SET SESSION time_zone='+00:00'");
        $r=['name'=>$expectedDb,'transport'=>'UNIX_SOCKET','preexisting_tables'=>0,'mysql_version'=>$version];
        $GLOBALS['qa_result']['db']=$r; return $r;
    });
    qaStep('EXACT_SELECTED_NATIVE_CREATE_BLOCKS', function () use ($case,$variant,$caseId,$schema): array {
        $selected=($caseId==='ACT-01' && $variant==='absent') ? [] : $case['ddl'];
        $names=[]; $receipts=[];
        foreach ($selected as $pin) {
            $matches=array_values(array_filter($schema['blocks'],static fn($x)=>$x['table']===$pin['table']));
            qaNeed(count($matches)===1,'DDL_BLOCK_MISSING'); $x=$matches[0];
            qaNeed($x['sha256']===$pin['statement_sha256'] && hash('sha256',$x['statement'])===$x['sha256']
                && strlen($x['statement'])===$pin['statement_bytes'], 'DDL_BLOCK_HASH_MISMATCH');
            qaNeed(preg_match('/^CREATE TABLE IF NOT EXISTS '.preg_quote($x['table'],'/').' \(/',$x['statement'])===1, 'DDL_STATEMENT_GATE');
            db()->exec($x['statement']); $names[]=$x['table'];
            $receipts[]=['table'=>$x['table'],'statement_sha256'=>$x['sha256']];
        }
        sort($names,SORT_STRING); $GLOBALS['qa_selected_tables']=$names;
        qaNeed(qaTables()===$names,'SCHEMA_TABLE_SET_MISMATCH');
        return ['tables'=>$names,'blocks'=>$receipts,'package_sql_executed'=>false];
    });
    qaStep('LOAD_EXACT_NATIVE_FUNCTIONS', function () use ($private,$case,$caseId,$variant): array {
        foreach (['sessions','spool','www'] as $name) qaNeed(mkdir($private.'/'.$name,0700), 'PRIVATE_SUBDIR_CREATE_FAILED');
        ini_set('session.save_path',$private.'/sessions');
        ini_set('session.use_cookies','0');
        ini_set('session.use_only_cookies','0');
        ini_set('session.use_strict_mode','1');
        $_SERVER['DOCUMENT_ROOT']=$private.'/www';
        $GLOBALS['qa_spool']=$private.'/spool';
        putenv('VS_STAT_DIR='.$GLOBALS['qa_spool']);
        putenv('VS_DASH_SALT='.bin2hex(random_bytes(32)));
        $GLOBALS['qa_flags']=$case['fixture']['flags'] ?? [];
        if ($caseId==='GROWTH-01' && $variant==='time_flag_off') $GLOBALS['qa_flags']['growth.stat_time']=false;
        require_once __DIR__.'/src/lib/dash/VsDash.php';
        if ($caseId==='GROWTH-01') require_once __DIR__.'/src/lib/growth/Stat.php';
        return ['native_function_sources_loaded'=>$caseId==='GROWTH-01'?4:2,'app_bootstrap_loaded'=>false,'private_fixture_only'=>true];
    });
    $startMsk=vsdDay()['day']; $startSalt=gmdate('Ymd');
    if ($caseId==='ACT-01') qaRunActivity($case,$variant);
    elseif ($caseId==='ADSRC-01') qaRunAdSource($case);
    elseif ($caseId==='GROWTH-01') {
        qaRunGrowth($case,$variant,$manifest);
    } else throw new QaBlocked('CASE_UNEXPECTED');
    qaStep('FINAL_MODULE_BOUNDARY', function () use ($caseId,$startMsk,$startSalt): array {
        qaNeed(qaTables()===$GLOBALS['qa_selected_tables'],'UNEXPECTED_TABLE_AFTER_CASE');
        if ($caseId!=='GROWTH-01') qaNeed(vsdDay()['day']===$startMsk && gmdate('Ymd')===$startSalt,'CLOCK_BOUNDARY_INCONCLUSIVE');
        qaNeed(count($GLOBALS['qa_result']['warnings'])===0,'UNEXPECTED_PHP_WARNING');
        qaNeed(strlen((string)ob_get_contents())===0,'UNEXPECTED_NATIVE_OUTPUT');
        return ['selected_table_set_exact'=>true,'auth_fixture_added'=>false,'application_bootstrap_loaded'=>false,
                'clock_day_stable'=>$caseId==='GROWTH-01'?null:true,'native_stdout_bytes'=>0];
    });
    $GLOBALS['qa_result']['status']='PASS';
} catch (Throwable $e) {
    $GLOBALS['qa_result']['stop']=['step'=>$GLOBALS['qa_current_step']]+qaStop($e);
}
finally {
    if (session_status()===PHP_SESSION_ACTIVE) session_write_close();
    foreach (QA_NATIVE as $p=>$h) {
        $ok=is_file(__DIR__.'/'.$p) && hash_file('sha256',__DIR__.'/'.$p)===$h;
        $GLOBALS['qa_result']['source_after'][]=['path'=>$p,'exact'=>$ok,'sha256'=>$h];
        if (!$ok) { $GLOBALS['qa_result']['status']='BLOCKED'; $GLOBALS['qa_result']['stop']??=['step'=>'SOURCE_AFTER','reason'=>'SOURCE_CHANGED']; }
    }
    if ($privateReady) {
        $log=$private.'/native-errors.log'; $classes=[]; $unknown=0; $lines=0;
        if (is_file($log)) {
            if (filesize($log)>8192) $unknown++;
            else foreach (file($log,FILE_IGNORE_NEW_LINES|FILE_SKIP_EMPTY_LINES) ?: [] as $line) {
                $lines++;
                if (preg_match('/dash59 (rows|one): (PDOException) [a-f0-9]{8}/',$line,$m)) $classes[$m[2]]=($classes[$m[2]]??0)+1;
                else $unknown++;
            }
        }
        $expectedErrors=$caseId==='ACT-01' && $variant==='absent' ? 2 : 0;
        $GLOBALS['qa_result']['observations']['native_log']=['lines'=>$lines,'classes'=>$classes,'unclassified'=>$unknown,'expected_absent_source_errors'=>$expectedErrors];
        if ($lines!==$expectedErrors || $unknown!==0) {
            $GLOBALS['qa_result']['status']='BLOCKED';
            $GLOBALS['qa_result']['stop']??=['step'=>'NATIVE_LOG','reason'=>'UNEXPECTED_NATIVE_LOG'];
        }
        $clean=true;
        foreach (['sessions','spool','www','native-errors.log'] as $name) $clean=qaRemoveOwned($private.'/'.$name) && $clean;
        $GLOBALS['qa_result']['private_cleanup']=['status'=>$clean?'PASS':'BLOCKED','scope'=>'Only executor-owned session/spool/www/error-log paths; root drops exact owned DB instance separately.'];
        if (!$clean) { $GLOBALS['qa_result']['status']='BLOCKED'; $GLOBALS['qa_result']['stop']??=['step'=>'PRIVATE_CLEANUP','reason'=>'OWNED_PRIVATE_CLEANUP_FAILED']; }
    }
    putenv('VS_DASH_SALT'); putenv('VS_STAT_DIR');
    if (count($GLOBALS['qa_result']['warnings']) !== 0) {
        $GLOBALS['qa_result']['status']='BLOCKED';
        $GLOBALS['qa_result']['stop']??=['step'=>'FINAL_WARNINGS','reason'=>'UNEXPECTED_PHP_WARNING'];
    }
    $GLOBALS['qa_result']['finished_utc']=qaUtc();
    $GLOBALS['qa_result']['sources']=['manifest_sha256'=>QA_MANIFEST_SHA,'plan_sha256'=>QA_PLAN_SHA,'schema_sha256'=>QA_SCHEMA_SHA,
                                    'native_origin_commit'=>'00d76fdd0c078e675ad673cdfffe02339e819c48'];
    while (ob_get_level()>0) ob_end_clean();
    $json=json_encode($GLOBALS['qa_result'],JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR)."\n";
    if (!$outputSafe || strlen($json)>60000 || file_put_contents($output,$json,LOCK_EX)!==strlen($json)) {
        echo json_encode(['status'=>'BLOCKED','reason'=>'RESULT_OUTPUT_GATE','stop'=>$GLOBALS['qa_result']['stop']],JSON_UNESCAPED_SLASHES)."\n"; exit(2);
    }
    echo json_encode(['status'=>$GLOBALS['qa_result']['status'],'case'=>$caseId,'variant'=>$variant,'steps'=>count($GLOBALS['qa_result']['steps'])],JSON_UNESCAPED_SLASHES)."\n";
    exit($GLOBALS['qa_result']['status']==='PASS'?0:2);
}
