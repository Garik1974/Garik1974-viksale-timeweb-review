"""Current Timeweb Board client metadata observer.

Separate DB-only observation. Preserves the QA71 fixed source and pure-token
checks and QA68 SQL literals. It does not import, alter, or run the QA71/72
service-free effective-configuration verifier.
"""
import base64
import hashlib
import json
import os
import stat
import subprocess

ROOT = '/home/c/cc131013/viksale-review-20261203'
CONFIGS = ('config/full-board.php', 'config/full-board.runtime.php',
           'config/full-board.example.php', 'config/travel.runtime.php')
PINS = {
    'config/full-board.php': (4562, '1445cf17edc1a8263e5fc6aa3c8a8832eb986b25c3f1c809f2fe8508464f5511'),
    'private/hosting/FullBoardEnvironment.php': (14761, 'd73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6'),
    'private/hosting/PrivateWebFiles.php': (3690, '13a12bad016f8096308a5f89e20eb2c12e4597885a8b09ddbd90173c47372d5b'),
    'private/board-database.php': (585, '0f37d0c26d8eb747951f82bf3bbceb0166a0914c651b14ad8d3a11a108b008fc'),
    'private/customer-mail/CustomerLoginMail.php': (2247, '7ca31fbfb94d1146f0b9cca5070658a738c39fe4247edbd32bd5c7955ebc05fe'),
    'config/source-pins.json': (73962, '336ce7462b4fad27ff1569c54ff85eacfc951f22ed6e1290f3d1d8f1fbbf4334'),
}
FILES = CONFIGS + tuple(name for name in PINS if name not in CONFIGS)
CALLBACK = 'private/customer-mail/CustomerLoginMail.php'
MAX_BYTES = 131072
DISABLED = ('mail,mb_send_mail,session_start,fsockopen,pfsockopen,stream_socket_client,'
            'socket_connect,curl_exec,exec,system,shell_exec,passthru,popen,proc_open,pcntl_exec,dl,'
            'file_put_contents,fwrite,fputs,unlink,rename,mkdir,rmdir,touch,chmod,chown,chgrp,error_log')

TOKENIZER = r'''
ini_set('display_errors', '0');
ini_set('log_errors', '0');
function stripped(array $ts): array {
    return array_values(array_filter($ts, static fn($t) => !(is_array($t) && in_array($t[0], [T_WHITESPACE,T_COMMENT,T_DOC_COMMENT],true))));
}
function literalText(string $s): ?string {
    $q=$s[0]??'';
    if (($q!=="'" && $q!=='"') || substr($s,-1)!==$q) return null;
    $v=substr($s,1,-1);
    if (str_contains($v,'\\')) return null; // unknown escapes remain redacted
    return $v;
}
function prefixBody(array $ts): array {
    if (is_array($ts[0]??null) && $ts[0][0]===T_OPEN_TAG) array_shift($ts);
    if (is_array($ts[0]??null) && $ts[0][0]===T_DECLARE) {
        $p=0; while($p<count($ts) && $ts[$p]!==';') $p++;
        $exact=array_map(static fn($t)=>is_array($t)?$t[1]:$t,array_slice($ts,0,$p+1));
        if ($exact!==['declare','(','strict_types','=','1',')',';']) return [];
        $ts=array_slice($ts,$p+1);
    }
    return $ts;
}
function literalArrayOnly(array $ts): bool {
    $b=prefixBody($ts);
    if (!(is_array($b[0]??null) && $b[0][0]===T_RETURN)) return false;
    array_shift($b);
    if (!(($b[0]??null)==='[' || (is_array($b[0]??null) && $b[0][0]===T_ARRAY))) return false;
    if (is_array(end($b)) && end($b)[0]===T_CLOSE_TAG) array_pop($b);
    if (array_pop($b)!==';') return false;
    foreach($b as $t) {
        if (!is_array($t)) { if (!in_array($t,['[',']','(',')',',','-','+'],true)) return false; continue; }
        if (in_array($t[0],[T_ARRAY,T_CONSTANT_ENCAPSED_STRING,T_LNUMBER,T_DNUMBER,T_DOUBLE_ARROW],true)) continue;
        if ($t[0]===T_STRING && in_array(strtolower($t[1]),['true','false','null'],true)) continue;
        return false;
    }
    return true;
}
function pureJsonCarrier(array $ts): array {
    $b=prefixBody($ts); $encoded=null; $parts=[];
    foreach($b as $t) {
        if (is_array($t) && $t[0]===T_CLOSE_TAG) continue;
        if (is_array($t) && $t[0]===T_CONSTANT_ENCAPSED_STRING) {
            if ($encoded!==null) return [false,false,false];
            $encoded=literalText($t[1]); $parts[]='PAYLOAD';
        } else $parts[]=is_array($t)?$t[1]:$t;
    }
    $pattern='/\Areturn json_decode \( base64_decode \( PAYLOAD(?: , true)? \) , true , ([1-9][0-9]{0,2}) , JSON_THROW_ON_ERROR \) ;\z/D';
    if (!preg_match($pattern,implode(' ',$parts),$matched) || (int)$matched[1]>512) return [false,false,false];
    if (!is_string($encoded) || !preg_match('/\A[A-Za-z0-9+\/]*={0,2}\z/D',$encoded)) return [false,false,true];
    $decoded=base64_decode($encoded,true);
    if (!is_string($decoded)) return [false,false,true];
    try { $object=json_decode($decoded,false,(int)$matched[1],JSON_THROW_ON_ERROR); }
    catch(Throwable) { return [false,false,true]; }
    return [true,is_object($object),true];
}

try {
    $input=json_decode(stream_get_contents(STDIN,1048577),true,8,JSON_THROW_ON_ERROR);
    $names=['config/full-board.php','config/full-board.runtime.php','config/full-board.example.php','config/travel.runtime.php'];
    if(!is_array($input)||array_keys($input)!==$names) throw new RuntimeException();
    $tokens=[];
    foreach($names as $name) {
        $body=base64_decode($input[$name],true);
        if(!is_string($body)||strlen($body)<1||strlen($body)>131072) throw new RuntimeException();
        if($name==='config/full-board.php'&&(strlen($body)!==4562
          ||hash('sha256',$body)!=='1445cf17edc1a8263e5fc6aa3c8a8832eb986b25c3f1c809f2fe8508464f5511')) throw new RuntimeException();
        $tokens[$name]=stripped(token_get_all($body,TOKEN_PARSE));
    }
    if(pureJsonCarrier($tokens['config/full-board.runtime.php'])!==[true,true,true]
      ||pureJsonCarrier($tokens['config/travel.runtime.php'])!==[true,true,true]
      ||literalArrayOnly($tokens['config/full-board.example.php'])!==true) throw new RuntimeException();
    echo '{"status":"PASS_PURE_CONFIG_CLOSURE","loader_parse":true,"runtime_pure_json":true,"example_literal_array":true,"travel_pure_json":true}',"\n";
} catch(Throwable) {
    echo '{"status":"BLOCKED","reason":"PURE_CONFIG_CLOSURE_REQUIRED"}',"\n"; exit(2);
}
'''

