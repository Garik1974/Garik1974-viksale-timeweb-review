<?php
declare(strict_types=1);

/**
 * Explicitly disabled example. It is not a production mail configuration.
 * Do not enable until an isolated test receiver and exact target are proved.
 * The native configuration loader must explicitly choose this test-only map.
 */
return [
    'enabled' => false,
    'test_only' => false,
    'test_policy' => [
        'enabled' => false,
        'profile' => 'viksale.closed-test-smtp/v1',
        'host' => '127.0.0.1',
        'port' => null,
        'auth_token' => null,
        'allowlist' => ['customer_login' => [], 'staff_login' => []],
    ],
    'send' => require dirname(__DIR__) . '/private/test-mail/ClosedTestLoginMail.php',
];
