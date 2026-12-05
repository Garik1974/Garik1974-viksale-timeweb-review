"""QA68 dry-run only: derive a three-file host change without writing anything.

Content reads are limited to two pinned config files. Callback directory/file
are metadata-only. PHP only tokenizes before/after strings; no config/application
evaluation, SQL, auth, mail, directory creation, backup creation or apply occurs.
"""
import base64
import hashlib
import json
import os
import re
import stat
import subprocess

ROOT = "/home/c/cc131013/viksale-review-20261203"
READ_PINS = {
    "config/full-board.php": (3913, "5b4a0eb547507b022786eb814e104f41f5ce2d6c7454f021d8cfdfb4ffde3ecc"),
    "config/source-pins.json": (73843, "93ceda5c1b29ed47abf46bf0be95862bd3d253d814a50c6ab54b4a1799e958cb"),
}
CALLBACK = "private/customer-mail/CustomerLoginMail.php"
CALLBACK_BYTES = 2247
CALLBACK_SHA256 = "7ca31fbfb94d1146f0b9cca5070658a738c39fe4247edbd32bd5c7955ebc05fe"
MANIFEST_AFTER_BYTES = 73962
MANIFEST_AFTER_SHA256 = "336ce7462b4fad27ff1569c54ff85eacfc951f22ed6e1290f3d1d8f1fbbf4334"
TOKEN_PLAN_REASONS = frozenset({
    'PLANNER_INPUT', 'LOADER_PIN_CHANGED', 'LOADER_UNRECOGNIZED_SHAPE', 'PLANNED_NAME_ALREADY_USED',
    'FINAL_CONFIG_RETURN_NOT_UNIQUE', 'CONFIG_VARIABLE_UNRECOGNIZED', 'DISABLED_MAIL_ASSIGNMENT_NOT_UNIQUE',
    'EDIT_SPANS_OVERLAP', 'BYTE_PRESERVATION_FAILED', 'TOKENIZER_OR_DERIVATION_FAILED',
})

