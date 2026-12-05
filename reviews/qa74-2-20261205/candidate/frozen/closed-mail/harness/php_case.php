<?php
declare(strict_types=1);

namespace VikSale\ClosedTestMail {
    /** Spy only: every admitted invocation delegates to the real PHP socket. */
    function stream_socket_client(string $address, &$errorNumber, &$errorText, float $timeout, int $flags) {
        $GLOBALS['qa74_transport_invocations']++;
        $local = \preg_match('/\Atcp:\/\/127\.0\.0\.1:[0-9]{4,5}\z/D', $address) === 1;
        $GLOBALS['qa74_transport_targets_loopback'] = $GLOBALS['qa74_transport_targets_loopback'] && $local;
        if (!$local) throw new \RuntimeException('NON_LOOPBACK_TRANSPORT');
        return \stream_socket_client($address, $errorNumber, $errorText, $timeout, $flags);
    }
}

namespace {
    $out = ['status'=>'FAIL', 'reason'=>'CASE_NOT_COMPLETED'];
    $GLOBALS['qa74_transport_invocations'] = 0;
    $GLOBALS['qa74_transport_targets_loopback'] = true;
    try {
        if (PHP_SAPI !== 'cli' || $argc !== 2 || !is_dir($argv[1])) throw new \RuntimeException();
        $input = json_decode(stream_get_contents(STDIN, 32769), true, 12, JSON_THROW_ON_ERROR);
        if (!is_array($input)) throw new \RuntimeException();
        foreach (['kind','to','subject','body'] as $key) if (!is_string($input[$key] ?? null)) throw new \RuntimeException();
        require $argv[1] . '/private/hosting/FullBoardEnvironment.php';
        $accepted = \vsFullBoardMail($input['kind'], $input['to'], $input['subject'], $input['body']);
        $out = ['status'=>'OBSERVED', 'accepted'=>$accepted,
                'transport_connect_invocations'=>$GLOBALS['qa74_transport_invocations'],
                'all_transport_targets_literal_loopback'=>$GLOBALS['qa74_transport_targets_loopback'],
                'php_version'=>PHP_VERSION, 'php_sapi'=>PHP_SAPI,
                'mbstring_loaded'=>extension_loaded('mbstring'),
                'php_mail_disabled'=>!function_exists('mail'),
                'allow_url_fopen_disabled'=>ini_get('allow_url_fopen') === '0'];
    } catch (\Throwable) {
        $out = ['status'=>'FAIL', 'reason'=>'PRIVATE_PHP_CASE_FAILED',
                'transport_connect_invocations'=>$GLOBALS['qa74_transport_invocations']];
    }
    // Neither the private input nor exception text can enter public evidence.
    unset($input);
    echo json_encode($out, JSON_THROW_ON_ERROR), "\n";
}