NATIVE_DB = r'''
ini_set('display_errors','0'); ini_set('log_errors','0');
$root='/home/c/cc131013/viksale-review-20261203';
$callback='private/customer-mail/CustomerLoginMail.php';
$pins=[
 'config/full-board.php'=>[4562,'1445cf17edc1a8263e5fc6aa3c8a8832eb986b25c3f1c809f2fe8508464f5511'],
 'private/hosting/FullBoardEnvironment.php'=>[14761,'d73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6'],
 'private/hosting/PrivateWebFiles.php'=>[3690,'13a12bad016f8096308a5f89e20eb2c12e4597885a8b09ddbd90173c47372d5b'],
 'private/board-database.php'=>[585,'0f37d0c26d8eb747951f82bf3bbceb0166a0914c651b14ad8d3a11a108b008fc'],
 'private/customer-mail/CustomerLoginMail.php'=>[2247,'7ca31fbfb94d1146f0b9cca5070658a738c39fe4247edbd32bd5c7955ebc05fe'],
 'config/source-pins.json'=>[73962,'336ce7462b4fad27ff1569c54ff85eacfc951f22ed6e1290f3d1d8f1fbbf4334'],
];
$files=['config/full-board.php','config/full-board.runtime.php','config/full-board.example.php','config/travel.runtime.php',
 'private/hosting/FullBoardEnvironment.php','private/hosting/PrivateWebFiles.php','private/board-database.php',
 'private/customer-mail/CustomerLoginMail.php','config/source-pins.json'];
function qa69SafeFiles(string $root,array $provided,array $meta,array $pins): bool {
    clearstatcache(); $r=lstat($root);
    if(!is_array($r)||is_link($root)||realpath($root)!==$root||($r['mode']&0170000)!==0040000) return false;
    foreach($meta as $name=>$expect) {
        $path=$root; $parts=explode('/',$name);
        foreach($parts as $index=>$part) {
            if($part===''||$part==='.'||$part==='..') return false;
            $path.='/'.$part; clearstatcache(true,$path); $s=lstat($path); $isFile=$index===count($parts)-1;
            if(!is_array($s)||is_link($path)||realpath($path)!==$path||$s['uid']!==$r['uid']
              ||($s['mode']&0170000)!==($isFile?0100000:0040000)||($isFile&&$s['nlink']!==1)) return false;
        }
        foreach($expect as $key=>$value) if(!array_key_exists($key,$s)||$s[$key]!==$value) return false;
        $old=base64_decode($provided[$name],true);
        $current=file_get_contents($path,false,null,0,131073);
        if(!is_string($old)||!is_string($current)||strlen($current)>131072||$old!==$current) return false;
        if(isset($pins[$name])&&(strlen($current)!==$pins[$name][0]||hash('sha256',$current)!==$pins[$name][1])) return false;
    }
    return true;
}
function qa68DriverCode(Throwable $error): ?int {
    $code=$error instanceof PDOException ? ($error->errorInfo[1]??null) : null;
    $known=[1044,1045,1054,1064,1142,1143,1146,1205,1227,1615,2002,2006,2013,2054];
    return is_int($code)&&in_array($code,$known,true)?$code:null;
}

function qa68ReadMetadata(PDO $pdo,string $kind): array {
    // Exactly four statement literals, no caller-supplied SQL or identifiers.
    $queries=[
      'tables'=>["SELECT TABLE_NAME, TABLE_TYPE, ENGINE FROM information_schema.TABLES
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('vs_user_sessions','vs_login_log') LIMIT 3",2],
      'columns'=>["SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE, COLUMN_TYPE, IS_NULLABLE,
        CHARACTER_MAXIMUM_LENGTH, COLUMN_DEFAULT, EXTRA, GENERATION_EXPRESSION
        FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE()
        AND TABLE_NAME IN ('vs_user_sessions','vs_login_log') LIMIT 129",128],
      'indexes'=>["SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX,
        COLUMN_NAME, SUB_PART, INDEX_TYPE, EXPRESSION FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('vs_user_sessions','vs_login_log') LIMIT 129",128],
      'grants'=>['SHOW GRANTS',128],
    ];
    if(!isset($queries[$kind])) throw new RuntimeException('METADATA_QUERY_NOT_ALLOWED');
    [$sql,$maximum]=$queries[$kind]; $statement=null; $rows=[]; $bytes=0;
    try {
        $statement=$pdo->query($sql);
        while(($row=$statement->fetch(PDO::FETCH_ASSOC))!==false) {
            if(count($rows)>=$maximum) return ['status'=>'UNKNOWN','reason'=>'METADATA_ROW_LIMIT','driver_code'=>null];
            foreach($row as $value) {
                if($value!==null && !is_scalar($value)) return ['status'=>'UNKNOWN','reason'=>'METADATA_VALUE_SHAPE','driver_code'=>null];
                $length=strlen((string)$value); $bytes+=$length;
                if($length>16384 || $bytes>131072) return ['status'=>'UNKNOWN','reason'=>'METADATA_BYTE_LIMIT','driver_code'=>null];
            }
            $rows[]=$row;
        }
        return ['status'=>'READ','rows'=>$rows];
    } catch(Throwable $error) {
        return ['status'=>'UNKNOWN','reason'=>'METADATA_QUERY_UNAVAILABLE','driver_code'=>qa68DriverCode($error)];
    } finally { if($statement instanceof PDOStatement) $statement->closeCursor(); }
}

function qa68EnumContains(string $type,array $required): bool {
    // Accept only the simple literal ENUM form used by the reviewed native DDL.
    if(!preg_match("/\Aenum\('[a-z0-9_]+'(?:,'[a-z0-9_]+')*\)\z/D",$type)) return false;
    $values=explode("','",substr($type,6,-2));
    foreach($required as $value) if(!in_array($value,$values,true)) return false;
    return true;
}

function qa68ColumnMatches(array $column,array $requirement): bool {
    [$kind,$nullable,$argument]=$requirement;
    if(($column['IS_NULLABLE']??null)!==($nullable?'YES':'NO')
      || ($column['GENERATION_EXPRESSION']??null)!=='') return false;
    $data=strtolower((string)($column['DATA_TYPE']??''));
    $type=strtolower((string)($column['COLUMN_TYPE']??''));
    $extra=strtolower((string)($column['EXTRA']??''));
    if(str_contains($extra,'virtual generated')||str_contains($extra,'stored generated')) return false;
    if($kind==='id') return $data==='bigint' && preg_match('/\Abigint(?:\([0-9]+\))? unsigned\z/D',$type)===1
        && str_contains($extra,'auto_increment');
    if($kind==='owner') return $data==='bigint' && preg_match('/\Abigint(?:\([0-9]+\))? unsigned\z/D',$type)===1;
    if($kind==='datetime') return $data==='datetime';
    if($kind==='hash') return $data==='char' && (int)($column['CHARACTER_MAXIMUM_LENGTH']??0)===64;
    if($kind==='text') return $data==='varchar' && (int)($column['CHARACTER_MAXIMUM_LENGTH']??0)>=$argument;
    if($kind==='ip') return $data==='varbinary' && (int)($column['CHARACTER_MAXIMUM_LENGTH']??0)>=16;
    if($kind==='enum') return $data==='enum' && qa68EnumContains($type,$argument);
    return false;
}

function qa68Schema(array $observations): array {
    $requirements=[
      'vs_user_sessions'=>[
        'id'=>['id',false,null], 'user_id'=>['owner',false,null],
        'sid_hash'=>['hash',false,null], 'device_type'=>['enum',false,['desktop','mobile','tablet','app']],
        'browser'=>['text',true,40], 'os'=>['text',true,40], 'ip'=>['ip',true,null],
        'created_at'=>['datetime',false,null], 'last_seen'=>['datetime',false,null],
        'revoked_at'=>['datetime',true,null], 'revoked_by'=>['enum',true,['logout']],
      ],
      'vs_login_log'=>[
        'id'=>['id',false,null], 'user_id'=>['owner',false,null], 'session_id'=>['owner',true,null],
        'method'=>['enum',false,['email_code']], 'result'=>['enum',false,['ok','fail']],
        'device_type'=>['enum',false,['desktop','mobile','tablet','app']],
        'browser'=>['text',true,40], 'os'=>['text',true,40], 'ip'=>['ip',true,null],
        'created_at'=>['datetime',false,null],
      ],
    ];
    $inserted=[
      'vs_user_sessions'=>['user_id','sid_hash','device_type','browser','os','ip','created_at','last_seen'],
      'vs_login_log'=>['user_id','session_id','method','result','device_type','browser','os','ip','created_at'],
    ];
    $out=[];
    foreach($requirements as $table=>$needed) {
        $facts=['base_innodb_table_visible'=>null,'required_columns_visible_and_compatible'=>null,
          'omitted_visible_columns_allow_native_insert'=>null,'primary_id_index_matches'=>null,
          'native_token_unique_index_matches'=>$table==='vs_user_sessions'?null:true,
          'unreviewed_extra_unique_indexes'=>null];
        if(($observations['tables']['status']??null)==='READ') {
            $rows=array_values(array_filter($observations['tables']['rows'],static fn($r)=>($r['TABLE_NAME']??null)===$table));
            $facts['base_innodb_table_visible']=count($rows)===1 && ($rows[0]['TABLE_TYPE']??null)==='BASE TABLE'
                && strtoupper((string)($rows[0]['ENGINE']??''))==='INNODB';
        }
        if(($observations['columns']['status']??null)==='READ') {
            $columns=[]; $duplicate=false;
            foreach($observations['columns']['rows'] as $row) if(($row['TABLE_NAME']??null)===$table) {
                $name=$row['COLUMN_NAME']??null;
                if(!is_string($name)||isset($columns[$name])) {$duplicate=true;break;}
                $columns[$name]=$row;
            }
            $compatible=!$duplicate;
            foreach($needed as $name=>$requirement) if(!isset($columns[$name])||!qa68ColumnMatches($columns[$name],$requirement)) $compatible=false;
            $facts['required_columns_visible_and_compatible']=$compatible;
            $defaults=count($columns)>0&&!$duplicate;
            foreach($columns as $name=>$column) if(!in_array($name,$inserted[$table],true)) {
                $extra=strtolower((string)($column['EXTRA']??''));
                if(($column['IS_NULLABLE']??null)!=='YES' && ($column['COLUMN_DEFAULT']??null)===null
                  && !str_contains($extra,'auto_increment')
                  && !str_contains($extra,'virtual generated') && !str_contains($extra,'stored generated')) $defaults=false;
            }
            $facts['omitted_visible_columns_allow_native_insert']=$defaults;
        }
        if(($observations['indexes']['status']??null)==='READ') {
            $indexes=[]; $malformed=false;
            foreach($observations['indexes']['rows'] as $row) if(($row['TABLE_NAME']??null)===$table) {
                $name=$row['INDEX_NAME']??null; $sequence=(int)($row['SEQ_IN_INDEX']??0);
                if(!is_string($name)||$sequence<1||isset($indexes[$name][$sequence])) {$malformed=true;break;}
                $indexes[$name][$sequence]=$row;
            }
            $primary=false; $token=false; $extra=false;
            foreach($indexes as $name=>$parts) {
                ksort($parts); $columns=[]; $full=array_keys($parts)===range(1,count($parts)); $unique=null;
                foreach($parts as $part) {
                    $isUnique=(int)($part['NON_UNIQUE']??-1)===0;
                    if($unique!==null&&$unique!==$isUnique) $full=false;
                    $unique=$isUnique;
                    if(($part['SUB_PART']??null)!==null || ($part['EXPRESSION']??null)!==null
                      || strtoupper((string)($part['INDEX_TYPE']??''))!=='BTREE' || !is_string($part['COLUMN_NAME']??null)) $full=false;
                    $columns[]=$part['COLUMN_NAME']??null;
                }
                $isPrimary=$full&&$unique===true&&$name==='PRIMARY'&&$columns===['id'];
                $isToken=$full&&$unique===true&&$table==='vs_user_sessions'&&$columns===['sid_hash'];
                if($isPrimary) $primary=true;
                if($isToken) $token=true;
                if($unique===true&&!$isPrimary&&!$isToken) $extra=true;
            }
            $facts['primary_id_index_matches']=$primary&&!$malformed;
            if($table==='vs_user_sessions') $facts['native_token_unique_index_matches']=$token&&!$malformed;
            $facts['unreviewed_extra_unique_indexes']=$extra||$malformed;
        }
        $out[$table]=$facts;
    }
    return $out;
}

function qa68GrantScope(string $scope,string $database): ?array {
    if($scope==='*.*') return ['vs_user_sessions','vs_login_log'];
    if(!preg_match('/\A`([A-Za-z0-9_]+)`\.(\*|`([A-Za-z0-9_]+)`)\z/D',$scope,$match)) return null;
    if($match[1]!==$database) {
        // A nonmatching schema pattern could cover this DB. Do not guess its
        // interpretation without querying/altering partial_revokes settings.
        return str_contains($match[1],'_')?null:[];
    }
    if($match[2]==='*') return ['vs_user_sessions','vs_login_log'];
    return in_array($match[3],['vs_user_sessions','vs_login_log'],true)?[$match[3]]:[];
}

function qa68Privileges(array $observation,string $database): array {
    $needed=['vs_user_sessions'=>['SELECT','INSERT','UPDATE'],'vs_login_log'=>['SELECT','INSERT']];
    $coverage=[]; foreach($needed as $table=>$ops) foreach($ops as $op) $coverage[$table][$op]=false;
    $unknown=false; $roles=false; $revokes=false;
    $read=($observation['status']??null)==='READ';
    if($read) foreach($observation['rows'] as $row) {
        if(count($row)!==1 || !is_string($line=array_values($row)[0]??null)) {$unknown=true;continue;}
        if(str_starts_with($line,'REVOKE ')) {$revokes=true;continue;}
        if(!preg_match('/\AGRANT (.+) ON (.+) TO .+\z/D',$line,$match)) {
            if(preg_match('/\AGRANT [`\x27].+ TO .+\z/D',$line)) $roles=true;
            else $unknown=true;
            continue;
        }
        $targets=qa68GrantScope($match[2],$database);
        if($targets===null) {$unknown=true;continue;}
        if(!$targets) continue;
        foreach(explode(', ',$match[1]) as $privilege) {
            // Column-limited privileges stay UNKNOWN unless a separate direct
            // full-table grant already proves the required operation.
            if(!preg_match('/\A[A-Z_]+(?: [A-Z_]+)*\z/D',$privilege)) {$unknown=true;continue;}
            foreach($targets as $table) foreach($needed[$table] as $op)
                if($privilege==='ALL PRIVILEGES'||$privilege===$op) $coverage[$table][$op]=true;
        }
    }
    foreach($coverage as $table=>$ops) foreach($ops as $op=>$present) {
        // Any partial REVOKE/role assignment stays deliberately unresolved.
        $coverage[$table][$op]=(!$read||$roles||$revokes)?null:($present?true:($unknown?null:false));
    }
    return ['direct_table_operation_coverage'=>$coverage,
      'role_assignments_present'=>$read?$roles:null,'partial_revokes_present'=>$read?$revokes:null,
      'uninterpreted_grant_forms_present'=>$read?$unknown:null,'raw_grants_exported'=>false,
      'role_expansion_or_foreign_account_queries'=>false];
}

function qa68MetadataMatch(array $tables,array $privileges): ?bool {
    $unknown=false;
    foreach($tables as $facts) foreach($facts as $name=>$value) {
        if($name==='unreviewed_extra_unique_indexes') {if($value!==false) $unknown=true;continue;}
        if($value===false) return false;
        if($value!==true) $unknown=true;
    }
    foreach($privileges['direct_table_operation_coverage'] as $ops) foreach($ops as $value) {
        if($value===false) return false;
        if($value!==true) $unknown=true;
    }
    return $unknown?null:true;
}

function currentGrantScope(array $observation, string $database): array {
    if (($observation['status'] ?? null) !== 'READ') {
        return ['fixed_scope_only'=>null, 'global_privileges_seen'=>null, 'other_schema_scope_seen'=>null,
                'schema_pattern_seen'=>null, 'grant_option_seen'=>null, 'unresolved_grant_forms'=>null];
    }
    $global=false; $other=false; $pattern=false; $grantOption=false; $unresolved=false;
    foreach ($observation['rows'] as $row) {
        if (count($row)!==1 || !is_string($line=array_values($row)[0]??null)
            || !preg_match('/\AGRANT (.+) ON (.+) TO .+\z/D', $line, $match)) {
            $unresolved=true;
            continue;
        }
        $grantOption = $grantOption || str_ends_with($line, ' WITH GRANT OPTION');
        $scope=$match[2];
        if ($scope === '*.*') {
            if ($match[1]!=='USAGE') $global=true;
            continue;
        }
        if (!preg_match('/\A`((?:[A-Za-z0-9_%]|\\\\[_%])+)\`\.(\*|`[A-Za-z0-9_]+`)\z/D', $scope, $target)) {
            $unresolved=true;
            continue;
        }
        $schema=$target[1];
        // Schema-level underscores and percent signs can be SQL wildcard patterns.
        // Without reading server variables their confinement is unknown.
        $withoutEscapes=str_replace(['\\_', '\\%'], '', $schema);
        if ($target[2]==='*' && strpbrk($withoutEscapes, '_%')!==false) {
            $pattern=true;
            continue;
        }
        if (str_replace(['\\_', '\\%'], ['_', '%'], $schema)!==$database) $other=true;
    }
    $confined=$global||$other ? false : (($pattern||$unresolved||$grantOption) ? null : true);
    return ['fixed_scope_only'=>$confined, 'global_privileges_seen'=>$global, 'other_schema_scope_seen'=>$other,
            'schema_pattern_seen'=>$pattern, 'grant_option_seen'=>$grantOption, 'unresolved_grant_forms'=>$unresolved];
}

$report=['schema'=>'viksale.qa72.current-board-db-metadata/v1','status'=>'BLOCKED','phase'=>'SERVICE_GUARDS',
 'native_factory_called'=>false,'database_connection_opened'=>null,'configured_schema_matches_connected'=>null,
 'schema_alias'=>null,'historical_DB_2_alias_match'=>null,'shop_metadata_observed'=>false,
 'cron_bindings_observed'=>false,'production_binding_observed'=>false,'database_isolation_verified'=>false,
 'protected_config_db_accessed'=>false,'business_records_read'=>false,'persistent_write_requested'=>false,
 'mail_callback_invoked'=>false,'credentials_or_db_identity_exported'=>false,'raw_grants_exported'=>false,
 'web_sapi_observed'=>false,'factory_identity_selects_completed'=>null,'factory_session_timezone_sets_completed'=>null];
try {
    if (PHP_SAPI!=='cli'||PHP_VERSION_ID!==80428||!class_exists('PDO',false)
        ||!in_array('mysql', PDO::getAvailableDrivers(), true)
        ||class_exists('mysqli',false)||function_exists('mail')||function_exists('mb_send_mail')
        ||function_exists('session_start')||function_exists('stream_socket_client')
        ||function_exists('proc_open')||function_exists('file_put_contents')
        ||ini_get('open_basedir')!==$root) throw new RuntimeException('METADATA_SERVICE_SCOPE_REQUIRED');
    $input=json_decode(stream_get_contents(STDIN,1048577),true,8,JSON_THROW_ON_ERROR);
    if(!is_array($input)||array_keys($input)!==['bytes','meta']||!is_array($input['bytes'])||!is_array($input['meta'])
      ||array_keys($input['bytes'])!==$files||array_keys($input['meta'])!==$files) throw new RuntimeException('INPUT_GUARD');
    $provided=$input['bytes']; $meta=$input['meta'];
    if(!qa69SafeFiles($root,$provided,$meta,$pins)) throw new RuntimeException('FILE_GUARD');
    require $root.'/private/hosting/FullBoardEnvironment.php';
    if(vsFullBoardRoot()!==$root||vsFullBoardDocumentRoot()!==$root.'/public_html') throw new RuntimeException('TEST_ROOT_GUARD');
    $report['phase']='PINNED_CONFIGURATION';
    $config=vsFullBoardConfig();
    if(vsFullBoardOrigin()!=='https://viksale-review-cc131013.tw1.ru') throw new RuntimeException('TEST_ORIGIN_GUARD');
    if(vsFullBoardFeature('customer_security')!==['enabled'=>true,'device_actions'=>false,'login_review'=>false])
        throw new RuntimeException('SECURITY_PROFILE_MISMATCH');
    $accounts=$config['database']['accounts']??null;
    $client=vsFullBoardDatabaseAccount('client');
    if(!is_array($accounts)||!is_array($accounts['client']??null)||!is_array($accounts['security_writer']??null)
       ||$accounts['security_writer']!==$accounts['client']||vsFullBoardDatabaseAccount('security_writer')!==$client)
        throw new RuntimeException('WRITER_MAPPING_MISMATCH');
    $report['writer_mapping_equals_client']=true;
    $mail=$config['mail']??null;
    if(!is_array($mail)||($mail['enabled']??null)!==true||!(($mail['send']??null) instanceof Closure)
      ||!vsFullBoardMailReady()||(new ReflectionFunction($mail['send']))->getFileName()!==$root.'/'.$callback)
        throw new RuntimeException('MAIL_SOURCE_MISMATCH');
    $manifest=json_decode(base64_decode($provided['config/source-pins.json'],true),true,8,JSON_THROW_ON_ERROR);
    if(!is_array($manifest)||array_keys($manifest)!==['schema','files']||$manifest['schema']!=='viksale.full-board-source-pins.v1'
      ||!is_array($manifest['files'])||count($manifest['files'])!==618
      ||($manifest['files'][$callback]??null)!==$pins[$callback][1]
      ||vsFullBoardVerifySource($callback)!==$root.'/'.$callback) throw new RuntimeException('SOURCE_MANIFEST_MISMATCH');
    $expectedIncludes=[]; foreach($files as $name) if($name!=='config/source-pins.json') $expectedIncludes[]=$root.'/'.$name;
    $actualIncludes=get_included_files(); sort($actualIncludes); sort($expectedIncludes);
    if($actualIncludes!==$expectedIncludes) throw new RuntimeException('INCLUDE_CLOSURE_MISMATCH');
    if(!qa69SafeFiles($root,$provided,$meta,$pins)) throw new RuntimeException('PRE_SQL_FILE_GUARD');
    if(!in_array($client['host'],['localhost','127.0.0.1'],true)||$client['port']!==3306)
        throw new RuntimeException('LOCAL_TARGET_GUARD');
    $report['phase']='NATIVE_CLIENT_CONNECTION';
    $report['native_factory_called']=true;
    // The pinned factory performs its own identity SELECT and session-only timezone SET.
    $pdo=vsFullBoardDatabase('client');
    $report['database_connection_opened']=true;
    if ($pdo->getAttribute(PDO::ATTR_DRIVER_NAME)!=='mysql') throw new RuntimeException('METADATA_SERVICE_SCOPE_REQUIRED');
    $report['configured_schema_matches_connected']=true;
    $report['schema_alias']='BOARD_CLIENT_CURRENT';
    $report['factory_identity_selects_completed']=1;
    $report['factory_session_timezone_sets_completed']=1;
    $observations=[]; $report['metadata_queries']=[];
    foreach(['tables','columns','indexes','grants'] as $kind) {
        $report['phase']='METADATA_'.strtoupper($kind);
        $observations[$kind]=qa68ReadMetadata($pdo,$kind);
        $observation=$observations[$kind];
        $report['metadata_queries'][$kind]=['status'=>$observation['status'],
          'reason'=>$observation['reason']??null,'driver_code'=>$observation['driver_code']??null];
        unset($observation);
    }
    $report['schema_requirements']=qa68Schema($observations);
    $report['privileges']=qa68Privileges($observations['grants'],$client['database']);
    $report['direct_grants_scope']=currentGrantScope($observations['grants'],$client['database']);
    $report['native_security_metadata_requirements_match']=qa68MetadataMatch($report['schema_requirements'],$report['privileges']);
    unset($observations,$pdo,$config,$accounts,$client,$mail,$manifest);
    if(!qa69SafeFiles($root,$provided,$meta,$pins))
        throw new RuntimeException('POST_SQL_FILE_GUARD');
    $actualIncludes=get_included_files(); sort($actualIncludes);
    if($actualIncludes!==$expectedIncludes) throw new RuntimeException('INCLUDE_CLOSURE_MISMATCH');
    $report['source_and_config_bytes_unchanged']=true;
    $report['status']='COMPLETE_METADATA_OBSERVATION'; $report['phase']='FINISHED';
} catch(Throwable $error) {
    $allowed=['METADATA_SERVICE_SCOPE_REQUIRED','INPUT_GUARD','FILE_GUARD','TEST_ROOT_GUARD','TEST_ORIGIN_GUARD',
      'SECURITY_PROFILE_MISMATCH','WRITER_MAPPING_MISMATCH','MAIL_SOURCE_MISMATCH','SOURCE_MANIFEST_MISMATCH',
      'INCLUDE_CLOSURE_MISMATCH','PRE_SQL_FILE_GUARD','LOCAL_TARGET_GUARD','POST_SQL_FILE_GUARD',
      'METADATA_QUERY_NOT_ALLOWED','HOSTED_CONFIG_REQUIRED','HOSTED_CONFIG_NOT_ENABLED',
      'HOSTED_HTTPS_ORIGIN_INVALID','HOSTED_ORIGINS_NOT_SEPARATE','HOSTED_DATABASE_ROLE_NOT_CONFIGURED',
      'HOSTED_DATABASE_UNAVAILABLE','HOSTED_DATABASE_IDENTITY_MISMATCH','HOSTED_DATABASE_OPTIONS_MISMATCH','HOSTED_DOCUMENT_ROOT_MISMATCH'];
    $report['reason']=in_array($error->getMessage(),$allowed,true)?$error->getMessage():'NATIVE_METADATA_CHECK_FAILED';
    $report['driver_code']=qa68DriverCode($error);
}
echo json_encode($report,JSON_THROW_ON_ERROR|JSON_UNESCAPED_SLASHES),"\n";
'''
class Blocked(Exception):
    pass