TOKEN_PLAN = r'''
ini_set('display_errors','0'); ini_set('log_errors','0');
function qa68Literal($token,string $wanted): bool {
    if(!is_array($token)||$token['kind']!==T_CONSTANT_ENCAPSED_STRING) return false;
    $text=$token['text']; $quote=$text[0]??'';
    return ($quote==="'"||$quote==='"') && substr($text,-1)===$quote
      && !str_contains($text,'\\') && substr($text,1,-1)===$wanted;
}
function qa68Kind($token,int $kind,string $text=''): bool {
    return is_array($token)&&$token['kind']===$kind&&($text===''||$token['text']===$text);
}
function qa68Symbol($token,string $wanted): bool {
    return is_array($token)&&$token['kind']===null&&$token['text']===$wanted;
}
function qa68StatementBoundary(array $tokens,int $index): bool {
    $previous=$tokens[$index-1]??null;
    return qa68Kind($previous,T_OPEN_TAG)||qa68Symbol($previous,';')||qa68Symbol($previous,'}');
}
try {
    $input=json_decode(stream_get_contents(STDIN),true,4,JSON_THROW_ON_ERROR);
    if(!is_array($input)||array_keys($input)!==['before_b64']) throw new RuntimeException('PLANNER_INPUT');
    $before=base64_decode($input['before_b64'],true);
    if(!is_string($before)||strlen($before)!==3913
      ||hash('sha256',$before)!=='5b4a0eb547507b022786eb814e104f41f5ce2d6c7454f021d8cfdfb4ffde3ecc') throw new RuntimeException('LOADER_PIN_CHANGED');
    $offset=0; $depth=0; $tokens=[];
    foreach(token_get_all($before,TOKEN_PARSE) as $token) {
        $kind=is_array($token)?$token[0]:null; $text=is_array($token)?$token[1]:$token;
        $start=$offset; $offset+=strlen($text);
        if(in_array($kind,[T_WHITESPACE,T_COMMENT,T_DOC_COMMENT],true)) continue;
        if(in_array($kind,[T_FUNCTION,T_FN,T_CLASS,T_NAMESPACE,T_EVAL,T_INLINE_HTML,T_ENCAPSED_AND_WHITESPACE,T_START_HEREDOC,T_END_HEREDOC,T_CLOSE_TAG,
          T_ENDIF,T_ENDFOR,T_ENDFOREACH,T_ENDWHILE,T_ENDSWITCH,T_ENDDECLARE],true)
          ||$text==='`') throw new RuntimeException('LOADER_UNRECOGNIZED_SHAPE');
        if($text==='}') $depth--;
        if($depth<0) throw new RuntimeException('LOADER_UNRECOGNIZED_SHAPE');
        if(qa68Literal(['kind'=>$kind,'text'=>$text],'security_writer')
          ||qa68Literal(['kind'=>$kind,'text'=>$text],'customer_security')
          ||($kind===T_VARIABLE&&$text==='$qa68CustomerLoginMail')) throw new RuntimeException('PLANNED_NAME_ALREADY_USED');
        $tokens[]=['kind'=>$kind,'text'=>$text,'start'=>$start,'end'=>$offset,'depth'=>$depth];
        if($text==='{') $depth++;
    }
    if($depth!==0||$offset!==strlen($before)) throw new RuntimeException('LOADER_UNRECOGNIZED_SHAPE');
    $n=count($tokens); $returns=0;
    foreach($tokens as $token) if($token['kind']===T_RETURN) $returns++;
    if($returns!==1||!qa68Kind($tokens[$n-3]??null,T_RETURN)
      ||!qa68Kind($tokens[$n-2]??null,T_VARIABLE)||!qa68Symbol($tokens[$n-1]??null,';')
      ||$tokens[$n-3]['depth']!==0||!qa68StatementBoundary($tokens,$n-3)) throw new RuntimeException('FINAL_CONFIG_RETURN_NOT_UNIQUE');
    $variable=$tokens[$n-2]['text'];
    if(!preg_match('/\A\$[A-Za-z_][A-Za-z0-9_]*\z/D',$variable)) throw new RuntimeException('CONFIG_VARIABLE_UNRECOGNIZED');
    $matches=[];
    for($i=0;$i+14<$n;$i++) {
        if(qa68Kind($tokens[$i],T_VARIABLE,$variable)&&$tokens[$i]['depth']===0&&qa68StatementBoundary($tokens,$i)
          &&qa68Symbol($tokens[$i+1],'[')&&qa68Literal($tokens[$i+2],'mail')&&qa68Symbol($tokens[$i+3],']')
          &&qa68Symbol($tokens[$i+4],'=')&&qa68Symbol($tokens[$i+5],'[')
          &&qa68Literal($tokens[$i+6],'enabled')&&qa68Kind($tokens[$i+7],T_DOUBLE_ARROW)
          &&qa68Kind($tokens[$i+8],T_STRING,'false')&&qa68Symbol($tokens[$i+9],',')
          &&qa68Literal($tokens[$i+10],'send')&&qa68Kind($tokens[$i+11],T_DOUBLE_ARROW)
          &&qa68Kind($tokens[$i+12],T_STRING,'null')&&qa68Symbol($tokens[$i+13],']')&&qa68Symbol($tokens[$i+14],';')) {
            $matches[]=[$tokens[$i]['start'],$tokens[$i+14]['end']];
        }
    }
    if(count($matches)!==1) throw new RuntimeException('DISABLED_MAIL_ASSIGNMENT_NOT_UNIQUE');
    [$start,$end]=$matches[0]; $returnAt=$tokens[$n-3]['start'];
    if($end>$returnAt) throw new RuntimeException('EDIT_SPANS_OVERLAP');
    $mail='$qa68CustomerLoginMail = require dirname(__DIR__)'
      ."\n    . '/private/customer-mail/CustomerLoginMail.php';\n"
      .'if (!($qa68CustomerLoginMail instanceof \\Closure)) {'
      ."\n    throw new \\RuntimeException('CUSTOMER_MAIL_CALLBACK_REQUIRED');\n}\n"
      .$variable."['mail'] = [\n    'enabled' => true,\n    'send' => \$qa68CustomerLoginMail,\n];\n"
      .'unset($qa68CustomerLoginMail);';
    $security='if (!is_array('.$variable."['database']['accounts']['client'] ?? null)) {\n"
      ."    throw new \\RuntimeException('CUSTOMER_SECURITY_CLIENT_ACCOUNT_REQUIRED');\n}\n"
      .$variable."['database']['accounts']['security_writer'] = ".$variable."['database']['accounts']['client'];\n"
      .$variable."['features']['customer_security'] = [\n    'enabled' => true,\n"
      ."    'device_actions' => false,\n    'login_review' => false,\n];\n";
    $prefix=substr($before,0,$start); $oldMail=substr($before,$start,$end-$start);
    $middle=substr($before,$end,$returnAt-$end); $suffix=substr($before,$returnAt);
    $after=$prefix.$mail.$middle.$security.$suffix;
    token_get_all($after,TOKEN_PARSE); // Parse only. No PHP source execution.
    $reversed=substr($after,0,$start).$oldMail
      .substr($after,$start+strlen($mail),strlen($middle))
      .substr($after,$start+strlen($mail)+strlen($middle)+strlen($security));
    if($reversed!==$before) throw new RuntimeException('BYTE_PRESERVATION_FAILED');
    echo json_encode(['status'=>'PLANNED_STATIC',
      'before_bytes'=>strlen($before),'before_sha256'=>hash('sha256',$before),
      'after_bytes'=>strlen($after),'after_sha256'=>hash('sha256',$after),
      'unique_disabled_mail_assignment'=>true,'unique_final_same_config_return'=>true,
      'existing_client_mapping_copied_exactly'=>true,'other_source_bytes_preserved'=>true,
      'in_memory_reverse_matches_before'=>true,'before_and_after_parse'=>true,
      'config_evaluated'=>false,'after_source_exported'=>false],JSON_THROW_ON_ERROR),"\n";
} catch(Throwable $error) {
    $allowed=['PLANNER_INPUT','LOADER_PIN_CHANGED','LOADER_UNRECOGNIZED_SHAPE','PLANNED_NAME_ALREADY_USED',
      'FINAL_CONFIG_RETURN_NOT_UNIQUE','CONFIG_VARIABLE_UNRECOGNIZED','DISABLED_MAIL_ASSIGNMENT_NOT_UNIQUE',
      'EDIT_SPANS_OVERLAP','BYTE_PRESERVATION_FAILED'];
    $reason=in_array($error->getMessage(),$allowed,true)?$error->getMessage():'TOKENIZER_OR_DERIVATION_FAILED';
    echo json_encode(['status'=>'BLOCKED','reason'=>$reason],JSON_THROW_ON_ERROR),"\n"; exit(2);
}
'''


