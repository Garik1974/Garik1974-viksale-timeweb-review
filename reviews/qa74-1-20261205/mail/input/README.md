# QA74-1 closed test mail input

This input exercises the exact native `FullBoardEnvironment.php` gateway in real
PHP CLI with a new explicitly test-only callback. It does not exercise login,
database, browser, or Timeweb flows again. The existing CustomerLoginMail module
is retained unchanged; this candidate is an opt-in alternative.

## Runtime contract

The coordinator supplies a fresh disposable GitHub VM and WSL distribution.
Requirements: Linux, Python 3 standard library, PHP 8.3 CLI and mbstring.
No web server, DB, MTA, mail library or package download is performed by the test.

```text
python3 /opt/viksale-qa741-mail/harness/run.py \
  --package-root /opt/viksale-qa741-mail \
  --artifact-dir /an/explicit/path/outside/the/input \
  --isolation-mode DISPOSABLE_VM_LOOPBACK
```

The isolation mode is mandatory and explicit. It means a separately disposable
executor; the sink binds only literal `127.0.0.1`, uses a random port and token,
and has no spool, relay, forwarding or delivery fallback. PHP mail, shell,
HTTP URL wrappers and alternative network functions are disabled. The candidate
uses only literal loopback `stream_socket_client`. This mode does **not** claim a
kernel-enforced egress firewall or network namespace. A successful result is not
evidence of effective web PHP or a closed receiver on Timeweb.

## Acceptance

Customer and staff messages must each traverse the unchanged native gateway,
real PHP socket and SMTP DATA into the private in-memory receiver. The receiver
parses MIME and verifies recipient, purpose, subject and full UTF-8 body against
private expectations. It publishes only booleans and counters, never OTPs,
messages, the token or hashes of low-entropy OTP content.

Outside-allowlist customer and staff addresses, a cross-purpose address, CRLF
recipient, unknown purpose, disabled test mode and missing policy must return
false before any transport invocation. A namespace spy increments the invocation
count and delegates every admitted call directly to PHP's real global socket
function. The separate receiver independently counts TCP accepts, RCPT, DATA and
accepted messages. These are not stubbed deliveries or a replacement for them.

One safe output is written: `QA741-MAIL-RESULT.json`. Standard output contains a
short result object only. All private fixture files are removed and the receiver
is closed before completion. Original source/candidate inputs remain unchanged.

`candidate/config/closed-test-mail.example.php` is disabled by default and has no
recipient, port or token. It is a reviewable integration example, not an installer.
The harness creates its own synthetic enabled configuration within an ephemeral
private directory. No deployment, Timeweb access or external mail is performed.
