<?php
declare(strict_types=1);

/**
 * Environment boundary for the complete working board, not the portable route subset.
 * No user identity is derived from a host, source address, Basic Auth user or fixture.
 * Provision config/full-board.php outside public_html; never expose or commit that file.
 */
function vsFullBoardRoot(): string
{
    return dirname(__DIR__, 2);
}

function vsFullBoardDocumentRoot(): string
{
    $expected = vsFullBoardRoot() . '/public_html';
    $resolved = realpath($expected);
    $reported = realpath((string)($_SERVER['DOCUMENT_ROOT'] ?? ''));
    if ($resolved !== $expected || is_link($expected) || !is_dir($expected)
        || (PHP_SAPI !== 'cli' && $reported !== $expected)) {
        throw new RuntimeException('HOSTED_DOCUMENT_ROOT_MISMATCH');
    }
    return $expected;
}

function vsFullBoardConfig(): array
{
    static $config;
    if (is_array($config)) return $config;
    $file = vsFullBoardRoot() . '/config/full-board.php';
    if (!is_file($file) || is_link($file)) throw new RuntimeException('HOSTED_CONFIG_REQUIRED');
    $value = require $file;
    if (!is_array($value) || ($value['version'] ?? null) !== 1 || ($value['enabled'] ?? null) !== true) {
        throw new RuntimeException('HOSTED_CONFIG_NOT_ENABLED');
    }
    foreach (['board_origin', 'shop_origin'] as $name) vsFullBoardParseOrigin($value[$name] ?? null);
    if ($value['board_origin'] === $value['shop_origin']) throw new RuntimeException('HOSTED_ORIGINS_NOT_SEPARATE');
    return $config = $value;
}

function vsFullBoardParseOrigin(mixed $value): string
{
    if (!is_string($value) || strlen($value) > 300 || preg_match('/[\x00-\x20\x7f\\\\]/', $value)) {
        throw new RuntimeException('HOSTED_HTTPS_ORIGIN_INVALID');
    }
    $parts = parse_url($value);
    $host = is_array($parts) ? ($parts['host'] ?? '') : '';
    if (!is_array($parts) || ($parts['scheme'] ?? '') !== 'https'
        || !preg_match('/\A(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?\z/D', $host)
        || str_ends_with($host, '.localhost') || str_ends_with($host, '.invalid')
        || array_intersect(['user', 'pass', 'path', 'query', 'fragment'], array_keys($parts))
        || (isset($parts['port']) && $parts['port'] !== 443)
        || $value !== 'https://' . $host) {
        throw new RuntimeException('HOSTED_HTTPS_ORIGIN_INVALID');
    }
    return $host;
}

function vsFullBoardOrigin(): string { return vsFullBoardConfig()['board_origin']; }
function vsFullBoardShopOrigin(): string { return vsFullBoardConfig()['shop_origin']; }

function vsFullBoardAuthorityMatches(string $authority): bool
{
    $host = vsFullBoardParseOrigin(vsFullBoardOrigin());
    return in_array(strtolower($authority), [$host, $host . ':443'], true);
}

/**
 * Timeweb staging compatibility: its verified HTTPS frontend reports "On".
 * Normalize this exact observed spelling only for the canonical review host and
 * provider hints. These hints are not an unforgeable TLS attestation; Apache
 * separately requires the existing preview password. No application identity,
 * session factor, Origin or CSRF state is manufactured here.
 */
function vsFullBoardNormalizeProviderHttps(array &$server, string $canonicalHost, string $sapi): void
{
    if (in_array($sapi, ['apache2handler', 'fpm-fcgi', 'cgi-fcgi'], true)
        && ($server['HTTPS'] ?? null) === 'On'
        && is_string($server['HTTP_HOST'] ?? null)
        && in_array(strtolower($server['HTTP_HOST']), [$canonicalHost, $canonicalHost . ':443'], true)
        && ($server['HTTP_X_HTTPS'] ?? null) === '1'
        && ($server['HTTP_X_FORWARDED_PROTO'] ?? null) === 'https') {
        $server['HTTPS'] = 'on';
    }
}