def signature(info):
    return tuple(getattr(info, 'st_' + name) for name in
                 ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime_ns', 'ctime_ns'))


class FixedReads:
    def __init__(self):
        self.fds, self.anchors, self.snapshots, self.parents = [], [], {}, {}
        self.owner = os.geteuid()
        current = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.fds.append(current)
        for component in ROOT.strip('/').split('/'):
            current = self.directory(current, component)
        self.root = current
        if os.fstat(current).st_uid != self.owner:
            raise Blocked('TEST_ROOT_OWNER')
        for relative in ('config', 'private', 'private/hosting', 'private/customer-mail', 'public_html'):
            parent, _, name = relative.rpartition('/')
            fd = self.directory(self.parents[parent] if parent else self.root, name, owned=True)
            self.parents[relative] = fd
        if stat.S_IMODE(os.fstat(self.parents['private/customer-mail']).st_mode) != 0o700:
            raise Blocked('CALLBACK_DIRECTORY_MODE')

    def directory(self, parent, name, owned=False):
        fd = os.open(name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        self.fds.append(fd)
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode) or (owned and info.st_uid != self.owner):
            raise Blocked('DIRECTORY_GUARD')
        self.anchors.append((parent, name, signature(info)))
        return fd

    def read(self, relative):
        if relative not in FILES:
            raise Blocked('FILE_OUTSIDE_FIXED_ALLOWLIST')
        parent, _, name = relative.rpartition('/')
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK,
                     dir_fd=self.parents[parent])
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_uid != self.owner or before.st_nlink != 1:
                raise Blocked('FILE_GUARD')
            expected_size = PINS.get(relative, (None, None))[0]
            if not 1 <= before.st_size <= MAX_BYTES or (expected_size is not None and before.st_size != expected_size):
                raise Blocked('FILE_SIZE_GUARD')
            if relative == CALLBACK and stat.S_IMODE(before.st_mode) != 0o600:
                raise Blocked('CALLBACK_FILE_MODE')
            parts, remaining = [], before.st_size + 1
            while remaining:
                part = os.read(fd, min(65536, remaining))
                if not part:
                    break
                parts.append(part)
                remaining -= len(part)
            raw = b''.join(parts)
            after = os.fstat(fd)
            if signature(before) != signature(after) or len(raw) != before.st_size:
                raise Blocked('FILE_CHANGED_DURING_READ')
            if relative in PINS and hashlib.sha256(raw).hexdigest() != PINS[relative][1]:
                raise Blocked('SOURCE_PIN_MISMATCH')
            self.snapshots[relative] = (after, raw)
            return raw
        finally:
            os.close(fd)

    def stable(self):
        for parent, name, expected in self.anchors:
            if signature(os.stat(name, dir_fd=parent, follow_symlinks=False)) != expected:
                return False
        for relative, (before, _) in self.snapshots.items():
            parent, _, name = relative.rpartition('/')
            if signature(os.stat(name, dir_fd=self.parents[parent], follow_symlinks=False)) != signature(before):
                return False
        return True

    def close(self):
        self.snapshots.clear()
        for fd in reversed(self.fds):
            os.close(fd)


