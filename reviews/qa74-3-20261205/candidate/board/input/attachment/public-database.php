<?php
declare(strict_types=1);
// Missing public-reader compatibility name, as in the accepted Board input.
// It resolves only the native configured public principal; no connection here.
function boardPublicDatabase(): PDO { return vsFullBoardDatabase('public'); }
