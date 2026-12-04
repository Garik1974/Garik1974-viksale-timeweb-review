<?php
declare(strict_types=1);

// Complete native route map with an explicit hosted environment boundary.
$deny = static function (int $status = 404): never {
    http_response_code($status);
    header('Content-Type: text/plain; charset=UTF-8');
    header('Cache-Control: no-store');
    exit($status === 405 ? 'Method not allowed.' : 'Not found.');
};
require_once dirname(__DIR__) . '/private/hosting/FullBoardEnvironment.php';
vsFullBoardAssertRequest();
header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'");
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('X-Frame-Options: DENY');
header('X-Robots-Tag: noindex, nofollow');
$uri = (string)($_SERVER['REQUEST_URI'] ?? '/');
if (strlen($uri) > 8192) {
    $deny(414);
}
$raw = parse_url($uri, PHP_URL_PATH);
if (!is_string($raw) || !str_starts_with($raw, '/')) {
    $deny();
}
$path = rawurldecode($raw);
if (str_contains($path, '//') || preg_match('~[\\\\:\x00-\x20\x7f]|%[0-9a-f]{2}~i', $path)) {
    $deny();
}
foreach (explode('/', $path) as $segment) {
    if ($segment !== '' && ($segment[0] === '.' || str_ends_with($segment, '.'))) {
        $deny();
    }
}
if ($raw === $path && in_array($path, ['/shop-sso.php', '/account/shop-sso'], true)) {
    require __DIR__ . '/full-customer-shop-sso-entry.php';
    exit;
}
if ($raw === '/api/v7/dict') {
    require_once __DIR__ . '/lib/BoardDraftDictionary.php';
    $method = (string)($_SERVER['REQUEST_METHOD'] ?? '');
    [$status, $headers, $body] = \VikSale\Board\DraftPhoto\BoardDraftDictionary::respond(
        $method, explode('?', $uri, 2)[1] ?? '', (string)($_SERVER['HTTP_IF_NONE_MATCH'] ?? ''),
        static function (string $relative): string|false {
            $file = dirname(__DIR__) . '/' . $relative;
            return !is_file($file) || is_link($file) ? false : file_get_contents($file, false, null, 0, 65536);
        },
    );
    http_response_code($status);
    foreach ($headers as $name => $value) header($name . ': ' . $value);
    if ($method !== 'HEAD') echo $body;
    exit;
}
// The reviewed admin router owns its exact POST/API allowlist, staff cookie,
// CSRF/Origin checks and scoped CSP. Never replace the public front controller.
if ($path === '/admin2' || str_starts_with($path, '/admin2/')
    || preg_match('~^/api/v7/admin/(?:login|dash|dash-kit)$~D', $path)) {
    require __DIR__ . '/staff-dispatch.php';
    exit;
}
// Saved searches use PATCH and DELETE at these exact paths inside the existing client cookie scope.
$savedSearchRoutes = [
    '/account/api/saved-searches' => ['GET'=>'list', 'POST'=>'create'],
    '/account/api/saved-searches/session' => ['GET'=>'session'],
    '/account/api/saved-searches/search-open' => ['POST'=>'search-open'],
    '/account/api/saved-searches/searches-off' => ['POST'=>'searches-off'],
];
$savedSearchMethods = $savedSearchRoutes[$path] ?? null;
if ($raw === $path && preg_match('~\A/account/api/saved-searches/([1-9][0-9]{0,18})\z~D', $path, $savedSearchMatch)) {
    $savedSearchMethods = ['PATCH'=>'rename', 'DELETE'=>'delete'];
    define('VIKSALE_SAVED_SEARCH_ID', $savedSearchMatch[1]);
}
if ($raw === $path && $savedSearchMethods !== null) {
    $savedMethod = $_SERVER['REQUEST_METHOD'] ?? '';
    if (!isset($savedSearchMethods[$savedMethod])) {
        header('Allow: ' . implode(', ', array_keys($savedSearchMethods)));
        $deny(405);
    }
    define('VIKSALE_CLIENT_ENTRY', true);
    define('VIKSALE_SAVED_SEARCH_ACTION', $savedSearchMethods[$savedMethod]);
    require __DIR__ . '/client-saved-searches-api.php';
    exit;
}
// Native package72 guest browsing. Mutating/provider actions remain unregistered.
if ($raw === $path && in_array($path, ['/travel', '/travel/', '/api/v7/travel'], true)) {
    if (!in_array($_SERVER['REQUEST_METHOD'] ?? '', ['GET','HEAD'], true)) { header('Allow: GET, HEAD'); $deny(405); }
    if ($path === '/travel') { header('Location: /travel/', true, 303); exit; }
    define('VIKSALE_TRAVEL_BROWSE_ENTRY', true);
    if ($path === '/api/v7/travel') { require __DIR__ . '/travel-api-entry.php'; exit; }
    header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'");
    require __DIR__ . '/travel-entry.php';
    exit;
}
// Customer routes have a separate cookie, database principal and exact allowlist.
if ($path === '/account' || str_starts_with($path, '/account/')) {
    require __DIR__ . '/customer-dispatch.php';
    exit;
}
if (!in_array($_SERVER['REQUEST_METHOD'] ?? '', ['GET', 'HEAD'], true)) {
    header('Allow: GET, HEAD');
    $deny(405);
}
if ($path === '/messages' || $path === '/messages/') {
    require_once __DIR__ . '/lib/ClientMessageAddress.php';
    $target = ClientMessageAddress::parse((string)($_SERVER['QUERY_STRING'] ?? ''));
    if ($target === null) $deny(400);
    header('Location: ' . ClientMessageAddress::path($target), true, 302);
    header('Cache-Control: no-store');
    exit;
}
if ($raw === $path && ($path === '/shop' || str_starts_with($path, '/shop/')
    || $path === '/market' || str_starts_with($path, '/market/'))) {
    $destination = match (true) {
        $path === '/shop/admin' => '/shop/admin/',
        str_starts_with($path, '/shop/') => $path,
        default => '/shop/',
    };
    header('Location: ' . vsFullBoardShopOrigin() . $destination, true, 303);
    header('Cache-Control: no-store');
    exit;
}
if (in_array($path, ['/admin', '/admin/'], true)) {
    header('Location: /admin2/?s=ads', true, 303);
    header('Cache-Control: no-store');
    exit;
}
$mimes = [
    'css' => 'text/css; charset=UTF-8', 'js' => 'text/javascript; charset=UTF-8',
    'png' => 'image/png', 'jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg',
    'gif' => 'image/gif', 'webp' => 'image/webp', 'avif' => 'image/avif',
    'svg' => 'image/svg+xml', 'ico' => 'image/x-icon',
    'woff2' => 'font/woff2', 'woff' => 'font/woff',
];
if (preg_match('~^/(?:assets|img|images|uploads|css)/~', $path)) {
    $ext = strtolower(pathinfo($path, PATHINFO_EXTENSION));
    if (!isset($mimes[$ext]) || ($ext === 'svg' && str_starts_with($path, '/uploads/'))) {
        $deny();
    }
    if ($raw !== $path) $deny();
    $file = vsFullBoardPrivateWebFile(substr($path, 1), true);
    if ($file === null) $deny();
    $etag = '"' . hash_file('sha256', $file) . '"';
    header('Content-Type: ' . $mimes[$ext]);
    header('Cache-Control: private, no-store');
    header('ETag: ' . $etag);
    if (($_SERVER['HTTP_IF_NONE_MATCH'] ?? '') === $etag) {
        http_response_code(304);
        exit;
    }
    header('Content-Length: ' . filesize($file));
    if ($_SERVER['REQUEST_METHOD'] !== 'HEAD') {
        readfile($file);
    }
    exit;
}
if ($uri === $raw && $raw === $path && preg_match('~^/shop-strip/media/([1-9][0-9]{0,9})/([a-f0-9]{64})\.webp$~D', $path, $shopPhoto)) {
    $productId = (int)$shopPhoto[1];
    if ($productId > 4294967295) $deny();
    require_once dirname(__DIR__) . '/private/shop-strip/BoardShopStrip.php';
    try {
        $image = \VikSale\Board\ShopStrip\BoardShopStrip::local()?->image($productId, $shopPhoto[2]);
    } catch (Throwable $error) {
        error_log('BOARD_LOCAL_SHOP_STRIP_IMAGE_UNAVAILABLE class=' . get_class($error));
        $deny();
    }
    if (!is_string($image)) $deny();
    header('Content-Type: image/webp');
    header('Content-Length: ' . strlen($image));
    header('Cache-Control: no-store');
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') echo $image;
    exit;
}
if (preg_match('~^/ad/([1-9][0-9]{0,9})/photo/([1-9][0-9]{0,9})\.webp$~D', $path, $photoRoute)) {
    if ((int)$photoRoute[1] > 2147483647 || (int)$photoRoute[2] > 2147483647) $deny();
    require_once __DIR__ . '/config/database.php';
    require_once __DIR__ . '/src/PublishedListingPhotos.php';
    try {
        $image = (new \VikSale\Board\PublishedListingPhotos(boardPublicDatabase()))
            ->image((int)$photoRoute[1], (int)$photoRoute[2]);
    } catch (Throwable $error) {
        error_log('BOARD_LOCAL_PHOTO_UNAVAILABLE class=' . get_class($error));
        $deny();
    }
    if (!is_string($image)) $deny();
    header('Content-Type: image/webp');
    header('Content-Length: ' . strlen($image));
    header('Cache-Control: no-store');
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') echo $image;
    exit;
}
// Reviewed public ad projection; no staff or customer bootstrap is included.
if (preg_match('~^/ad/[1-9][0-9]{0,9}/$~D', $path)) {
    define('VS_NEW_BOARD_LOCAL', true);
    header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'");
    $adDatabase = static function (): PDO {
        require_once __DIR__ . '/config/database.php';
        return boardPublicDatabase();
    };
    require __DIR__ . '/ad-entry.php';
    exit;
}
// Package 69 read-only document index, exact legacy aliases and installed documents.
if ($raw === $path && ($path === '/rules/' || str_starts_with($path, '/pages/'))) {
    require_once __DIR__ . '/src/BoardPublicDocumentation.php';
    if (\VikSale\Board\PublicDocuments\BoardPublicDocumentation::accepts($path)) {
        define('VS_NEW_BOARD_LOCAL', true);
        require __DIR__ . '/legal-route-entry.php';
        exit;
    }
}
// Package 38 read-only help and public information. Keep guest write routes unregistered.
if (in_array($path, ['/help/', '/about/', '/about/values/', '/about/contacts/', '/safety/', '/apps/',
        '/pages/help-center/', '/pages/faq/', '/pages/support/', '/pages/contacts/', '/pages/scam-alert/'], true)
    || preg_match('~^/help/[a-z0-9-]{2,64}/$~D', $path)) {
    define('VS_NEW_BOARD_LOCAL', true);
    require __DIR__ . '/public-support-entry.php';
    exit;
}
// All private paths and unknown handlers are rejected before any application include.
if (!in_array($path, ['/', '/index.php', '/search/', '/category/'], true)
    && !preg_match('~^/category/[^/.]+/$~uD', $path)) {
    $deny();
}
define('VS_NEW_BOARD_LOCAL', true);
header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'");
require __DIR__ . '/index.php';