/** Existing native transport predicate, after the entrypoint compatibility step. */
function vsFullBoardTransportMatches(array $server): bool
{
    return in_array($server['HTTPS'] ?? '', ['on', '1'], true)
        && is_string($server['HTTP_HOST'] ?? null) && vsFullBoardAuthorityMatches($server['HTTP_HOST']);
}

/** Canonical hosted request; the provider spelling is normalized before native guards. */
function vsFullBoardAssertRequest(): void
{
    vsFullBoardDocumentRoot();
    $host = vsFullBoardParseOrigin(vsFullBoardOrigin());
    vsFullBoardNormalizeProviderHttps($_SERVER, $host, PHP_SAPI);
    $authority = strtolower((string)($_SERVER['HTTP_HOST'] ?? ''));
    if (!in_array(PHP_SAPI, ['apache2handler', 'fpm-fcgi', 'cgi-fcgi'], true)
        || !in_array($_SERVER['HTTPS'] ?? '', ['on', '1'], true)
        || !in_array($authority, [$host, $host . ':443'], true)) {
        http_response_code(404);
        header('Cache-Control: no-store');
        exit;
    }
    if (!defined('VIKSALE_HOSTED_REQUEST')) define('VIKSALE_HOSTED_REQUEST', true);
}

function vsFullBoardStorage(string $name): string
{
    $allowed = ['client-sessions', 'staff-sessions', 'draft-photos', 'tmp', 'logs', 'shop-strip-media'];
    $paths = vsFullBoardConfig()['storage'] ?? [];
    $path = in_array($name, $allowed, true) ? ($paths[$name] ?? null) : null;
    $web = vsFullBoardDocumentRoot();
    $resolved = is_string($path) ? realpath($path) : false;
    if ($web === false || $resolved === false || !str_starts_with($path, '/')
        || $resolved !== $path || is_link($path) || !is_dir($path) || !is_writable($path)
        || $resolved === $web || str_starts_with($resolved . '/', $web . '/')) {
        throw new RuntimeException('HOSTED_PRIVATE_STORAGE_REQUIRED');
    }
    return $resolved;
}

/** Independent random keys; never derive application keys from database credentials. */
function vsFullBoardKey(string $purpose): string
{
    if (!in_array($purpose, ['customer', 'staff', 'device', 'placement', 'remember', 'customer_sso', 'staff_sso'], true)) {
        throw new LogicException('HOSTED_KEY_PURPOSE_INVALID');
    }
    $keys = vsFullBoardConfig()['keys'] ?? [];
    $value = $keys[$purpose] ?? null;
    if (!is_string($value) || !preg_match('/\A[a-f0-9]{64}\z/D', $value)
        || count(array_keys($keys, $value, true)) !== 1) {
        throw new RuntimeException('HOSTED_RANDOM_KEY_REQUIRED');
    }
    return hex2bin($value);
}

/** Native SSO signs with the configured hex string, shared unchanged with the shop verifier. */
function vsFullBoardSigningKey(string $purpose): string
{
    if (!in_array($purpose, ['customer_sso', 'staff_sso'], true)) throw new LogicException('HOSTED_SSO_KEY_PURPOSE');
    vsFullBoardKey($purpose);
    return vsFullBoardConfig()['keys'][$purpose];
}

function vsFullBoardFeature(string $name): array
{
    $features = vsFullBoardConfig()['features'] ?? [];
    $value = is_array($features) ? ($features[$name] ?? []) : null;
    if (!is_array($value)) throw new RuntimeException('HOSTED_FEATURE_CONFIG_INVALID');
    return $value;
}

