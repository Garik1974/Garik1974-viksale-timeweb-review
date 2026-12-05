<?php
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
