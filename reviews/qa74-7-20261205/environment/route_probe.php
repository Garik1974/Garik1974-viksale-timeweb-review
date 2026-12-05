<?php
declare(strict_types=1);
// Test-only, DB/network-free check of the application dispatcher candidate.
// Usage: php route_probe.php /path/to/candidate/lib/VsPublicBrowse.php
$path = $argv[1] ?? '';
if (!is_file($path) || hash_file('sha256', $path) !== 'e31998e08d799a77be2d2a50d7c44435542455c0ab85c36b9cbba571e5ec9bdc') {
    fwrite(STDERR, "candidate pin mismatch\n");
    exit(2);
}
require $path;
$cases = [
    ['quote_post', '/api/v7/shop/quote', 'POST', 'api', 'quote', 200],
    ['quote_get_denied', '/api/v7/shop/quote', 'GET', 'api', 'quote', 405],
    ['quote_head_denied', '/api/v7/shop/quote', 'HEAD', 'api', 'quote', 405],
    ['quote_delete_denied', '/api/v7/shop/quote', 'DELETE', 'api', 'quote', 405],
    ['checkout_info_get', '/api/v7/shop/checkout-info', 'GET', 'api', 'checkout-info', 200],
    ['checkout_info_post_denied', '/api/v7/shop/checkout-info', 'POST', 'api', 'checkout-info', 405],
    ['cart_get', '/market/cart/', 'GET', 'page', null, 200],
    ['cart_head', '/market/cart/', 'HEAD', 'page', null, 200],
    ['cart_post_denied', '/market/cart/', 'POST', 'page', null, 405],
    ['cart_redirect', '/market/cart', 'GET', 'redirect', null, 200],
    ['done_get', '/market/done/7/', 'GET', 'page', null, 200],
    ['done_head', '/market/done/7/', 'HEAD', 'page', null, 200],
    ['done_bad_id_denied', '/market/done/invalid/', 'GET', null, null, null],
    ['unlisted_api_denied', '/api/v7/shop/not-authorized', 'POST', null, null, null],
];
$rows = [];
$ok = true;
foreach ($cases as [$id, $uri, $method, $kind, $action, $expectedStatus]) {
    $r = vsBrowseRoute($uri);
    $status = $r === null ? null : vsBrowseStatus($r, $method);
    $pass = ($r['kind'] ?? null) === $kind && ($r['action'] ?? null) === $action && $status === $expectedStatus;
    $ok = $ok && $pass;
    $rows[] = ['id'=>$id, 'status'=>$pass ? 'PASS' : 'BLOCKED', 'method'=>$method, 'path'=>$uri,
        'route_kind'=>$r['kind'] ?? null, 'action'=>$r['action'] ?? null, 'dispatch_status'=>$status,
        'native_common_required'=>vsBrowseNeedsNativeCommon($uri, [], $method)];
}
echo json_encode(['schema'=>'viksale.qa747.quote-route-probe/v1', 'scope'=>'pure dispatcher only, not PHP web/DB/browser acceptance',
    'php'=>PHP_VERSION, 'candidate_sha256'=>hash_file('sha256', $path), 'status'=>$ok ? 'PASS' : 'BLOCKED', 'cases'=>$rows], JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES), "\n";
exit($ok ? 0 : 2);
