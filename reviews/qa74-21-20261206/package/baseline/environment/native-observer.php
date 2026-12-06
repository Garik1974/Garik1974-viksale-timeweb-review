<?php
/** QA746 TEST HARNESS ONLY. Native callers are unmodified; local FIFO receiver replaces transport. */
declare(strict_types=1);

function qa746Config(): array {
    static $config = null;
    if (is_array($config)) return $config;
    $path = getenv('QA746_CONFIG');
    if (!is_string($path) || !str_starts_with($path, '/tmp/qa743-shop-') || !str_ends_with($path, '/qa746.json')
        || is_link($path) || !is_file($path) || (fileperms($path) & 0077) !== 0 || filesize($path) > 65536) {
        throw new RuntimeException('QA746_CONFIG_UNAVAILABLE');
    }
    $config = json_decode((string)file_get_contents($path), true, 32, JSON_THROW_ON_ERROR);
    if (($config['mode'] ?? null) !== 'DISPOSABLE_SYNTHETIC_LOCAL_FIFO_RECEIVER'
        || ($config['host'] ?? null) !== 'qa746-shop.example.test'
        || !hash_equals((string)($config['adapter_sha256'] ?? ''), (string)hash_file('sha256', __FILE__))) {
        throw new RuntimeException('QA746_CONFIG_BINDING');
    }
    return $config;
}

function qa746Audit(string $event, array $metadata): void {
    $cfg = qa746Config();
    $safe = ['event' => $event] + $metadata;
    file_put_contents($cfg['trace_path'], json_encode($safe, JSON_THROW_ON_ERROR) . "\n", FILE_APPEND | LOCK_EX);
}

/** Pure classification. Never opens a pipe/socket, invokes transport or writes mail. */
function qa746MailPolicy(string $recipient, string $kind): bool {
    $cfg = qa746Config();
    if (!in_array($kind, ['auth_code', 'login_code'], true) || !isset($cfg['allowlist'][$kind])) return false;
    if (preg_match('/[\r\n\x00]/D', $recipient) || !filter_var($recipient, FILTER_VALIDATE_EMAIL)) return false;
    if (!preg_match('/\A[a-z0-9._-]+@qa746\.invalid\z/D', $recipient)) return false;
    return hash_equals((string)$cfg['allowlist'][$kind], $recipient)
        && !hash_equals((string)$cfg['allowlist']['auth_code'], (string)$cfg['allowlist']['login_code']);
}

/** Owned local named pipe only. No PHP network/socket/process capability is enabled. */
function qa746MailPipe(string $direction) {
    if (!in_array($direction, ['IN', 'ACK'], true)) return false;
    $cfg=qa746Config();$path=getenv('QA746_MAIL_'.$direction);
    $base=$cfg['receiver_directory'];$name=$direction==='IN'?'incoming.fifo':'ack.fifo';
    if (!is_string($path) || !str_starts_with($path,$base.'/')
        || !preg_match('~\Arequest-[0-9a-f]{24}/'.preg_quote($name,'~').'\z~D',substr($path,strlen($base)+1))
        || is_link($path) || realpath(dirname($path))!==dirname($path)) return false;
    $parent=lstat(dirname($path));$before=lstat($path);
    if (!is_array($parent) || ($parent['mode']&0077)!==0 || $parent['uid']!==$cfg['receiver_uid']
        || !is_array($before) || ($before['mode']&0170000)!==0010000
        || ($before['mode']&0777)!==0600 || $before['uid']!==$cfg['receiver_uid']) return false;
    // Runtime has opened O_RDWR beforehand; neither open waits for another process.
    $pipe=@fopen($path,$direction==='IN'?'wb':'rb');
    if (!is_resource($pipe)) return false;
    $after=fstat($pipe);
    if (!is_array($after) || ($after['mode']&0170000)!==0010000
        || ($after['mode']&0777)!==0600 || $after['uid']!==$cfg['receiver_uid']
        || $after['ino']!==$before['ino'] || !stream_set_blocking($pipe,false)) {
        fclose($pipe);return false;
    }
    return $pipe;
}

