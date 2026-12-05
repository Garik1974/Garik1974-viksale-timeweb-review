"""QA68: metadata-only eligibility of the existing native client connection.

Reuses the reviewed QA64 fixed source closure; adds fresh QA67 loader pin.
No protected config/db.php access, business rows, mutations, login or mail.
The pinned native factory performs 1 identity SELECT and 1 session timezone SET;
then exactly TABLES/COLUMNS/STATISTICS (two fixed tables) and own SHOW GRANTS.
The helper functions are embedded; no additional file is read at host runtime.
"""
import base64
import hashlib
import json
import os
import stat
import subprocess

ROOT = "/home/c/cc131013/viksale-review-20261203"
CONFIGS = (
    "config/full-board.php", "config/full-board.runtime.php",
    "config/full-board.example.php", "config/travel.runtime.php",
)
MAX_BYTES = 131072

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
function inspectConfig(string $source): array {
    $ts=stripped(token_get_all($source,TOKEN_PARSE));
    $keys=['version','enabled','board_origin','shop_origin','database','host','port','name','server_version','accounts','public','client','staff','registration','security_writer','username','password','grant_host','keys','customer','device','placement','remember','customer_sso','staff_sso','storage','client-sessions','staff-sessions','draft-photos','tmp','logs','shop-strip-media','mail','send','features','customer_security','device_actions','login_review','sso','board','shop','registration_enabled','source_pins','db_host','db_port','db_name','db_user','db_password','db_version'];
    $ids=['strict_types','true','false','null','RuntimeException','LogicException','array_replace','array_intersect_key','array_keys','is_array','is_file','is_link','is_readable','file_exists','is_string','is_int','count','dirname','realpath','filesize','json_decode','base64_decode','JSON_THROW_ON_ERROR'];
    $safePaths=['/full-board.runtime.php','/full-board.example.php','/travel.runtime.php'];
    $vars=[]; $skeleton=[]; $includes=[]; $unknown=false; $interpolation=false;
    foreach($ts as $i=>$t) {
        if (!is_array($t)) { $skeleton[]=$t; if ($t==='`') $unknown=true; continue; }
        [$kind,$value,$line]=$t;
        if ($kind===T_OPEN_TAG || $kind===T_CLOSE_TAG) { $skeleton[]=token_name($kind); continue; }
        if ($kind===T_VARIABLE) { if(!isset($vars[$value])) $vars[$value]='V'.(count($vars)+1); $skeleton[]='$'.$vars[$value]; continue; }
        if ($kind===T_CONSTANT_ENCAPSED_STRING) {
            $plain=literalText($value); $prev=$ts[$i-1]??null; $next=$ts[$i+1]??null;
            $isKey=(is_array($next) && $next[0]===T_DOUBLE_ARROW) || ($prev==='[' && $next===']');
            $dirBefore=$ts[$i-2]??null;
            $isPath=$prev==='.' && is_array($dirBefore) && $dirBefore[0]===T_DIR;
            $skeleton[]=is_string($plain) && (($isKey && in_array($plain,$keys,true)) || ($isPath && in_array($plain,$safePaths,true))) ? 'S:'.$plain : 'S:<redacted>';
            continue;
        }
        if ($kind===T_LNUMBER || $kind===T_DNUMBER) { $skeleton[]='N:<redacted>'; continue; }
        if ($kind===T_STRING) {
            if(in_array($value,$ids,true)) $skeleton[]='ID:'.$value;
            else { $skeleton[]='ID:<unknown>'; $unknown=true; }
            continue;
        }
        if(in_array($kind,[T_INCLUDE,T_INCLUDE_ONCE,T_REQUIRE,T_REQUIRE_ONCE],true)) $includes[]=['line'=>$line,'kind'=>token_name($kind)];
        if(in_array($kind,[T_ENCAPSED_AND_WHITESPACE,T_START_HEREDOC,T_END_HEREDOC,T_INLINE_HTML],true)) $interpolation=true;
        $skeleton[]=token_name($kind);
    }
    [$carrier,$object,$boundedDepth]=pureJsonCarrier($ts);
    $b=prefixBody($ts);
    $fixedRoot=is_array($b[0]??null) && $b[0][0]===T_VARIABLE && ($b[1]??null)==='='
      && is_array($b[2]??null) && $b[2][0]===T_CONSTANT_ENCAPSED_STRING && ($b[3]??null)===';'
      && literalText($b[2][1])==='/home/c/cc131013/viksale-review-20261203';
    return ['parse'=>'PASS','skeleton'=>$skeleton,'include_sites'=>$includes,
        'unknown_identifier_or_backtick'=>$unknown,'interpolation_or_inline_html'=>$interpolation,
        'literal_return_array_only'=>literalArrayOnly($ts),'pure_json_base64_return'=>$carrier,'decoded_root_object'=>$object,'json_depth_positive_bounded'=>$boundedDepth,'loader_fixed_test_root_literal'=>$fixedRoot];
}
try {
    $in=json_decode(stream_get_contents(STDIN),true,8,JSON_THROW_ON_ERROR);
    $out=[];
    foreach($in as $name=>$body) {
        if(!in_array($name,['config/full-board.php','config/full-board.runtime.php','config/full-board.example.php','config/travel.runtime.php'],true)) throw new RuntimeException();
        $src=base64_decode($body,true); if(!is_string($src) || strlen($src)>131072) throw new RuntimeException();
        try { $out[$name]=inspectConfig($src); } catch(Throwable) { $out[$name]=['parse'=>'FAIL']; }
    }
    echo json_encode(['status'=>'COMPLETE','files'=>$out],JSON_THROW_ON_ERROR|JSON_UNESCAPED_SLASHES),"\n";
} catch(Throwable) { echo '{"status":"BLOCKED","reason":"TOKENIZER_INPUT_OR_OUTPUT"}',"\n"; exit(2); }
'''


class Blocked(Exception):
    pass


def signature(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class FixedReads:
    def __init__(self):
        self.fds = []
        self.anchors = []
        self.owner = os.geteuid()
        self.root = self.open_dir(ROOT)
        if os.fstat(self.root).st_uid != self.owner:
            raise Blocked('TEST_ROOT_OWNER')
        self.config = self.open_child_dir(self.root, 'config', True)
        self.snapshots = {}

    def open_child_dir(self, parent, name, owned=False):
        fd = os.open(name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        self.fds.append(fd)
        s = os.fstat(fd)
        if not stat.S_ISDIR(s.st_mode) or (owned and s.st_uid != self.owner):
            raise Blocked('DIRECTORY_GUARD')
        self.anchors.append((parent, name, s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid))
        return fd

    def open_dir(self, absolute):
        fd = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.fds.append(fd)
        for component in absolute.strip('/').split('/'):
            fd = self.open_child_dir(fd, component)
        return fd

    def read(self, relative):
        if relative not in CONFIGS:
            raise Blocked('FILE_OUTSIDE_FIXED_ALLOWLIST')
        fd = os.open(relative.split('/')[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK, dir_fd=self.config)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_uid != self.owner or before.st_nlink != 1 or not 1 <= before.st_size <= MAX_BYTES:
                raise Blocked('FILE_GUARD')
            body = b''
            while len(body) <= MAX_BYTES:
                part = os.read(fd, min(65536, MAX_BYTES + 1 - len(body)))
                if not part:
                    break
                body += part
            after = os.fstat(fd)
            if len(body) != before.st_size or signature(before) != signature(after):
                raise Blocked('FILE_CHANGED_DURING_READ')
            self.snapshots[relative] = (signature(after), body)
            return body
        finally:
            os.close(fd)

    def stable(self):
        for parent, name, dev, ino, mode, uid, gid in self.anchors:
            s = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid) != (dev, ino, mode, uid, gid):
                return False
        for relative, (expected, body) in self.snapshots.items():
            current = os.stat(relative.split('/')[1], dir_fd=self.config, follow_symlinks=False)
            if signature(current) != expected:
                return False
        return True

    def close(self):
        self.snapshots.clear()
        for fd in reversed(self.fds):
            os.close(fd)

REVIEWED_SHAPES = {
    'config/full-board.php': '1b9394c6029ae7e2c8dd0d23f651052160af14f84c1a03ba3346d82aadb81858',
    'config/full-board.runtime.php': 'd8c95c075dc1f03a73efea8c4569036d1d1bcf9e67ab143560e85d4e76d922b9',
    'config/full-board.example.php': '5d6b76c3363aa3087be22f77ff37515f3aedd84d92725ff8c649bb31ff704756',
    'config/travel.runtime.php': 'd8c95c075dc1f03a73efea8c4569036d1d1bcf9e67ab143560e85d4e76d922b9',
}

CODE_PINS = {
    'private/hosting/FullBoardEnvironment.php': ('d73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6',14761),
    'private/hosting/PrivateWebFiles.php': ('13a12bad016f8096308a5f89e20eb2c12e4597885a8b09ddbd90173c47372d5b',3690),
    'private/board-database.php': ('0f37d0c26d8eb747951f82bf3bbceb0166a0914c651b14ad8d3a11a108b008fc',585),
}

EXPECTED_LOADER_SHA256 = "5b4a0eb547507b022786eb814e104f41f5ce2d6c7454f021d8cfdfb4ffde3ecc"

NATIVE = r'''
ini_set('display_errors','0'); ini_set('log_errors','0');
$report=['schema'=>'viksale.qa68.native-security-metadata/v1','status'=>'BLOCKED','phase'=>'GUARDS',
 'native_factory_called'=>false,'native_connection_guard'=>false,'test_root_guard'=>false,'test_origin_guard'=>false,
 'configured_schema_matches_connected'=>null,'existing_client_only'=>true,'logical_security_role_configured_by_probe'=>false,
 'distinct_sql_principal_required_by_native'=>false,'native_security_metadata_requirements_match'=>null,
 'reviewed_profile'=>['enabled'=>true,'device_actions'=>false,'login_review'=>false],
 'match_scope'=>'VISIBLE_TABLE_COLUMN_INDEX_AND_DIRECT_PRIVILEGE_PREREQUISITES_ONLY',
 'logical_role_alias_authorized_by_result'=>false,
 'business_records_read'=>false,'raw_schema_or_grants_exported'=>false,'credentials_or_db_identity_exported'=>false,
 'runtime_configuration_hashed'=>false,'http_or_mail_executed'=>false,'auth_or_writer_methods_called'=>false,
 'data_schema_grants_or_site_changed'=>false,'protected_config_db_accessed'=>false,
 'actual_native_security_write_tested'=>false,'database_isolation_verified'=>false,
 'limits'=>['Visible metadata prerequisites for enabled=true/device_actions=false/login_review=false only; not a successful INSERT/UPDATE or alias approval.',
   'Invisible/missing metadata is not proof that a table or column does not exist.',
   'Roles, partial REVOKE and unsupported forms remain UNKNOWN; no role expansion or other-account query.',
   'Triggers, foreign-key/check constraints, write-time behavior and production/test isolation are not assessed.']];