PHP = '/opt/php84/bin/php'
SCHEMA = 'viksale.qa72.current-board-db-metadata/v1'


def php_identity():
    parents = ('/', '/opt', '/opt/php84', '/opt/php84/bin', PHP)
    identities = []
    for path in parents:
        info = os.lstat(path)
        expected = stat.S_ISREG(info.st_mode) if path == PHP else stat.S_ISDIR(info.st_mode)
        if not expected or info.st_uid != 0 or info.st_mode & 0o022:
            raise Blocked('PHP_EXECUTABLE_GUARD')
        identities.append(signature(info))
    if not os.access(PHP, os.X_OK):
        raise Blocked('PHP_EXECUTABLE_GUARD')
    return tuple(identities)


def php(code, payload, expected_identity, *, db=False):
    if php_identity() != expected_identity:
        raise Blocked('PHP_EXECUTABLE_CHANGED')
    body = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode('ascii')
    if len(body) > 1048576:
        raise Blocked('PRIVATE_INPUT_LIMIT')
    db_options = ['-d', 'extension=pdo_mysql', '-d', 'pdo_mysql.allow_local_infile=0',
                  '-d', 'open_basedir=' + ROOT] if db else []
    child = subprocess.run(
        [PHP, '-n', '-d', 'display_errors=0', '-d', 'display_startup_errors=0',
         '-d', 'log_errors=0', '-d', 'disable_functions=' + DISABLED, *db_options, '-r', code],
        input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
        cwd='/', env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'},
    )
    if child.returncode != 0 or len(child.stdout) > 16384:
        raise Blocked('PHP_CHILD_UNAVAILABLE')
    if php_identity() != expected_identity:
        raise Blocked('PHP_EXECUTABLE_CHANGED')
    result = json.loads(child.stdout)
    if not isinstance(result, dict):
        raise Blocked('PHP_REPORT_SHAPE')
    return result