/** Role names select a configured principal, never a request parameter. */
function vsFullBoardDatabaseAccount(string $role): array
{
    if (!preg_match('/\A[a-z][a-z0-9_-]{1,39}\z/D', $role)) throw new LogicException('HOSTED_DATABASE_ROLE_INVALID');
    $database = vsFullBoardConfig()['database'] ?? [];
    $account = $database['accounts'][$role] ?? null;
    $name = is_array($account) ? ($account['database'] ?? $database['name'] ?? null) : null;
    $host = is_array($account) ? ($account['host'] ?? $database['host'] ?? null) : null;
    $port = is_array($account) ? ($account['port'] ?? $database['port'] ?? null) : null;
    if (!is_array($account) || !is_string($name) || !preg_match('/\A[a-zA-Z0-9_]{1,64}\z/D', $name)
        || in_array(strtolower($name), ['mysql', 'sys', 'information_schema', 'performance_schema', 'viksale_board_20261115'], true)
        || !is_string($host) || !preg_match('/\A[a-zA-Z0-9.-]{1,253}\z/D', $host)
        || !is_int($port) || $port < 1 || $port > 65535 || $port === 13316
        || !is_string($account['username'] ?? null) || !preg_match('/\A[a-zA-Z0-9_]{1,64}\z/D', $account['username'])
        || str_starts_with($account['username'], 'vs_new_board_')
        || !is_string($account['password'] ?? null) || $account['password'] === ''
        || !is_string($account['grant_host'] ?? null) || !preg_match('/\A[a-zA-Z0-9.%:_-]{1,255}\z/D', $account['grant_host'])) {
        throw new RuntimeException('HOSTED_DATABASE_ROLE_NOT_CONFIGURED');
    }
    return ['database' => $name, 'host' => $host, 'port' => $port,
        'username' => $account['username'], 'password' => $account['password'], 'grant_host' => $account['grant_host']];
}

function vsFullBoardMysqlVersionAllowed(mixed $actual): bool
{
    $expected = vsFullBoardConfig()['database']['server_version'] ?? null;
    return is_string($actual) && is_string($expected) && $expected !== ''
        && hash_equals($expected, $actual) && stripos($actual, 'mariadb') === false
        && version_compare($actual, '8.0', '>=');
}

function vsFullBoardAssertDatabase(PDO $pdo, string $role): array
{
    $account = vsFullBoardDatabaseAccount($role);
    if ($pdo->getAttribute(PDO::ATTR_DRIVER_NAME) !== 'mysql'
        || $pdo->getAttribute(PDO::ATTR_ERRMODE) !== PDO::ERRMODE_EXCEPTION
        || $pdo->getAttribute(PDO::ATTR_EMULATE_PREPARES)
        || $pdo->getAttribute(PDO::ATTR_PERSISTENT)) throw new RuntimeException('HOSTED_DATABASE_OPTIONS_MISMATCH');
    $identity = $pdo->query('SELECT DATABASE() AS db, CURRENT_USER() AS account, VERSION() AS version, @@port AS port, CONNECTION_ID() AS cid')->fetch(PDO::FETCH_ASSOC);
    if (!is_array($identity) || ($identity['db'] ?? null) !== $account['database']
        || ($identity['account'] ?? null) !== $account['username'] . '@' . $account['grant_host']
        || (int)($identity['port'] ?? 0) !== $account['port']
        || !preg_match('/\A[1-9][0-9]*\z/D', (string)($identity['cid'] ?? ''))
        || !vsFullBoardMysqlVersionAllowed($identity['version'] ?? null)) {
        throw new RuntimeException('HOSTED_DATABASE_IDENTITY_MISMATCH');
    }
    return $identity;
}

function vsFullBoardDatabase(string $role): PDO
{
    static $connections = [];
    if (isset($connections[$role])) return $connections[$role];
    $account = vsFullBoardDatabaseAccount($role);
    $options = [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES => false, PDO::ATTR_PERSISTENT => false, PDO::ATTR_TIMEOUT => 5];
    if (defined('PDO::MYSQL_ATTR_MULTI_STATEMENTS')) $options[constant('PDO::MYSQL_ATTR_MULTI_STATEMENTS')] = false;
    try {
        $pdo = new PDO('mysql:host=' . $account['host'] . ';port=' . $account['port'] . ';dbname=' . $account['database'] . ';charset=utf8mb4',
            $account['username'], $account['password'], $options);
        $pdo->exec("SET SESSION time_zone = '+00:00'");
        vsFullBoardAssertDatabase($pdo, $role);
    } catch (PDOException) {
        throw new RuntimeException('HOSTED_DATABASE_UNAVAILABLE');
    }
    // Schema-specific least-privilege checks remain in native handlers/install contracts.
    return $connections[$role] = $pdo;
}

