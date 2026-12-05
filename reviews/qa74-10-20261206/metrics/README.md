# QA74-10 · isolated P59 metric cases

This package implements only the three bounded cases prepared in QA74-9 at commit
c29b64f74c22d48e76c36bba3b5cb381f42616b5. QA74-10 explicitly authorizes their
execution; the original PREPARED_ONLY inputs are retained byte-for-byte.

## Entrypoint

    php [root-owned confinement flags] metrics/run_case.php <case> <variant> <private-dir>/result.json

Required environment, supplied by the root coordinator in an otherwise cleaned environment:

- QA7410_METRICS_DSN: mysql:unix_socket=<absolute>;dbname=<expected>;charset=utf8mb4
  (field order may differ; no host, port or extra DSN fields).
- QA7410_METRICS_USER / QA7410_METRICS_PASSWORD: synthetic principal inside the
  fresh owned MySQL instance only; never printed or placed on the command line.
- QA7410_METRICS_EXPECTED_DB: exact name matching the case prefix below plus
  12 lowercase hexadecimal characters.
- QA7410_METRICS_PRIVATE_DIR: an existing, canonical, empty owned directory;
  result must be exactly result.json inside this directory.

The coordinator owns MySQL initialization, database creation and removal,
network namespace, process deadline, capture of bounded results and the final
database/instance cleanup receipt. The helper does not create/drop databases,
install software or start services.

## Ten independent processes and database instances

| Case | Variant | DB prefix before the 12-hex suffix |
|---|---|---|
| ACT-01 | positive | qa7410_m_act_positive_ |
| ACT-01 | bot | qa7410_m_act_bot_ |
| ACT-01 | no_session | qa7410_m_act_no_session_ |
| ACT-01 | absent | qa7410_m_act_absent_ |
| ADSRC-01 | positive | qa7410_m_adsrc_positive_ |
| GROWTH-01 | positive | qa7410_m_growth_positive_ |
| GROWTH-01 | legacy_only | qa7410_m_growth_legacy_only_ |
| GROWTH-01 | anonymous_only | qa7410_m_growth_anonymous_only_ |
| GROWTH-01 | time_flag_off | qa7410_m_growth_time_flag_off_ |
| GROWTH-01 | valid_zero | qa7410_m_growth_valid_zero_ |

Each process verifies the exact input/source hashes, UNIX-only DSN, expected
database name and zero preexisting tables. It creates only the tables selected
from the exact eleven native CREATE statements stored as review data in the
pinned SCHEMA-BLOCKS. ACT/absent creates none. There is no package SQL import.

Native source is confined to VsDash.php/config59.php and, for GROWTH,
Stat.php/Core.php. Bootstrap, client login, ad publication, receiver, browser
consent, notification, payment and cron entry points are not loaded.
db()/feature()/tariff() are explicit local module inputs described in the
accepted plan; they are not app policy changes. Empty PHP sessions contain no
authentication or role fields.

## Runtime gates

The root runner provides already installed PHP 8.3 CLI/MySQL 8 through a fresh
network namespace with only loopback up and no default routes. MySQL uses
--skip-networking and a private UNIX socket. If the existing unshare/ip/MySQL/PHP
capabilities are missing or denied, stop without installation or a wider boundary.

Run PHP with -n and only existing PDO/mysqlnd/pdo_mysql/mbstring/ctype/fileinfo/
iconv extensions as needed; session support is required. Set allow_url_fopen=0,
allow_url_include=0, display_errors=0, log_errors=0, and a narrow open_basedir
covering the package and owned runtime area. At minimum disable:
mail, exec, shell_exec, system, passthru, proc_open, popen, fsockopen,
pfsockopen, stream_socket_client. The coordinator may disable more network/process
functions. The helper verifies these INI facts and reports the namespace receipt
as REQUIRED_FROM_ROOT_WRAPPER; the coordinator supplies the measured proof.

Before workloads, root should lint run_case.php using this existing PHP.
No PHP/MySQL execution took place during local source preparation.

## Result contract

- Exit 0: result status PASS.
- Exit 2: result status BLOCKED, including a clock-boundary INCONCLUSIVE reason.
- Bounded UTF-8 JSON, maximum 60,000 bytes, schema
  viksale.qa7410.metric-case/v1.
- Keys: case, variant, status, stop, steps, sources, runtime, db, observations,
  warnings, source_after, private_cleanup, started_utc, finished_utc.
- stop identifies the exact stage and a fixed reason/class/source file/line.
  PDO details are restricted to SQLSTATE and numeric driver code.
- No raw exception/warning text, keys, credentials, PHP session IDs, network HMAC,
  IP values or native source/config contents are exported.
- Expected ACT/absent native query failures are counted as two bounded
  PDOException log records; they do not become numeric zero.
- The helper removes only its sessions/spool/www/error-log paths before writing
  result.json. The coordinator always drops the corresponding DB/server and
  proves cleanup, including after a BLOCKED case.
- A case failure does not authorize source/schema fixes or broad retests;
  continue the other independent cases.

GROWTH input files are explicit synthetic receiver-shaped module fixtures.
Their passage through the native collector does not prove a native HTTP /st
request, visitor consent, browser behaviour or a running scheduled collector.
The positive expected 180 seconds / 2 visitors = 90 seconds is still a prediction
until a primary execution receipt exists. Ten unavailable application sources
are not promoted by these isolated module results.
