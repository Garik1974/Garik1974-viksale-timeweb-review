<?php
/** QA743 test observer only. Does not dispatch, authenticate or alter app globals. */
declare(strict_types=1);
(static function (): void {
    $cfg = json_decode((string)file_get_contents(__DIR__ . '/observer.json'), true, 16, JSON_THROW_ON_ERROR);
    $start = hrtime(true);
    $label = (string)($_SERVER['HTTP_X_QA743_PROBE'] ?? '');
    $allowed = [
        'guest-checkout' => ['POST', '/api/v7/shop/checkout'],
        'csrf-denial' => ['POST', '/api/v7/shop/checkout'],
        'guest-admin' => ['GET', '/api/v7/admin/dash-shop'],
        'cart' => ['POST', '/api/v7/shop/cart-set'],
        'checkout-a' => ['POST', '/api/v7/shop/checkout'],
        'checkout-b' => ['POST', '/api/v7/shop/checkout'],
        'p55-orders' => ['GET', '/api/v7/shop/orders'],
        'p59-order' => ['GET', '/api/v7/admin/dash-shop'],
    ];
    $uri = (string)($_SERVER['REQUEST_URI'] ?? '');
    $path = (string)parse_url($uri, PHP_URL_PATH);
    $shape = $allowed[$label] ?? null;
    $guard = is_array($shape)
        && ($_SERVER['REQUEST_METHOD'] ?? '') === $shape[0] && $path === $shape[1]
        && ($_SERVER['HTTP_HOST'] ?? '') === 'qa743-shop.example.test'
        && ($_SERVER['REMOTE_ADDR'] ?? '') === '127.0.0.1'
        && !empty($_SERVER['HTTPS'])
        && realpath((string)($_SERVER['SCRIPT_FILENAME'] ?? '')) === $cfg['webroot'] . '/index.php'
        && realpath((string)($_SERVER['DOCUMENT_ROOT'] ?? '')) === $cfg['webroot'];
    $queryOk = $path === '/api/v7/admin/dash-shop'
        ? (array_keys($_GET) === ['action', 'id'] && ($_GET['action'] ?? '') === 'order'
            && is_string($_GET['id'] ?? null) && preg_match('/^VS-\d{6}-\d{5}$/D', $_GET['id']) === 1)
        : $_GET === [];
    $guard = $guard && $queryOk;
    register_shutdown_function(static function () use ($cfg, $start, $label, $shape, $guard): void {
        $seen = []; $unknown = 0; $pinsOk = true;
        foreach (get_included_files() as $file) {
            if ($file === __FILE__) continue;
            $prefix = $cfg['webroot'] . '/';
            if (str_starts_with($file, $prefix)) {
                $rel = 'public_html/' . substr($file, strlen($prefix));
                if (isset($cfg['pins'][$rel])) {
                    $seen[] = $rel;
                    $pinsOk = $pinsOk && hash_equals($cfg['pins'][$rel], (string)hash_file('sha256', $file));
                    continue;
                }
            }
            $unknown++;
        }
        sort($seen, SORT_STRING);
        $required = ['PDO', 'pdo_mysql', 'mbstring', 'ctype', 'json', 'session', 'hash', 'openssl', 'filter', 'fileinfo', 'iconv', 'sodium'];
        $extensions = [];
        foreach ($required as $ext) $extensions[$ext] = extension_loaded($ext);
        $last = error_get_last();
        $lastType = is_array($last) && in_array($last['type'] ?? null,
            [E_ERROR,E_PARSE,E_CORE_ERROR,E_COMPILE_ERROR,E_USER_ERROR,E_RECOVERABLE_ERROR], true)
            ? (int)$last['type'] : null;
        $row = [
            'probe' => isset($shape) ? $label : 'UNKNOWN', 'method' => $shape[0] ?? 'UNKNOWN',
            'route' => $shape[1] ?? 'UNKNOWN', 'started_monotonic_ns' => $start,
            'finished_monotonic_ns' => hrtime(true), 'pid' => getmypid(),
            'http' => http_response_code() ?: 200, 'entry' => 'public_html/index.php',
            'transport_and_route_guard' => $guard, 'included_source_paths' => $seen,
            'included_pins_match' => $pinsOk, 'unknown_includes' => $unknown,
            'legacy_adapter_included' => in_array('public_html/__viksale_dispatch.php', $seen, true),
            'php_version' => PHP_VERSION, 'php_sapi' => PHP_SAPI, 'extensions' => $extensions,
            'sodium_secretbox' => function_exists('sodium_crypto_secretbox'),
            'fatal_error_type' => $lastType,
        ];
        file_put_contents($cfg['trace'], json_encode($row, JSON_UNESCAPED_SLASHES) . "\n", FILE_APPEND | LOCK_EX);
    });
    if (!$guard) {
        http_response_code(400);
        header('Content-Type: application/json');
        echo '{"error":{"code":"OBSERVER_ROUTE_GUARD"}}';
        exit;
    }
})();