$root='/home/c/cc131013/viksale-review-20261203';
$expectedCode=[
 'private/hosting/FullBoardEnvironment.php'=>'d73d07869b9dfe0671e30539cd57d4f9832527f6be9ab185b90471d7767b2ed6',
 'private/hosting/PrivateWebFiles.php'=>'13a12bad016f8096308a5f89e20eb2c12e4597885a8b09ddbd90173c47372d5b',
 'private/board-database.php'=>'0f37d0c26d8eb747951f82bf3bbceb0166a0914c651b14ad8d3a11a108b008fc'];
$allowedConfig=['config/full-board.php','config/full-board.runtime.php','config/full-board.example.php','config/travel.runtime.php'];
function safeFiles(string $root,array $provided,array $meta,array $codePins): bool {
    clearstatcache();
    $r=lstat($root); if(!is_array($r) || is_link($root) || realpath($root)!==$root || ($r['mode']&0170000)!==0040000) return false;
    foreach($meta as $name=>$expect) {
        $file=$root.'/'.$name; $parts=explode('/',$name); $path=$root;
        foreach($parts as $index=>$part) {
            if($part==='' || $part==='.' || $part==='..') return false;
            $path.='/'.$part; clearstatcache(true,$path); $s=lstat($path);
            $isFile=$index===count($parts)-1;
            if(!is_array($s) || is_link($path) || realpath($path)!==$path || $s['uid']!==$r['uid']
              || (($s['mode']&0170000)!==($isFile?0100000:0040000)) || ($isFile && $s['nlink']!==1)) return false;
        }
        foreach($expect as $key=>$value) if(!array_key_exists($key,$s) || $s[$key]!==$value) return false;
        if(isset($provided[$name])) {
            $old=base64_decode($provided[$name],true); $current=file_get_contents($file);
            if(!is_string($old) || !is_string($current) || $current!==$old) return false;
        } elseif(isset($codePins[$name])) {
            if(hash_file('sha256',$file)!==$codePins[$name]) return false;
        } else return false;
    }
    return true;
}
/* Reviewable function body embedded unchanged in the standalone Python auditor.
 * This file defines helpers only. It never opens a connection when read.
 */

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

