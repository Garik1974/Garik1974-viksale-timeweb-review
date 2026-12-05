<?php
declare(strict_types=1);

/** Local acceptance only; the hosting platform supplies the sender. */
return static function (
    string $kind,
    #[SensitiveParameter] string $to,
    #[SensitiveParameter] string $subject,
    #[SensitiveParameter] string $body
): bool {
    if ($kind !== 'customer_login'
        || !function_exists('mail')
        || !function_exists('mb_check_encoding')
        || !function_exists('mb_strcut')) {
        return false;
    }

    // One bare mailbox, never an address list, display name or header fragment.
    if ($to === '' || strlen($to) > 254
        || preg_match('/[\x00-\x20\x7F<>,;"()]/', $to) !== 0
        || filter_var($to, FILTER_VALIDATE_EMAIL) === false) {
        return false;
    }
    if ($subject === '' || strlen($subject) > 240
        || preg_match('/[\x00-\x1F\x7F]/', $subject) !== 0
        || !mb_check_encoding($subject, 'UTF-8')
        || $body === '' || strlen($body) > 8192
        || preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/', $body) !== 0
        || !mb_check_encoding($body, 'UTF-8')) {
        return false;
    }

    // Canonical text line endings; all other UTF-8 bytes, including OTP, survive.
    $canonicalBody = str_replace("\n", "\r\n", str_replace(["\r\n", "\r"], "\n", $body));
    if (strlen($canonicalBody) > 8192) {
        return false;
    }

    // Each encoded-word is <=64 ASCII bytes; no UTF-8 character is split.
    $words = [];
    for ($offset = 0, $length = strlen($subject); $offset < $length;) {
        $chunk = mb_strcut($subject, $offset, 39, 'UTF-8');
        if ($chunk === '') {
            return false;
        }
        $words[] = '=?UTF-8?B?' . base64_encode($chunk) . '?=';
        $offset += strlen($chunk);
    }
    $encodedSubject = implode("\r\n ", $words);
    $encodedBody = chunk_split(base64_encode($canonicalBody), 68, "\r\n");
    $headers = [
        'MIME-Version' => '1.0',
        'Content-Type' => 'text/plain; charset=UTF-8',
        'Content-Transfer-Encoding' => 'base64',
    ];

    try {
        // Exactly four arguments: no request-derived sender or extra MTA flags.
        return @mail($to, $encodedSubject, $encodedBody, $headers) === true;
    } catch (Throwable) {
        return false;
    }
};
