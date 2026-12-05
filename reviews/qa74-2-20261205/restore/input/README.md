# QA742 · clean restore of prepared synthetic inputs

This package is a narrow restore harness. It does not repeat the accepted QA73
login, photo upload, moderation or concurrent checkout acceptance suites.
It does not access Timeweb or read any working database.

## Authoritative instruction and limits

No new attachment is visible in the task context. The existing instruction used
is QA74 `HANDOFF.md`, section «Восстановление на чистой изолированной среде»,
published at commit `4cb96d75e0dc90d7562f4c029a70a1990abd3584`, together with
`restore/RESTORE-READINESS.md`. QA74-2 starts from review baseline
`b6a0dd66855619a27188d5a808480c294fdaa397`.

Those documents describe scenario source packages, not a full working-site
backup. Historical QA73 generated business rows and approved image bytes are
not retained as a database/media backup. This package therefore carries an
explicitly new **prepared synthetic snapshot**, fixed before the runtime job.
It must not be described as restoration of historical or production records.

## Exact inputs

The caller supplies four unmodified archives under the following explicit
transport names. Original archive names and SHA256 are fixed in the harness
and `SOURCE-PROVENANCE.json`. This naming does not substitute a derived archive
for a historical QA72 base archive.

| Transport path | Original input | Role |
|---|---|---|
| `archives/native.zip` | `qa73-native-account-input.zip` | Native app files only |
| `archives/board.zip` | `qa73-board-input-003.zip` | Board app, 15 original DDL, two config manifests |
| `archives/shop.zip` | `qa73-commerce-concurrency-input-002.zip` | Shop app, 27 DDL/explicit synthetic seed files |
| `archives/mail.zip` | `qa741-mail-input.zip` | Closed-mail candidate files only; never activated |

All four archives are safely extracted into separate private roots. The exact
archive hash and every internal manifest are verified. No prior `run.py` is
imported or executed. The Board archive's pinned `native_runtime.py` supplies
only existing process, TLS/HTTP and cleanup helpers. The new runtime creates a
fresh private MySQL datadir and never starts the old SMTP listener.

## Prepared snapshot

`snapshot/board-data.sql` contains 14 INSERT statements into exact source schema
tables. It prepares one listing `74201`, draft `74202`, photo `74203`, moderation
record `74204`, synthetic owner `74211` and synthetic staff `74212`. The listing
is active, with chat-only privacy and `local_test=false`. The `approve` row is a
prepared fixture fact; no new native moderation action is claimed. Password
markers are deliberately unusable and no login/session fixture is created.

`snapshot/SNAPSHOT.json` fixes SQL/media hashes, IDs and expected counts. The
three media files are a 64×64 synthetic original PNG and separately prepared
source/reviewed WebP bytes. The PNG algorithm is the exact QA73 generator. WebP
was prepared with the recorded Pillow/libwebp versions; it is not claimed to be
the historical QA73 media or output of a newly tested native image encoder.
Restore requires no Pillow installation and does not regenerate these bytes.

## Runtime contract

Run only in the independently verified disposable Windows VM / fresh Ubuntu
24.04 WSL1 import. Provisioning is performed by the outer wrapper; daemon
autostart is suppressed by its `policy-rc.d`. Required packages:

`ca-certificates openssl mysql-server-core-8.0 mysql-client-core-8.0 php8.3-cli
php8.3-cgi php8.3-mysql php8.3-mbstring php8.3-gd lighttpd lighttpd-mod-openssl`.

```text
python3 -B /opt/viksale-qa742-restore/harness/restore.py \
  --package-root /opt/viksale-qa742-restore \
  --artifact-dir /opt/viksale-qa742-results \
  --isolation-mode DISPOSABLE_VM_LOOPBACK
```

The exact paths, root UID, WSL kernel marker and Ubuntu 24.04 are required. The
mode is explicit: services bind to literal loopback, PHP mail/network/shell
functions are disabled, and only the harness' own socket/datadir is used.
No kernel-level egress firewall is claimed. OS packages/rootfs are external
dependencies, so this is not a self-contained offline OS image.

## Restore and readback levels

1. Materialize and verify all four source packages separately. Native and mail
   stop at file restoration, inheriting previously accepted runtime evidence.
2. Create an empty Board schema on the fresh server; import all 15 exact DDL in
   source order, changing only schema/principal bindings to newly owned names.
   Keep source constraints, columns, views and stored procedures intact.
3. Import the prepared Board data snapshot and copy its two pinned WebP files
   outside DocumentRoot. Generate a private, disposable configuration with
   independent fresh keys, disabled mail/registration/features and no sessions.
4. Create a different empty Shop schema. Import its exact 27 DDL/synthetic seed
   files. Check the prepared product/stock link and zero orders/items/reserves;
   do not execute checkout, native Shop HTTP or payment code.
5. Verify the Board listing/draft/photo/moderation/reviewed-photo join by the
   same listing ID. Read only `/ad/74201/` and its exact photo URL through the
   unchanged native front controller, real PHP CGI, TLS and public-view DB role.
   Require HTTP 200, the card's correct image link and exact restored image SHA.
6. Stop owned processes, remove private datadir/config/keys/media and all
   extracted inputs. Outer WSL termination/unregister is proved separately by
   the executor receipt, never inferred by this Linux harness.

## Evidence contract

The required result is `QA742-RESTORE-RESULT.json`, schema
`viksale.qa742.clean-restore/v1`, with `outcome.steps` and `cleanup.completed`.
stdout contains only fixed keys `status`, `artifact`, `steps`, `cleanup`.

Safe artifacts are root JSON, `RESTORE-SQL/*.sql`, and
`RESTORE-MEDIA/*.png|*.webp|*.json`. Boundaries are 200 files, 12 MiB total and
4 MiB per file. No raw server log, HTTP page body, credentials or runtime config
is exported. The exact synthetic/public image bytes are retained.

The SQL evidence retains exact original Board/Shop DDL and every harness-issued
statement in execution order. Fresh schema/principal names are represented by
stable labels. Authentication literals and their original statement hash are
omitted. Other executed statement hashes are distinct from the artifact hash;
redacted administrative SQL is not called exact replay bytes. Native public
application statements, including its connection `SET SESSION`, follow pinned
unchanged PHP and are not captured by the harness SQL ledger.

No result here proves Timeweb's effective web runtime, DB principals, mail
receiver route or permission to deploy. No full-site restore is claimed.
