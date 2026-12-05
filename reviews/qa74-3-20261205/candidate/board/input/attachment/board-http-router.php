<?php
declare(strict_types=1);

// Finite disposable-webserver attachment to the unchanged native dispatcher.
// No request, identity, HTTPS, Origin, cookie, CSRF or session value is supplied
// or rewritten here. Native dispatch/bootstrap/guards remain authoritative.
$method = $_SERVER['REQUEST_METHOD'] ?? '';
$uri = $_SERVER['REQUEST_URI'] ?? '';
$allowed = false;
if (is_string($uri) && strlen($uri) <= 1024 && !preg_match('/[\x00-\x20\x7f\\\\]/', $uri)) {
    if ($method === 'GET') {
        $allowed = in_array($uri, ['/account/login', '/account/', '/account/api/addad/scope-v3', '/admin2/login.php'], true)
            || preg_match('~\A/account/api/addad/photo-preview-v1\?draft_id=[1-9][0-9]{0,9}&photo_id=[1-9][0-9]{0,9}\z~D', $uri) === 1
            || preg_match('~\A/admin2/review\.php\?id=[1-9][0-9]{0,9}(?:&photo=[1-9][0-9]{0,9})?\z~D', $uri) === 1
            || preg_match('~\A/ad/[1-9][0-9]{0,9}/(?:photo/[1-9][0-9]{0,9}\.webp)?\z~D', $uri) === 1;
    } elseif ($method === 'POST') {
        $allowed = in_array($uri, ['/account/api/enter/send', '/account/api/enter/check',
            '/account/api/addad/create-v3', '/account/api/addad/photo-upload-v1', '/account/api/addad/publish'], true)
            || preg_match('~\A/admin2/api/login\?action=(?:password|code)\z~D', $uri) === 1
            || preg_match('~\A/admin2/review\.php\?id=[1-9][0-9]{0,9}\z~D', $uri) === 1;
    }
}
if (!$allowed) {
    http_response_code(404);
    header('Cache-Control: no-store');
    exit;
}
// A safe worker receipt distinguishes actual HTTP CGI from a CLI capability.
header('X-QA743-Worker-SAPI: ' . PHP_SAPI);
header('X-QA743-Worker-Version: ' . PHP_VERSION);
header('X-QA743-Worker-Modules: ' . implode('', array_map(
    static fn(string $name): string => extension_loaded($name) ? '1' : '0',
    ['PDO', 'pdo_mysql', 'mbstring', 'ctype', 'json', 'session', 'hash', 'openssl', 'filter', 'fileinfo', 'gd']
)));
require __DIR__ . '/__viksale_dispatch.php';
