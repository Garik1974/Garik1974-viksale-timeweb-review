"""QA67 read-only observation of two fixed host config source files.

Only token_get_all(TOKEN_PARSE) and bounded pure JSON decoding are used in PHP;
no application/config require/include/eval, SQL, HTTP, writes or directory scans.
Only full-board.php receives an explicitly authorized whole-file before SHA.
The runtime carrier and individual configuration values are never hashed/exported.
This observation is not permission, grant, mail delivery or effective runtime proof.
"""
import base64
import hashlib
import json
import os
import stat
import subprocess

ROOT = "/home/c/cc131013/viksale-review-20261203"
CONFIGS = ("config/full-board.php", "config/full-board.runtime.php")
MAX_BYTES = 131072
REVIEWED_MAIN_REDACTED_SHAPE = "1b9394c6029ae7e2c8dd0d23f651052160af14f84c1a03ba3346d82aadb81858"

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
            if ($encoded!==null) return [false,false,false,null];
            $encoded=literalText($t[1]); $parts[]='PAYLOAD';
        } else $parts[]=is_array($t)?$t[1]:$t;
    }
    $pattern='/\Areturn json_decode \( base64_decode \( PAYLOAD(?: , true)? \) , true , ([1-9][0-9]{0,2}) , JSON_THROW_ON_ERROR \) ;\z/D';
    if (!preg_match($pattern,implode(' ',$parts),$matched) || (int)$matched[1]>512) return [false,false,false,null];
    if (!is_string($encoded) || !preg_match('/\A[A-Za-z0-9+\/]*={0,2}\z/D',$encoded)) return [false,false,true,null];
    $decoded=base64_decode($encoded,true);
    if (!is_string($decoded)) return [false,false,true,null];
    try { $object=json_decode($decoded,false,(int)$matched[1],JSON_THROW_ON_ERROR); }
    catch(Throwable) { return [false,false,true,null]; }
    return [true,is_object($object),true,$object];
}