/** Signature matches the guarded native VsMailSystem contract. No native SMTP/mail fallback. */
function vsMailSystem(string $to, string $subj, string $text, array $opt = []): bool {
    $kind = is_string($opt['kind'] ?? null) ? $opt['kind'] : 'UNKNOWN';
    if (!qa746MailPolicy($to, $kind)) {
        qa746Audit('MAIL_DENIED', ['purpose' => in_array($kind, ['auth_code','login_code'], true) ? $kind : 'OTHER',
            'reason' => 'RECIPIENT_OR_PURPOSE', 'before_transport' => true]);
        return false;
    }
    if (preg_match('/[\r\n\x00]/D', $subj) || strlen($subj) > 1024 || strlen($text) > 32768
        || isset($opt['attachments'])) {
        qa746Audit('MAIL_DENIED', ['purpose' => $kind, 'reason' => 'MESSAGE_SHAPE', 'before_transport' => true]);
        return false;
    }
    $cfg = qa746Config();
    $frames = debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS, 24);
    $functions = array_values(array_filter(array_map(static fn(array $f): string => (string)($f['function'] ?? ''), $frames),
        static fn(string $f): bool => (bool)preg_match('/\A[A-Za-z_][A-Za-z0-9_]{0,80}\z/D', $f)));
    $native = $kind === 'auth_code'
        ? in_array('vseMailSend', $functions, true) && (in_array('vseMailCodeSend', $functions, true) || in_array('vsaoNativeMailCodeSend', $functions, true))
        : in_array('vsdMailSystem', $functions, true) && in_array('vsdCodeSend', $functions, true);
    $caller = $kind === 'auth_code' ? 'lib/auth/VsPublicAuthAdapter.php' : 'lib/dash/VsDashAccess.php';
    if (!$native || !hash_equals($cfg['source_pins'][$caller], (string)hash_file('sha256', $cfg['webroot'].'/'.$caller))) {
        qa746Audit('MAIL_DENIED', ['purpose' => $kind, 'reason' => 'NATIVE_CALL_CHAIN', 'before_transport' => true]);
        return false;
    }
    $pipe=qa746MailPipe('IN');$ack=qa746MailPipe('ACK');
    if (!is_resource($pipe) || !is_resource($ack)) {
        if (is_resource($pipe)) fclose($pipe);
        if (is_resource($ack)) fclose($ack);
        return false;
    }
    try {
        $frame = json_encode(['op'=>'deliver','token'=>$cfg['receiver_token'],'kind'=>$kind,
            'recipient'=>$to,'subject'=>$subj,'text'=>$text,'native_callers'=>$functions], JSON_THROW_ON_ERROR)."\n";
        if (strlen($frame)>65536) return false;
        $deadline=microtime(true)+5.0;$offset=0;
        while ($offset<strlen($frame) && microtime(true)<$deadline) {
            $n=fwrite($pipe,substr($frame,$offset));if ($n===false) return false;
            $offset+=$n;if ($n===0) usleep(1000);
        }
        if ($offset!==strlen($frame) || !fflush($pipe)) return false;
        $line='';
        while (microtime(true)<$deadline && strlen($line)<2048 && !str_ends_with($line,"\n")) {
            $chunk=fread($ack,2048-strlen($line));if ($chunk===false) return false;
            $line.=$chunk;if ($chunk==='') usleep(1000);
        }
        if (!str_ends_with($line,"\n")) return false;
        $reply=json_decode($line,true,8,JSON_THROW_ON_ERROR);
        $ok = is_array($reply) && $reply === ['ok'=>true,'kind'=>$kind,'transport'=>'LOCAL_FIFO_RECEIVER'];
        qa746Audit('MAIL_RESULT', ['purpose'=>$kind,'accepted'=>$ok,'transport'=>'LOCAL_FIFO_RECEIVER',
            'native_callers'=>$functions,'source_caller_pin_match'=>true]);
        return $ok;
    } catch (Throwable $e) {
        qa746Audit('MAIL_DENIED', ['purpose'=>$kind,'reason'=>'LOCAL_RECEIVER_FAILED','before_external_transport'=>true]);
        return false;
    } finally { fclose($pipe);fclose($ack); }
}

/** Alerts or legacy callers without a known OTP purpose are denied. */
function vsMailSend(string $to, string $subj, string $text): bool {
    qa746Audit('MAIL_DENIED', ['purpose'=>'OTHER','reason'=>'LEGACY_UNTYPED_SENDER','before_transport'=>true]);
    return false;
}

$qa746cfg = qa746Config();
if (($_SERVER['HTTP_HOST'] ?? '') !== $qa746cfg['host'] || ($_SERVER['HTTPS'] ?? '') !== 'on'
    || ($_SERVER['REMOTE_ADDR'] ?? '') !== '127.0.0.1') { http_response_code(503); exit; }
register_shutdown_function(static function (): void {
    $cfg=qa746Config(); $included=[]; $unknown=0; $pins=true;
    foreach (get_included_files() as $file) {
        if ($file===__FILE__ || $file===$cfg['preflight_path']) continue;
        if (!str_starts_with($file,$cfg['webroot'].'/')) { $unknown++; continue; }
        $rel=substr($file,strlen($cfg['webroot'])+1);
        if (!isset($cfg['source_pins'][$rel])) { $unknown++; continue; }
        $pins=$pins && hash_equals($cfg['source_pins'][$rel],(string)hash_file('sha256',$file));
        $included[]=$rel;
    }
    $path=parse_url($_SERVER['REQUEST_URI'] ?? '',PHP_URL_PATH);
    if (!is_string($path) || !preg_match('~\A/[A-Za-z0-9_./-]*\z~D',$path)) $path='UNRECOGNIZED';
    $last=error_get_last(); $fatal=is_array($last) && in_array($last['type'],[E_ERROR,E_PARSE,E_CORE_ERROR,E_COMPILE_ERROR,E_USER_ERROR],true) ? $last['type'] : null;
    qa746Audit('HTTP_FINISH',['path'=>$path,'status'=>http_response_code(),'sapi'=>PHP_SAPI,'php'=>PHP_VERSION,
        'included_source_paths'=>$included,'source_pins_match'=>$pins,'unknown_includes'=>$unknown,'fatal_type'=>$fatal,
        'customer_authenticated'=>isset($_SESSION['uid']) && $_SESSION['uid']===32002,
        'staff_authenticated'=>isset($_SESSION['vsag']) && is_array($_SESSION['vsag']) && ($_SESSION['vsag']['id'] ?? null)===32003 && ($_SESSION['vsag']['twofa'] ?? null)===true,
        'adapter_selected'=>((new ReflectionFunction('vsMailSystem'))->getFileName()===__FILE__)]);
});
