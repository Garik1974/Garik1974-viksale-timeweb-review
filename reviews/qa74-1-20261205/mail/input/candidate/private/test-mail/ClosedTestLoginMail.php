<?php
declare(strict_types=1);

namespace VikSale\ClosedTestMail;

/**
 * Explicit closed-test callback. No PHP mail(), sendmail, SMTP host selection,
 * relay, retry queue, or delivery fallback is available in this module.
 * The native FullBoard gateway and its configuration contract stay unchanged.
 */
return static function (
    string $kind,
    #[\SensitiveParameter] string $to,
    #[\SensitiveParameter] string $subject,
    #[\SensitiveParameter] string $body
): bool {
    $socket = null;
    try {
        if (!\in_array($kind, ['customer_login', 'staff_login'], true)
            || !\function_exists('vsFullBoardConfig')
            || !\function_exists('mb_check_encoding')
            || !\function_exists('mb_strcut')
            || !\function_exists('stream_socket_client')) return false;

        $config = \vsFullBoardConfig();
        $mail = $config['mail'] ?? null;
        $policy = \is_array($mail) ? ($mail['test_policy'] ?? null) : null;
        if (($config['board_origin'] ?? null) !== 'https://viksale-review-cc131013.tw1.ru'
            || !\is_array($mail) || ($mail['test_only'] ?? null) !== true
            || !\is_array($policy) || ($policy['enabled'] ?? null) !== true
            || ($policy['profile'] ?? null) !== 'viksale.closed-test-smtp/v1'
            || ($policy['host'] ?? null) !== '127.0.0.1'
            || !\is_int($policy['port'] ?? null) || $policy['port'] < 1024 || $policy['port'] > 65535
            || !\is_string($policy['auth_token'] ?? null)
            || \preg_match('/\A[a-f0-9]{64}\z/D', $policy['auth_token']) !== 1
            || !\is_array($policy['allowlist'] ?? null)) return false;

        $mailboxValid = static function (mixed $address): bool {
            return \is_string($address) && $address !== '' && \strlen($address) <= 254
                && \preg_match('/[\x00-\x20\x7F<>,;"()]/', $address) === 0
                && \filter_var($address, FILTER_VALIDATE_EMAIL) !== false
                && \str_ends_with($address, '.invalid');
        };
        $seen = [];
        foreach (['customer_login', 'staff_login'] as $purpose) {
            $allowed = $policy['allowlist'][$purpose] ?? null;
            if (!\is_array($allowed) || !\array_is_list($allowed)
                || \count($allowed) < 1 || \count($allowed) > 4) return false;
            foreach ($allowed as $address) {
                if (!$mailboxValid($address) || \in_array($address, $seen, true)) return false;
                $seen[] = $address;
            }
        }
        if (\count($policy['allowlist']) !== 2 || !$mailboxValid($to)
            || !\in_array($to, $policy['allowlist'][$kind], true)) return false;

        // All policy, purpose, recipient and content checks precede transport.
        if ($subject === '' || \strlen($subject) > 240
            || \preg_match('/[\x00-\x1F\x7F]/', $subject) !== 0
            || !\mb_check_encoding($subject, 'UTF-8')
            || $body === '' || \strlen($body) > 8192
            || \preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/', $body) !== 0
            || !\mb_check_encoding($body, 'UTF-8')) return false;
        $canonicalBody = \str_replace("\n", "\r\n", \str_replace(["\r\n", "\r"], "\n", $body));
        if (\strlen($canonicalBody) > 8192) return false;
        $words = [];
        for ($offset = 0, $length = \strlen($subject); $offset < $length;) {
            $chunk = \mb_strcut($subject, $offset, 39, 'UTF-8');
            if ($chunk === '') return false;
            $words[] = '=?UTF-8?B?' . \base64_encode($chunk) . '?=';
            $offset += \strlen($chunk);
        }
        $message = 'From: no-reply@viksale-test.invalid' . "\r\n"
            . 'To: ' . $to . "\r\n"
            . 'Subject: ' . \implode("\r\n ", $words) . "\r\n"
            . 'MIME-Version: 1.0' . "\r\n"
            . 'Content-Type: text/plain; charset=UTF-8' . "\r\n"
            . 'Content-Transfer-Encoding: base64' . "\r\n"
            . 'X-VikSale-Test-Purpose: ' . $kind . "\r\n\r\n"
            . \chunk_split(\base64_encode($canonicalBody), 68, "\r\n");
        if (\strlen($message) > 16384) return false;

        // Literal IPv4 loopback; the configured host cannot change this address.
        $errorNumber = 0;
        $errorText = '';
        $socket = @stream_socket_client('tcp://127.0.0.1:' . $policy['port'],
            $errorNumber, $errorText, 3.0, STREAM_CLIENT_CONNECT);
        if (!\is_resource($socket)) return false;
        \stream_set_timeout($socket, 3);
        $expect = static function (int $code) use ($socket): bool {
            $line = \fgets($socket, 1025);
            return \is_string($line) && \strlen($line) <= 1024
                && \str_starts_with($line, (string)$code . ' ')
                && \str_ends_with($line, "\r\n");
        };
        $write = static function (string $bytes) use ($socket): bool {
            for ($offset = 0, $length = \strlen($bytes); $offset < $length;) {
                $written = \fwrite($socket, \substr($bytes, $offset));
                if (!\is_int($written) || $written <= 0) return false;
                $offset += $written;
            }
            return true;
        };
        if (!$expect(220)
            || !$write("EHLO viksale-test.invalid\r\n") || !$expect(250)
            || !$write('AUTH PLAIN ' . \base64_encode("\0qa74-mail\0" . $policy['auth_token']) . "\r\n") || !$expect(235)
            || !$write("MAIL FROM:<no-reply@viksale-test.invalid>\r\n") || !$expect(250)
            || !$write('RCPT TO:<' . $to . ">\r\n") || !$expect(250)
            || !$write("DATA\r\n") || !$expect(354)) return false;
        $dotSafe = \preg_replace('/(?m)^\./', '..', $message);
        if (!\is_string($dotSafe) || !$write($dotSafe . "\r\n.\r\n") || !$expect(250)) return false;
        // Acceptance follows receipt of the complete message at the local sink.
        $write("QUIT\r\n");
        $expect(221);
        return true;
    } catch (\Throwable) {
        return false;
    } finally {
        if (\is_resource($socket)) \fclose($socket);
    }
};
