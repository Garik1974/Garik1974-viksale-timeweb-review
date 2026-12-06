<?php
/** Test-only CGI capability proof; emits no addresses, messages, credentials or OTP. */
declare(strict_types=1);
$cfg=qa746Config();
$blocked=['mail','mb_send_mail','fsockopen','pfsockopen','stream_socket_client','stream_socket_server','stream_socket_accept',
    'socket_create','socket_create_listen','socket_connect','socket_send','socket_sendto','socket_sendmsg','curl_exec','curl_multi_exec',
    'exec','passthru','shell_exec','system','popen','proc_open','pcntl_exec'];
$disabled=[];
foreach($blocked as $name)$disabled[$name]=!function_exists($name)&&!is_callable($name);
$fifoPrivate=true;
foreach(['IN','ACK'] as $direction){
    $p=qa746MailPipe($direction);$st=is_resource($p)?fstat($p):false;
    $fifoPrivate=$fifoPrivate&&is_array($st)&&(($st['mode']&0170000)===0010000)
        &&(($st['mode']&0777)===0600)&&($st['uid']===$cfg['receiver_uid']);
    if(is_resource($p))fclose($p);
}
$purposes=[];
foreach(['auth_code'=>'customer','login_code'=>'staff'] as $kind=>$label){
    $other=$kind==='auth_code'?'login_code':'auth_code';
    $purposes[$label]=['allowed_synthetic_policy'=>qa746MailPolicy($cfg['allowlist'][$kind],$kind),
        'outside_allowlist_denied'=>!qa746MailPolicy('outside@qa746.invalid',$kind),
        'cross_purpose_denied'=>!qa746MailPolicy($cfg['allowlist'][$other],$kind),
        'outside_send_denied_before_transport'=>vsMailSystem('outside@qa746.invalid','Synthetic preflight','No code',['kind'=>$kind])===false,
        'external_domain_denied'=>!qa746MailPolicy('outside@example.invalid',$kind)];
}
$modules=[];foreach(['PDO','pdo_mysql','mbstring','ctype','json','session','hash','openssl','filter','fileinfo','iconv','sodium']as$n)$modules[$n]=extension_loaded($n);
header('Content-Type: application/json');
echo json_encode(['schema'=>'viksale.qa746.mail-preflight/v1','php'=>PHP_VERSION,'sapi'=>PHP_SAPI,'modules'=>$modules,
    'sodium_secretbox'=>function_exists('sodium_crypto_secretbox'),'disabled_functions'=>$disabled,
    'allow_url_fopen_disabled'=>!filter_var(ini_get('allow_url_fopen'),FILTER_VALIDATE_BOOLEAN),
    'allow_url_include_disabled'=>!filter_var(ini_get('allow_url_include'),FILTER_VALIDATE_BOOLEAN),
    'sendmail_path_disabled'=>ini_get('sendmail_path')==='/bin/false',
    'adapter_selected'=>((new ReflectionFunction('vsMailSystem'))->getFileName()===__DIR__.'/native-observer.php'),
    'local_fifo_pair_type_owner_mode'=>$fifoPrivate,'purposes'=>$purposes,'outbound_transport_calls'=>0],JSON_THROW_ON_ERROR);