FIXED_REPORT_STRINGS = {
    SCHEMA, 'BLOCKED', 'COMPLETE_METADATA_OBSERVATION', 'BOARD_CLIENT_CURRENT', 'FINISHED',
    'SERVICE_GUARDS', 'PINNED_CONFIGURATION', 'NATIVE_CLIENT_CONNECTION',
    'METADATA_TABLES', 'METADATA_COLUMNS', 'METADATA_INDEXES', 'METADATA_GRANTS',
    'READ', 'UNKNOWN', 'METADATA_QUERY_UNAVAILABLE', 'METADATA_ROW_LIMIT',
    'METADATA_BYTE_LIMIT', 'METADATA_VALUE_SHAPE',
    'METADATA_SERVICE_SCOPE_REQUIRED', 'INPUT_GUARD', 'FILE_GUARD', 'TEST_ROOT_GUARD', 'TEST_ORIGIN_GUARD',
    'SECURITY_PROFILE_MISMATCH', 'WRITER_MAPPING_MISMATCH', 'MAIL_SOURCE_MISMATCH', 'SOURCE_MANIFEST_MISMATCH',
    'INCLUDE_CLOSURE_MISMATCH', 'PRE_SQL_FILE_GUARD', 'LOCAL_TARGET_GUARD', 'POST_SQL_FILE_GUARD',
    'METADATA_QUERY_NOT_ALLOWED', 'HOSTED_CONFIG_REQUIRED', 'HOSTED_CONFIG_NOT_ENABLED',
    'HOSTED_HTTPS_ORIGIN_INVALID', 'HOSTED_ORIGINS_NOT_SEPARATE', 'HOSTED_DATABASE_ROLE_NOT_CONFIGURED',
    'HOSTED_DATABASE_UNAVAILABLE', 'HOSTED_DATABASE_IDENTITY_MISMATCH', 'HOSTED_DATABASE_OPTIONS_MISMATCH',
    'HOSTED_DOCUMENT_ROOT_MISMATCH', 'NATIVE_METADATA_CHECK_FAILED',
}
FIXED_REPORT_KEYS = {
    'schema', 'status', 'phase', 'reason', 'driver_code', 'native_factory_called', 'database_connection_opened',
    'configured_schema_matches_connected', 'schema_alias', 'historical_DB_2_alias_match', 'shop_metadata_observed',
    'cron_bindings_observed', 'production_binding_observed', 'database_isolation_verified',
    'protected_config_db_accessed', 'business_records_read', 'persistent_write_requested',
    'mail_callback_invoked', 'credentials_or_db_identity_exported', 'raw_grants_exported',
    'web_sapi_observed', 'factory_identity_selects_completed', 'factory_session_timezone_sets_completed',
    'writer_mapping_equals_client', 'metadata_queries', 'tables', 'columns', 'indexes', 'grants',
    'schema_requirements', 'vs_user_sessions', 'vs_login_log', 'base_innodb_table_visible',
    'required_columns_visible_and_compatible', 'omitted_visible_columns_allow_native_insert',
    'primary_id_index_matches', 'native_token_unique_index_matches', 'unreviewed_extra_unique_indexes',
    'privileges', 'direct_table_operation_coverage', 'SELECT', 'INSERT', 'UPDATE', 'role_assignments_present',
    'partial_revokes_present', 'uninterpreted_grant_forms_present', 'role_expansion_or_foreign_account_queries',
    'direct_grants_scope', 'fixed_scope_only', 'global_privileges_seen', 'other_schema_scope_seen',
    'schema_pattern_seen', 'grant_option_seen', 'unresolved_grant_forms',
    'native_security_metadata_requirements_match', 'source_and_config_bytes_unchanged',
}
FALSE_FIELDS = (
    'shop_metadata_observed', 'cron_bindings_observed', 'production_binding_observed',
    'database_isolation_verified', 'protected_config_db_accessed', 'business_records_read',
    'persistent_write_requested', 'mail_callback_invoked', 'credentials_or_db_identity_exported',
    'raw_grants_exported', 'web_sapi_observed',
)