try {
    $input=json_decode(stream_get_contents(STDIN),true,8,JSON_THROW_ON_ERROR);
    if(!is_array($input)||array_keys($input)!==['config_bytes','meta']) throw new RuntimeException('INPUT_GUARD');
    $provided=$input['config_bytes']; $meta=$input['meta'];
    if(!is_array($provided)||!is_array($meta)||array_keys($provided)!==$allowedConfig||count($meta)!==7) throw new RuntimeException('INPUT_GUARD');
    foreach(array_keys($meta) as $name) if(!in_array($name,$allowedConfig,true)&&!isset($expectedCode[$name])) throw new RuntimeException('INPUT_GUARD');
    $loader=base64_decode($provided['config/full-board.php'],true);
    if(!is_string($loader)||strlen($loader)!==3913||hash('sha256',$loader)!=='5b4a0eb547507b022786eb814e104f41f5ce2d6c7454f021d8cfdfb4ffde3ecc') throw new RuntimeException('QA67_LOADER_PIN_CHANGED');
    unset($loader);
    if(!safeFiles($root,$provided,$meta,$expectedCode)) throw new RuntimeException('FILE_GUARD');
    require $root.'/private/hosting/FullBoardEnvironment.php';
    if(vsFullBoardRoot()!==$root||vsFullBoardDocumentRoot()!==$root.'/public_html') throw new RuntimeException('TEST_ROOT_GUARD');
    $report['test_root_guard']=true;
    if(vsFullBoardOrigin()!=='https://viksale-review-cc131013.tw1.ru') throw new RuntimeException('TEST_ORIGIN_GUARD');
    $report['test_origin_guard']=true;
    $account=vsFullBoardDatabaseAccount('client');
    if(!in_array($account['host'],['localhost','127.0.0.1'],true)||$account['port']!==3306) throw new RuntimeException('LOCAL_TARGET_GUARD');
    $report['phase']='NATIVE_CLIENT_CONNECTION'; $report['native_factory_called']=true;
    // Unchanged pinned native factory: exactly one session timezone SET and one
    // DATABASE/CURRENT_USER/VERSION/port/connection identity SELECT. No other SET.
    $pdo=vsFullBoardDatabase('client');
    $report['native_connection_guard']=true; $report['configured_schema_matches_connected']=true;
    $report['factory_identity_selects_completed']=1; $report['factory_session_timezone_sets_completed']=1;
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
    $report['privileges']=qa68Privileges($observations['grants'],$account['database']);
    $report['native_security_metadata_requirements_match']=qa68MetadataMatch($report['schema_requirements'],$report['privileges']);
    unset($observations,$account,$pdo);
    if(!safeFiles($root,$provided,$meta,$expectedCode)) throw new RuntimeException('FILES_CHANGED_AFTER_METADATA');
    $report['source_and_config_bytes_unchanged']=true;
    $report['status']='COMPLETE_METADATA_OBSERVATION'; $report['phase']='FINISHED';
} catch(Throwable $error) {
    $allowed=['INPUT_GUARD','QA67_LOADER_PIN_CHANGED','FILE_GUARD','TEST_ROOT_GUARD','TEST_ORIGIN_GUARD','LOCAL_TARGET_GUARD',
      'FILES_CHANGED_AFTER_METADATA','METADATA_QUERY_NOT_ALLOWED','HOSTED_CONFIG_REQUIRED','HOSTED_CONFIG_NOT_ENABLED',
      'HOSTED_HTTPS_ORIGIN_INVALID','HOSTED_ORIGINS_NOT_SEPARATE','HOSTED_DATABASE_ROLE_NOT_CONFIGURED',
      'HOSTED_DATABASE_UNAVAILABLE','HOSTED_DATABASE_IDENTITY_MISMATCH','HOSTED_DATABASE_OPTIONS_MISMATCH','HOSTED_DOCUMENT_ROOT_MISMATCH'];
    $report['reason']=in_array($error->getMessage(),$allowed,true)?$error->getMessage():'NATIVE_METADATA_CHECK_FAILED';
    $report['driver_code']=qa68DriverCode($error);
}
echo json_encode($report,JSON_THROW_ON_ERROR|JSON_UNESCAPED_SLASHES),"\n";
'''

class NativeReads(FixedReads):
    def __init__(self):
        super().__init__()
        self.private = self.open_child_dir(self.root, 'private', True)
        self.hosting = self.open_child_dir(self.private, 'hosting', True)
        self.native_snapshots = {}

    def read_native(self, relative):
        if relative not in CODE_PINS:
            raise Blocked('CODE_OUTSIDE_FIXED_ALLOWLIST')
        parent = self.hosting if relative.startswith('private/hosting/') else self.private
        fd = os.open(relative.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_NONBLOCK,dir_fd=parent)
        try:
            before=os.fstat(fd)
            expected,size=CODE_PINS[relative]
            if not stat.S_ISREG(before.st_mode) or before.st_uid!=self.owner or before.st_nlink!=1 or before.st_size!=size:
                raise Blocked('CODE_FILE_GUARD')
            body=b''
            while len(body)<=size:
                chunk=os.read(fd,min(65536,size+1-len(body)))
                if not chunk: break
                body+=chunk
            after=os.fstat(fd)
            if signature(before)!=signature(after) or len(body)!=size or hashlib.sha256(body).hexdigest()!=expected:
                raise Blocked('CODE_PIN_OR_STABILITY')
            self.native_snapshots[relative]=(parent,signature(after),after)
        finally:
            os.close(fd)

    def native_stable(self):
        for relative,(parent,expected,_) in self.native_snapshots.items():
            if signature(os.stat(relative.rsplit('/',1)[1],dir_fd=parent,follow_symlinks=False))!=expected:
                return False
        return self.stable()



def main():
    report={'schema':'viksale.qa68.native-security-metadata/v1','status':'BLOCKED','phase':'SOURCE_GUARDS',
            'native_factory_called':False,'protected_config_db_accessed':False,
            'business_records_read':False,'raw_schema_or_grants_exported':False,
            'credentials_or_db_identity_exported':False,'runtime_configuration_hashed':False,
            'http_or_mail_executed':False,'data_schema_grants_or_site_changed':False}
    reader=None
    try:
        if set(REVIEWED_SHAPES)!=set(CONFIGS): raise Blocked('CONFIG_REVIEW_REQUIRED')
        reader=NativeReads()
        payload={name:base64.b64encode(reader.read(name)).decode('ascii') for name in CONFIGS}
        loader=reader.snapshots['config/full-board.php'][1]
        if len(loader)!=3913 or hashlib.sha256(loader).hexdigest()!=EXPECTED_LOADER_SHA256:
            raise Blocked('QA67_LOADER_PIN_CHANGED')
        if len(reader.snapshots['config/full-board.runtime.php'][1])!=572:
            raise Blocked('QA67_RUNTIME_CARRIER_SIZE_CHANGED')
        for name in CODE_PINS: reader.read_native(name)
        if not reader.native_stable(): raise Blocked('PRE_PARSE_STABILITY')
        env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C'}
        parsed_run=subprocess.run(['/usr/bin/php','-n','-r',TOKENIZER],
            input=json.dumps(payload,separators=(',',':')).encode('ascii'),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,cwd='/',env=env)
        if parsed_run.returncode or len(parsed_run.stdout)>131072: raise Blocked('TOKENIZER_PROCESS')
        parsed=json.loads(parsed_run.stdout)
        if parsed.get('status')!='COMPLETE' or set(parsed.get('files',{}))!=set(CONFIGS): raise Blocked('TOKENIZER_CONTRACT')
        for name,result in parsed['files'].items():
            if result.get('parse')!='PASS' or result.get('unknown_identifier_or_backtick') or result.get('interpolation_or_inline_html'):
                raise Blocked('CONFIG_TOKEN_CONTRACT')
            skeleton=result.get('skeleton')
            if not isinstance(skeleton,list): raise Blocked('CONFIG_TOKEN_CONTRACT')
            shape=hashlib.sha256(json.dumps(skeleton,ensure_ascii=True,separators=(',',':')).encode('ascii')).hexdigest()
            if shape!=REVIEWED_SHAPES[name]: raise Blocked('CONFIG_REVIEWED_SHAPE_CHANGED')
        main_shape=parsed['files']['config/full-board.php']
        if len(main_shape['include_sites'])!=3 or main_shape['loader_fixed_test_root_literal'] is not True:
            raise Blocked('FIXED_LOADER_CLOSURE_CHANGED')
        if parsed['files']['config/full-board.example.php']['literal_return_array_only'] is not True:
            raise Blocked('EXAMPLE_NOT_LITERAL_ARRAY')
        for name in ('config/full-board.runtime.php','config/travel.runtime.php'):
            shape=parsed['files'][name]
            if not shape['pure_json_base64_return'] or not shape['decoded_root_object'] or not shape['json_depth_positive_bounded'] or shape['include_sites']:
                raise Blocked('RUNTIME_NOT_PURE_JSON_CARRIER')
        if not reader.native_stable(): raise Blocked('PRE_EXECUTION_STABILITY')
        def metadata(info):
            return {key:int(getattr(info,'st_'+key)) for key in ('dev','ino','mode','uid','gid','nlink','size','mtime','ctime')}
        meta={name:metadata(os.stat(name.split('/')[1],dir_fd=reader.config,follow_symlinks=False)) for name in CONFIGS}
        meta.update({name:metadata(value[2]) for name,value in reader.native_snapshots.items()})
        private_input={'config_bytes':payload,'meta':meta}
        report['phase']='NATIVE_METADATA_HELPER'
        report['native_factory_called']=None  # Unknown if the bounded child exits without a report.
        child=subprocess.run(['/usr/bin/php','-n','-d','display_errors=0','-d','display_startup_errors=0',
            '-d','log_errors=0','-d','extension=pdo','-d','extension=pdo_mysql','-r',NATIVE],
            input=json.dumps(private_input,separators=(',',':')).encode('ascii'),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,cwd='/',env=env)
        if child.returncode or len(child.stdout)>16384: raise Blocked('NATIVE_HELPER_PROCESS')
        result=json.loads(child.stdout)
        if not isinstance(result,dict) or result.get('schema')!='viksale.qa68.native-security-metadata/v1':
            raise Blocked('NATIVE_REPORT_CONTRACT')
        for name in ('protected_config_db_accessed','business_records_read','raw_schema_or_grants_exported',
                     'credentials_or_db_identity_exported','runtime_configuration_hashed','http_or_mail_executed',
                     'data_schema_grants_or_site_changed'):
            if result.get(name) is not False: raise Blocked('NATIVE_REPORT_SCOPE')
        report=result
        report['outer_anchors_and_files_unchanged']=reader.native_stable()
        if not report['outer_anchors_and_files_unchanged']:
            report.update(status='BLOCKED',reason='POST_EXECUTION_STABILITY')
    except Blocked as error:
        report.update(status='BLOCKED',reason=str(error))
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        report.update(status='BLOCKED',reason='READ_OR_NATIVE_HELPER_UNAVAILABLE')
    finally:
        if reader is not None: reader.close()
    print('QA68_SECURITY_METADATA_BEGIN')
    print(json.dumps(report,ensure_ascii=True,separators=(',',':')))
    print('QA68_SECURITY_METADATA_END',flush=True)
    return 0 if report['status']=='COMPLETE_METADATA_OBSERVATION' else 2


if __name__=='__main__':
    raise SystemExit(main())
