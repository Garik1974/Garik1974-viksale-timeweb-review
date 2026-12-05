<?php
declare(strict_types=1);

// Test-only loader. The data carrier is generated in the fresh disposable root.
// This file supplies configuration, never a user, session or completed factor.
$carrier = __DIR__ . '/qa743-runtime.json';
if (!is_file($carrier) || is_link($carrier) || filesize($carrier) > 32768) {
    throw new RuntimeException('QA743_PRIVATE_CONFIG_REQUIRED');
}
$raw = file_get_contents($carrier);
if (!is_string($raw)) throw new RuntimeException('QA743_PRIVATE_CONFIG_REQUIRED');
$config = json_decode($raw, true, 32, JSON_THROW_ON_ERROR);
unset($raw);
if (!is_array($config) || ($config['version'] ?? null) !== 1
    || ($config['enabled'] ?? null) !== true
    || ($config['board_origin'] ?? null) !== 'https://viksale-review-cc131013.tw1.ru'
    || ($config['mail']['enabled'] ?? null) !== true
    || ($config['mail']['test_only'] ?? null) !== true
    || ($config['mail']['test_policy']['enabled'] ?? null) !== true
    || ($config['mail']['test_policy']['host'] ?? null) !== '127.0.0.1') {
    throw new RuntimeException('QA743_PRIVATE_CONFIG_INVALID');
}
$config['mail']['send'] = require dirname(__DIR__) . '/private/test-mail/ClosedTestLoginMail.php';
return $config;