def validate_redaction(value):
    if type(value) is dict:
        return value.keys() <= FIXED_REPORT_KEYS and all(validate_redaction(item) for item in value.values())
    if type(value) is str:
        return value in FIXED_REPORT_STRINGS
    return value is None or type(value) is bool or (
        type(value) is int and value in (1, 1044, 1045, 1054, 1064, 1142, 1143, 1146, 1205, 1227, 1615, 2002, 2006, 2013, 2054)
    )


def main():
    report = {'schema': SCHEMA, 'status': 'BLOCKED', 'phase': 'SOURCE_GUARDS', 'native_factory_called': False,
              'historical_DB_2_alias_match': None, **dict.fromkeys(FALSE_FIELDS, False)}
    reader = None
    try:
        executable = php_identity()
        reader = FixedReads()
        provided = {name: base64.b64encode(reader.read(name)).decode('ascii') for name in FILES}
        if not reader.stable():
            raise Blocked('PRE_PARSE_STABILITY')
        parsed = php(TOKENIZER, {name: provided[name] for name in CONFIGS}, executable)
        if parsed != {'status': 'PASS_PURE_CONFIG_CLOSURE', 'loader_parse': True,
                      'runtime_pure_json': True, 'example_literal_array': True, 'travel_pure_json': True}:
            raise Blocked('PURE_CONFIG_CLOSURE_REQUIRED')
        if not reader.stable():
            raise Blocked('PRE_DB_STABILITY')
        meta = {name: {key: int(getattr(info, 'st_' + key)) for key in
                       ('dev', 'ino', 'mode', 'uid', 'gid', 'nlink', 'size', 'mtime', 'ctime')}
                for name, (info, _) in reader.snapshots.items()}
        report['phase'] = 'NATIVE_METADATA_HELPER'
        report['native_factory_called'] = None
        result = php(NATIVE_DB, {'bytes': provided, 'meta': meta}, executable, db=True)
        if not validate_redaction(result) or result.get('schema') != SCHEMA or any(
            result.get(field) is not False for field in FALSE_FIELDS
        ):
            raise Blocked('NATIVE_REPORT_REDACTION_OR_SCOPE')
        report = result
        report['pure_data_dependency_closure_verified'] = True
        report['fixed_files_checked'] = len(FILES)
        report['outer_anchors_and_files_unchanged'] = reader.stable()
        if not report['outer_anchors_and_files_unchanged']:
            report.update(status='BLOCKED', reason='POST_METADATA_STABILITY')
    except Blocked as error:
        report.update(status='BLOCKED', reason=str(error))
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        report.update(status='BLOCKED', reason='METADATA_OBSERVER_UNAVAILABLE')
    finally:
        if reader is not None:
            reader.close()
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    return 0 if report['status'] == 'COMPLETE_METADATA_OBSERVATION' else 2


if __name__ == '__main__':
    raise SystemExit(main())