function vsFullBoardRemoteAddress(): string
{
    $ip = $_SERVER['REMOTE_ADDR'] ?? null;
    if (!is_string($ip) || filter_var($ip, FILTER_VALIDATE_IP) === false) throw new RuntimeException('HOSTED_REMOTE_ADDRESS_REQUIRED');
    return $ip;
}

function vsFullBoardIpMask(): string
{
    $bytes = inet_pton(vsFullBoardRemoteAddress());
    if ($bytes === false) throw new RuntimeException('HOSTED_REMOTE_ADDRESS_REQUIRED');
    return strlen($bytes) === 4
        ? inet_ntop(substr($bytes, 0, 3) . "\0") . '/24'
        : inet_ntop(substr($bytes, 0, 6) . str_repeat("\0", 10)) . '/48';
}

/** Resolve only a manifest source name; callers supply trusted static names, never request paths. */
function vsFullBoardSourcePath(string $relative): string
{
    if (preg_match('~\A(?:www|private)/[A-Za-z0-9_./-]+\z~D', $relative) !== 1
        || str_contains($relative, '..') || str_contains($relative, '//')) throw new RuntimeException('HOSTED_SOURCE_NAME_INVALID');
    if (str_starts_with($relative, 'www/') && vsFullBoardPrivateWebKnown(substr($relative, 4))) {
        $file = vsFullBoardPrivateWebFile(substr($relative, 4));
        if ($file === null) throw new RuntimeException('HOSTED_SOURCE_PIN_MISMATCH');
        return $file;
    }
    return vsFullBoardRoot() . '/' . (str_starts_with($relative, 'www/') ? 'public_html/' . substr($relative, 4) : $relative);
}

/** Final package pins are generated after all original-byte transformations, outside DocumentRoot. */
function vsFullBoardVerifySource(string $relative): string
{
    static $pins;
    if (!is_array($pins)) {
        $file = vsFullBoardRoot() . '/config/source-pins.json';
        if (!is_file($file) || is_link($file) || filesize($file) > 2097152) throw new RuntimeException('HOSTED_SOURCE_MANIFEST_REQUIRED');
        $manifest = json_decode((string)file_get_contents($file), true, 6, JSON_THROW_ON_ERROR);
        if (!is_array($manifest) || ($manifest['schema'] ?? null) !== 'viksale.full-board-source-pins.v1'
            || !is_array($manifest['files'] ?? null)) throw new RuntimeException('HOSTED_SOURCE_MANIFEST_INVALID');
        $pins = $manifest['files'];
    }
    $sha = $pins[$relative] ?? null;
    $file = vsFullBoardSourcePath($relative);
    clearstatcache(true, $file);
    $stat = @lstat($file);
    if (!is_string($sha) || !preg_match('/\A[a-f0-9]{64}\z/D', $sha)
        || !$stat || ($stat['mode'] & 0170000) !== 0100000 || ($stat['nlink'] ?? 0) !== 1
        || is_link($file) || realpath($file) !== $file || $stat['size'] < 1 || $stat['size'] > 2097152
        || !hash_equals($sha, (string)hash_file('sha256', $file))) throw new RuntimeException('HOSTED_SOURCE_PIN_MISMATCH');
    return $file;
}

/**
 * A real deployment transport returns true only after accepting the message for delivery.
 * There is no mail(), console, local outbox or browser-code fallback.
 */
function vsFullBoardMailReady(): bool
{
    $mail = vsFullBoardConfig()['mail'] ?? [];
    return is_array($mail) && ($mail['enabled'] ?? null) === true && ($mail['send'] ?? null) instanceof Closure;
}

function vsFullBoardMail(string $kind, #[SensitiveParameter] string $to, string $subject, #[SensitiveParameter] string $body): bool
{
    if (!in_array($kind, ['customer_login', 'staff_login'], true)
        || filter_var($to, FILTER_VALIDATE_EMAIL) === false || preg_match('/[\r\n]/', $to . $subject)
        || !vsFullBoardMailReady()) return false;
    try {
        return (vsFullBoardConfig()['mail']['send'])($kind, $to, $subject, $body) === true;
    } catch (Throwable) {
        error_log('HOSTED_MAIL_NOT_ACCEPTED');
        return false;
    }
}

require_once __DIR__ . '/PrivateWebFiles.php';

require_once dirname(__DIR__) . '/board-database.php';