class Blocked(Exception):
    pass


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


class FixedPlanReads:
    def __init__(self):
        self.fds = []
        self.anchors = []
        self.snapshots = {}
        self.absent = []
        self.target_metadata = []
        self.owner = os.geteuid()
        current = os.open('/', os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.fds.append(current)
        for component in ROOT.strip('/').split('/'):
            current = self.directory(current, component)
        self.root = current
        if os.fstat(self.root).st_uid != self.owner:
            raise Blocked('TEST_ROOT_OWNER')
        self.config = self.directory(self.root, 'config', True)
        self.private = self.directory(self.root, 'private', True)

    def directory(self, parent, name, owned=False):
        fd = os.open(name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        self.fds.append(fd)
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode) or (owned and info.st_uid != self.owner):
            raise Blocked('DIRECTORY_GUARD')
        self.anchors.append((parent, name, signature(info)))
        return fd

    def read(self, relative):
        if relative not in READ_PINS:
            raise Blocked('READ_OUTSIDE_TWO_FIXED_PATHS')
        expected_size, expected_hash = READ_PINS[relative]
        name = relative.split('/')[1]
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK, dir_fd=self.config)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_uid != self.owner or before.st_nlink != 1 or before.st_size != expected_size:
                raise Blocked('PINNED_FILE_METADATA')
            chunks = []
            remaining = expected_size + 1
            while remaining:
                chunk = os.read(fd, min(65536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            data = b''.join(chunks)
            after = os.fstat(fd)
            if signature(before) != signature(after) or len(data) != expected_size or hashlib.sha256(data).hexdigest() != expected_hash:
                raise Blocked('PIN_OR_STABILITY')
            self.snapshots[name] = signature(after)
            return data
        finally:
            os.close(fd)

    def callback_presence(self):
        try:
            directory = os.stat('customer-mail', dir_fd=self.private, follow_symlinks=False)
        except FileNotFoundError:
            self.absent.append((self.private, 'customer-mail'))
            return {'directory_exists': False, 'file_exists': False,
                    'existing_directory_guard': None, 'existing_file_guard': None,
                    'optional_new_private_directory': True}
        if not stat.S_ISDIR(directory.st_mode) or directory.st_uid != self.owner:
            raise Blocked('CALLBACK_DIRECTORY_GUARD')
        fd = self.directory(self.private, 'customer-mail', True)
        if signature(os.fstat(fd)) != signature(directory):
            raise Blocked('CALLBACK_DIRECTORY_CHANGED')
        try:
            file_info = os.stat('CustomerLoginMail.php', dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            self.absent.append((fd, 'CustomerLoginMail.php'))
            return {'directory_exists': True, 'file_exists': False,
                    'existing_directory_guard': True, 'existing_file_guard': None,
                    'optional_new_private_directory': False}
        self.target_metadata.append((fd, 'CustomerLoginMail.php', signature(file_info)))
        return {'directory_exists': True, 'file_exists': True,
                'existing_directory_guard': True,
                'existing_file_guard': stat.S_ISREG(file_info.st_mode) and file_info.st_uid == self.owner and file_info.st_nlink == 1,
                'optional_new_private_directory': False}

    def stable(self):
        for parent, name, expected in self.anchors + self.target_metadata:
            if signature(os.stat(name, dir_fd=parent, follow_symlinks=False)) != expected:
                return False
        for name, expected in self.snapshots.items():
            if signature(os.stat(name, dir_fd=self.config, follow_symlinks=False)) != expected:
                return False
        for parent, name in self.absent:
            try:
                os.stat(name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            return False
        return True

    def close(self):
        for fd in reversed(self.fds):
            os.close(fd)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Blocked('MANIFEST_DUPLICATE_KEY')
        result[key] = value
    return result


def manifest_plan(before):
    document = json.loads(before, object_pairs_hook=unique_object)
    if not isinstance(document, dict) or list(document) != ['schema', 'files'] or document['schema'] != 'viksale.full-board-source-pins.v1':
        raise Blocked('MANIFEST_SCHEMA')
    files = document['files']
    if not isinstance(files, dict) or len(files) != 617 or list(files) != sorted(files) or CALLBACK in files:
        raise Blocked('MANIFEST_ENTRIES')
    for name, digest in files.items():
        if not isinstance(name, str) or not re.fullmatch(r'(?:www|private)/[A-Za-z0-9_./-]+', name) or '..' in name or '//' in name or not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest):
            raise Blocked('MANIFEST_ENTRY')
    if (json.dumps(document, ensure_ascii=True, indent=2) + '\n').encode('ascii') != before:
        raise Blocked('MANIFEST_CANONICAL_BYTES')
    updated = {'schema': document['schema'], 'files': dict(sorted({**files, CALLBACK: CALLBACK_SHA256}.items()))}
    after = (json.dumps(updated, ensure_ascii=True, indent=2) + '\n').encode('ascii')
    inserted = ('    ' + json.dumps(CALLBACK) + ': ' + json.dumps(CALLBACK_SHA256) + ',\n').encode('ascii')
    if after.count(inserted) != 1 or after.replace(inserted, b'', 1) != before:
        raise Blocked('MANIFEST_NONADDITIVE_CHANGE')
    if len(after) != MANIFEST_AFTER_BYTES or hashlib.sha256(after).hexdigest() != MANIFEST_AFTER_SHA256:
        raise Blocked('MANIFEST_AFTER_PIN')
    return {'path': 'config/source-pins.json', 'before_bytes': len(before),
            'before_sha256': READ_PINS['config/source-pins.json'][1],
            'after_bytes': len(after), 'after_sha256': hashlib.sha256(after).hexdigest(),
            'existing_617_entries_and_bytes_preserved': True, 'one_callback_entry_added': True}


def main():
    report = {'schema': 'viksale.qa68.host-change-dry-run/v1', 'status': 'BLOCKED',
              'dry_run_only': True, 'site_written': False, 'directories_created': False,
              'backups_written': False, 'sql_auth_http_mail_executed': False,
              'config_evaluated': False, 'protected_config_db_accessed': False,
              'runtime_config_accessed': False, 'callback_content_read_or_hashed': False,
              'host_configuration_values_exported': False, 'after_host_source_exported': False,
              'apply_authorized_by_result': False, 'stateful_login_authorized_by_result': False,
              'database_isolation': 'PARTIAL_UNCHANGED', 'files': [],
              'planned_edits': [
                'Replace the unique literal disabled-mail assignment with the fixed customer-login callback require and mail.enabled=true.',
                'Before the unique final return, copy database.accounts.client exactly to database.accounts.security_writer.',
                'Set customer_security enabled=true, device_actions=false, login_review=false; preserve other configuration bytes and values.',
                'Add only the fixed callback source pin; preserve all 617 existing manifest entries and bytes.',
                'Create the pinned callback only after proving current absence; an existing unknown file is never overwritten.'
              ]}
    reader = None
    try:
        reader = FixedPlanReads()
        loader = reader.read('config/full-board.php')
        manifest = reader.read('config/source-pins.json')
        presence = reader.callback_presence()
        report['callback_presence'] = presence
        if not reader.stable():
            raise Blocked('PRE_PARSE_STABILITY')
        planned_manifest = manifest_plan(manifest)
        child = subprocess.run(['/usr/bin/php', '-n', '-d', 'display_errors=0', '-d', 'log_errors=0', '-r', TOKEN_PLAN],
            input=json.dumps({'before_b64': base64.b64encode(loader).decode('ascii')}, separators=(',', ':')).encode('ascii'),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15, cwd='/',
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
        if len(child.stdout) > 4096:
            raise Blocked('TOKENIZER_OUTPUT_LIMIT')
        result = json.loads(child.stdout)
        if child.returncode or not isinstance(result, dict) or result.get('status') != 'PLANNED_STATIC':
            if isinstance(result, dict) and set(result) == {'status', 'reason'} and result.get('status') == 'BLOCKED':
                reason = result.get('reason')
                if isinstance(reason, str) and reason in TOKEN_PLAN_REASONS:
                    report['tokenizer_subreason'] = reason
            raise Blocked('TOKENIZER_DERIVATION_BLOCKED')
        expected = {'status', 'before_bytes', 'before_sha256', 'after_bytes', 'after_sha256',
                    'unique_disabled_mail_assignment', 'unique_final_same_config_return',
                    'existing_client_mapping_copied_exactly', 'other_source_bytes_preserved',
                    'in_memory_reverse_matches_before', 'before_and_after_parse', 'config_evaluated', 'after_source_exported'}
        if set(result) != expected or result['before_bytes'] != 3913 or result['before_sha256'] != READ_PINS['config/full-board.php'][1]:
            raise Blocked('TOKENIZER_RESULT_CONTRACT')
        if type(result['after_bytes']) is not int or not 3913 < result['after_bytes'] < 8192 or not isinstance(result['after_sha256'], str) or not re.fullmatch(r'[a-f0-9]{64}', result['after_sha256']):
            raise Blocked('TOKENIZER_AFTER_PIN_CONTRACT')
        for key in ('unique_disabled_mail_assignment', 'unique_final_same_config_return', 'existing_client_mapping_copied_exactly',
                    'other_source_bytes_preserved', 'in_memory_reverse_matches_before', 'before_and_after_parse'):
            if result[key] is not True:
                raise Blocked('TOKENIZER_DERIVATION_CONTRACT')
        if result['config_evaluated'] is not False or result['after_source_exported'] is not False:
            raise Blocked('TOKENIZER_SCOPE_CONTRACT')
        report['files'] = [dict(path='config/full-board.php', **{key: value for key, value in result.items() if key != 'status'}),
                           planned_manifest,
                           {'path': CALLBACK, 'before_exists': presence['file_exists'], 'before_sha256': None,
                            'after_bytes': CALLBACK_BYTES, 'after_sha256': CALLBACK_SHA256,
                            'source_is_reviewed_local_candidate': True}]
        if not reader.stable():
            raise Blocked('POST_PARSE_STABILITY')
        report['anchors_source_files_and_target_presence_unchanged'] = True
        if presence['file_exists']:
            raise Blocked('CALLBACK_ALREADY_EXISTS_BEFORE_UNREAD')
        report['status'] = 'COMPLETE_DRY_RUN_PLAN'
    except Blocked as error:
        report['reason'] = str(error)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        report['reason'] = 'FIXED_READ_OR_TOKENIZER_UNAVAILABLE'
    finally:
        if reader is not None:
            reader.close()
    print('QA68_HOST_CHANGE_PLAN_BEGIN')
    print(json.dumps(report, ensure_ascii=True, separators=(',', ':')))
    print('QA68_HOST_CHANGE_PLAN_END', flush=True)
    return 0 if report['status'] == 'COMPLETE_DRY_RUN_PLAN' else 2


if __name__ == '__main__':
    raise SystemExit(main())
