<?php
declare(strict_types=1);

/**
 * Hosted physical placement only. Original URL routing, account checks and MIME
 * decisions stay in the native callers. This module has no auth, PDO or writers.
 */
function vsFullBoardPrivateWebPathIsCanonical(string $relative): bool
{
    if ($relative === '' || strlen($relative) > 1024
        || preg_match('~\A[A-Za-z0-9_./-]+\z~D', $relative) !== 1
        || $relative[0] === '/' || str_contains($relative, '//')) return false;
    foreach (explode('/', $relative) as $part) {
        if ($part === '' || $part[0] === '.' || str_ends_with($part, '.')) return false;
    }
    return true;
}

function vsFullBoardPrivateWebOwnedPath(string $file, bool $directory = false): bool
{
    $root = vsFullBoardRoot();
    if (!str_starts_with($file, $root . '/') || realpath($file) !== $file) return false;
    $owner = @fileowner($root);
    if (!is_int($owner)) return false;
    $current = $file;
    while ($current !== $root) {
        clearstatcache(true, $current);
        $stat = @lstat($current);
        if (!is_array($stat) || is_link($current) || ($stat['uid'] ?? -1) !== $owner) return false;
        $isDirectory = $current !== $file || $directory;
        if ($isDirectory ? (($stat['mode'] & 0170000) !== 0040000)
            : (($stat['mode'] & 0170000) !== 0100000 || ($stat['nlink'] ?? 0) !== 1)) return false;
        $current = dirname($current);
    }
    return true;
}

function vsFullBoardPrivateWebRoot(): string
{
    $root = vsFullBoardRoot() . '/private/web-files';
    if (!vsFullBoardPrivateWebOwnedPath($root, true)) {
        throw new RuntimeException('PRIVATE_WEB_ROOT_UNAVAILABLE');
    }
    return $root;
}

function vsFullBoardPrivateWebManifest(): array
{
    static $files;
    if (is_array($files)) return $files;
    $file = vsFullBoardRoot() . '/config/private-web-files.json';
    if (!vsFullBoardPrivateWebOwnedPath($file) || filesize($file) > 262144) {
        throw new RuntimeException('PRIVATE_WEB_MANIFEST_UNAVAILABLE');
    }
    $body = file_get_contents($file);
    if (!is_string($body) || !hash_equals('d2dfdeda3d7c71061b24de631b24ee74517d247b33a115e1632069033b2c715c', hash('sha256', $body))) {
        throw new RuntimeException('PRIVATE_WEB_MANIFEST_PIN');
    }
    $manifest = json_decode($body, true, 8, JSON_THROW_ON_ERROR);
    if (!is_array($manifest) || ($manifest['schema'] ?? null) !== 'viksale.private-web-files.v1'
        || !is_array($manifest['files'] ?? null) || count($manifest['files']) !== 345) {
        throw new RuntimeException('PRIVATE_WEB_MANIFEST_INVALID');
    }
    return $files = $manifest['files'];
}

/** Exact immutable names only; true does not replace the caller's native allowlist. */
function vsFullBoardPrivateWebKnown(string $relative): bool
{
    return vsFullBoardPrivateWebPathIsCanonical($relative)
        && isset(vsFullBoardPrivateWebManifest()[$relative]);
}

/** Server-only HTML/JSON are never returned when $publicAsset is true. */
function vsFullBoardPrivateWebFile(string $relative, bool $publicAsset = false): ?string
{
    if (!vsFullBoardPrivateWebPathIsCanonical($relative)) return null;
    $entry = vsFullBoardPrivateWebManifest()[$relative] ?? null;
    if (!is_array($entry) || ($publicAsset && ($entry['access'] ?? '') !== 'NATIVE_ASSET')) return null;
    $file = vsFullBoardPrivateWebRoot() . '/' . $relative;
    if (!vsFullBoardPrivateWebOwnedPath($file)) return null;
    $size = filesize($file);
    if (!is_int($entry['bytes'] ?? null) || $size !== $entry['bytes']
        || !is_string($entry['sha256'] ?? null)
        || !hash_equals($entry['sha256'], (string)hash_file('sha256', $file))) return null;
    return $file;
}
