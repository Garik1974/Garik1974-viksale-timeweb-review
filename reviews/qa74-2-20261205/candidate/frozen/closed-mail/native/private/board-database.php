<?php
declare(strict_types=1);

// Replaces the unexported local secret loader; no local credential or fixture is copied.
require_once __DIR__ . '/hosting/FullBoardEnvironment.php';

function vsBoardDatabaseConfig(string $role): array { return vsFullBoardDatabaseAccount($role); }
function vsBoardAccountName(string $role): string { return vsFullBoardDatabaseAccount($role)['username']; }
function vsBoardDatabase(string $role): PDO { return vsFullBoardDatabase($role); }
function vsBoardAssertDatabase(PDO $pdo, string $role): array { return vsFullBoardAssertDatabase($pdo, $role); }