function runtimeKnownInputs(object $root): array {
    $database=$root->database??null;
    $accounts=is_object($database)?($database->accounts??null):null;
    $present=is_object($accounts)&&property_exists($accounts,'security_writer');
    $writer=$present?$accounts->security_writer:null;
    $writerFields=is_object($writer)
        && is_string($writer->username??null)&&$writer->username!==''
        && is_string($writer->password??null)&&$writer->password!==''
        && is_string($writer->grant_host??null)&&$writer->grant_host!=='';
    $compared=0; $alias=false;
    if($writerFields) foreach(['client','public','admin'] as $name) {
        $other=is_object($accounts)?($accounts->{$name}??null):null;
        if(is_object($other)&&is_string($other->username??null)&&$other->username!=='') {
            $compared++; if($other->username===$writer->username) $alias=true;
        }
    }
    $features=$root->features??null;
    $security=is_object($features)?($features->customer_security??null):null;
    $mail=$root->mail??null;
    return [
        'database_accounts_security_writer'=>[
            'present'=>$present,'is_object'=>is_object($writer),
            'username_password_grant_host_nonempty_strings'=>$writerFields,
            'has_per_role_connection_fields'=>is_object($writer)
                &&(property_exists($writer,'database')||property_exists($writer,'host')||property_exists($writer,'port')),
            'other_known_principal_inputs_available'=>$compared>0,
            'username_alias_to_available_client_public_admin'=>$compared>0?$alias:null],
        'features_customer_security'=>[
            'present'=>is_object($features)&&property_exists($features,'customer_security'),
            'is_object'=>is_object($security),'enabled_exact_true'=>is_object($security)&&($security->enabled??null)===true,
            'device_actions_and_login_review_are_booleans'=>is_object($security)
                &&is_bool($security->device_actions??null)&&is_bool($security->login_review??null)],
        'mail'=>['present'=>property_exists($root,'mail'),'is_object'=>is_object($mail),
            'enabled_exact_true'=>is_object($mail)&&($mail->enabled??null)===true,
            'send_field_present'=>is_object($mail)&&property_exists($mail,'send'),
            'send_is_null'=>is_object($mail)&&property_exists($mail,'send')&&$mail->send===null,
            'send_is_nonempty_string'=>is_object($mail)&&is_string($mail->send??null)&&$mail->send!=='',
            'callable_or_delivery_evaluated'=>false]
    ];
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
    [$carrier,$object,$boundedDepth,$runtimeObject]=pureJsonCarrier($ts);
    $b=prefixBody($ts);
    $fixedRoot=is_array($b[0]??null) && $b[0][0]===T_VARIABLE && ($b[1]??null)==='='
      && is_array($b[2]??null) && $b[2][0]===T_CONSTANT_ENCAPSED_STRING && ($b[3]??null)===';'
      && literalText($b[2][1])==='/home/c/cc131013/viksale-review-20261203';
    return ['parse'=>'PASS','skeleton'=>$skeleton,'include_sites'=>$includes,
        'unknown_identifier_or_backtick'=>$unknown,'interpolation_or_inline_html'=>$interpolation,
        'literal_return_array_only'=>literalArrayOnly($ts),'pure_json_base64_return'=>$carrier,'decoded_root_object'=>$object,'json_depth_positive_bounded'=>$boundedDepth,'loader_fixed_test_root_literal'=>$fixedRoot,
        'runtime_known_inputs'=>($carrier&&$object)?runtimeKnownInputs($runtimeObject):null];
}
try {
    $in=json_decode(stream_get_contents(STDIN),true,8,JSON_THROW_ON_ERROR);
    $out=[];
    foreach($in as $name=>$body) {
        if(!in_array($name,['config/full-board.php','config/full-board.runtime.php'],true)) throw new RuntimeException();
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


def main():
    report = {
        'schema':'viksale.qa67.host-config-input-observation.v1','status':'BLOCKED',
        'read_paths':list(CONFIGS),'application_or_config_executed':False,
        'php_tokenizer_executed':False,'sql_executed':False,'http_executed':False,
        'site_written':False,'protected_config_db_accessed':False,
        'configuration_values_exported':False,'individual_secret_values_hashed':False,
        'runtime_config_hashed':False,'whole_loader_file_sha256_exported':False,
        'whole_loader_pin_scope':'Explicitly authorized full-board.php byte pin; not an individual credential hash',
        'effective_configuration_evaluated':False,'mysql_account_existence_checked':False,
        'transport_source_or_delivery_checked':False,'files':{},
        'limits':[
            'Only known selectors in full-board.runtime.php are classified; no discovery of other configs.',
            'Absence in observed inputs does not establish absence of a MySQL account or mail component.',
            'Input presence does not prove that the real loader uses the input, that a role connects, or that mail sends.',
            'The main loader includes are tokenized, never followed; example and travel configs are not accessed.',
            'This result alone does not authorize applying a host configuration change.'
        ],
    }
    reader = None
    try:
        reader = FixedReads()
        main_body = reader.read(CONFIGS[0])
        payload = {CONFIGS[0]:base64.b64encode(main_body).decode('ascii')}
        report['files'][CONFIGS[0]] = {'status':'READ','bytes':len(main_body)}
        try:
            runtime_body = reader.read(CONFIGS[1])
            payload[CONFIGS[1]] = base64.b64encode(runtime_body).decode('ascii')
            report['files'][CONFIGS[1]] = {'status':'READ','bytes':len(runtime_body)}
        except FileNotFoundError:
            report['files'][CONFIGS[1]] = {'status':'MISSING'}
        if not reader.stable():
            raise Blocked('SOURCE_OR_ANCHOR_CHANGED')
        report['php_tokenizer_executed'] = True
        run = subprocess.run(['/usr/bin/php','-n','-r',TOKENIZER],
            input=json.dumps(payload,separators=(',',':')).encode('ascii'),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,cwd='/',
            env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
        if run.returncode or len(run.stdout)>131072:
            raise Blocked('TOKENIZER_PROCESS')
        result=json.loads(run.stdout)
        if result.get('status')!='COMPLETE' or set(result.get('files',{}))!=set(payload):
            raise Blocked('TOKENIZER_OUTPUT_CONTRACT')
        info=result['files'][CONFIGS[0]]
        if info.get('parse')!='PASS' or not isinstance(info.get('skeleton'),list):
            raise Blocked('MAIN_SOURCE_PARSE')
        skeleton=info['skeleton']
        redacted=json.dumps(skeleton,ensure_ascii=True,separators=(',',':')).encode('ascii')
        main_report=report['files'][CONFIGS[0]]
        main_report.update(parse='PASS',
            matches_reviewed_qa64_redacted_shape=hashlib.sha256(redacted).hexdigest()==REVIEWED_MAIN_REDACTED_SHAPE,
            fixed_test_root_literal=info.get('loader_fixed_test_root_literal') is True,
            contains_known_literal_keys={key:('S:'+key in skeleton) for key in ('security_writer','customer_security','mail','accounts')},
            application_includes_followed=False)
        if CONFIGS[1] in payload:
            runtime_info=result['files'][CONFIGS[1]]
            runtime_report=report['files'][CONFIGS[1]]
            carrier=(runtime_info.get('parse')=='PASS' and runtime_info.get('pure_json_base64_return') is True
                     and runtime_info.get('decoded_root_object') is True and runtime_info.get('json_depth_positive_bounded') is True)
            runtime_report.update(parse=runtime_info.get('parse')=='PASS',pure_data_carrier=carrier,
                                  known_inputs=runtime_info.get('runtime_known_inputs') if carrier else None,
                                  inputs_evaluated=carrier)
        if not reader.stable():
            raise Blocked('SOURCE_OR_ANCHOR_CHANGED')
        main_report['whole_source_file_sha256']=hashlib.sha256(main_body).hexdigest()
        report['whole_loader_file_sha256_exported']=True
        report['anchors_and_files_unchanged']=True
        report['status']='COMPLETE_SOURCE_OBSERVATION'
    except Blocked as error:
        report['reason']=str(error)
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        report['reason']='SOURCE_READ_OR_TOKENIZER_UNAVAILABLE'
    finally:
        if reader is not None:
            reader.close()
    print(json.dumps(report,ensure_ascii=True,separators=(',',':')),flush=True)
    return 0 if report['status']=='COMPLETE_SOURCE_OBSERVATION' else 2


if __name__ == '__main__':
    raise SystemExit(main())
