# QA74-21 — closed ADSRC package for independent static acceptance

This directory contains a complete, hash-pinned **future** test harness. No workflow, trigger, queue submission, auto-publisher, diagnostic replay or full ADSRC execution is part of QA74-21. `FUTURE-REQUEST.json` has `execution_authorized=false` and `owner_approved=false`. Calling `entry.py` with that parked request stops at `REQUEST_PARKED_NO_EXECUTION` before version commands or allocation.

## Immutable inputs and finite assembly

- Private repository: Garik1974/Garik1974-viksale-timeweb-review.
- Base review: 529fb291db956c50b9224a376fd049ed77b1b5e1.
- Product candidate: 869d56919c50f5c4c6a6ab443ed977cff8d6d767, 141 unchanged files; tree SHA256 b20b4192f6fdcee2a430b1bae90165393eb15060b8c100e8d1ad9d4d8a3d1c71.
- Eight unchanged originals: COPY revision 00d76fdd0c078e675ad673cdfffe02339e819c48. Assembled native149 tree SHA256 c82f3017d66bb0592977221d8a80f93d9de7849354ffffec3d6257992bd137f9.
- Existing native postcommit vsdAdSource call is retained. There is no new event handler or fixture source event.
- All eight QA20 delta files are preserved byte for byte under `overlay/qa20/`. The final `runtime/adsrc_worker.py` is derived only to attach short owned browser paths and cleanup; `webdriver.py`, browser flags, 50s timeout and native product bytes stay unchanged.
- `baseline/` contains the exact42 QA17 ZIP members (41 manifest-pinned files plus its historical manifest). This was decoded and checked only in memory through GitHub reads, with no filesystem or code execution.
- `inputs/commerce.zip` and `inputs/qa65.zip` reuse existing private Git blobs, freshly read/hash-checked. Existing source selection verifies their sizes/SHA, nested136-source archive, source136 manifest, candidate141 changes, and eight originals before application use.
- `source-inspection/runtime/native_runtime.py` is an exact read-only inspection copy of the archived cleanup runtime; the future runtime still loads the pinned archive member through the unchanged loader.

`MANIFEST.json` closes every execution input by path, size, SHA256 and Git blob. Its50 `runtime_files` are the unique staging map; original historical descriptions are not interpreted as current request bodies. The manifest itself is pinned by the parked request. README/build receipt are inspection metadata, not imported runtime dependencies.

## Current scenario contract

`CURRENT-SCENARIO-CONTRACT.json` explicitly supersedes only stale QA17 fixture/source-map descriptions of photos, draft examples and excluded media branch. The historical files and their schema/reference hashes remain unchanged.

Future sequence: native synthetic customer login → native goods schema GET → **one multipart photo POST** → **one draft POST using returned P** → **one publish POST using returned D** → freshly authenticated native moderator → one native Today request and strict SQL/API/DOM P59 plus safe captures.

P is photo.id, D is draft.id, A is publish.id. D and A are different entities and may have equal numeric values. Source.ad_id and ads/draft/photo/ext relations must use A. Initial ads/drafts/ext/source/publication-consent/photo counts and owned media must all be zero. After publication there is exactly one source event, one native photo and one publication in moderation. The source hash is8 bytes. No photo/source row is inserted as a fixture.

The PNG is99B/32×32; multipart263B, field photo. Limits remain CGI upload2MiB/post8MiB/max20, gateway65536B and native10MiB/6000side/24MP/rate/ownership controls. The actor is32002 user/private/active; staff32003 moderator uses native password/OTP. CSRF, Origin, legal version2026-10-10, moderation, ownership and delivery flags are retained. sus_min is absent→native false→0, not5.

The accepted test checks the suspicious-source P59 card only. Native ads_today/ads_moder may be recorded but are not claimed accepted; full publication-form UI, image HTTP GET and moderation approval are outside this finite scenario. Label/value/caption equality and original geometry tolerance<0.25 CSS px/clip inset2 remain unchanged.

## Runtime and cleanup contract

Accepted CGI PASS47625804628 and browser PASS47621420411 are input evidence, never replayed here. Ubuntu24 image20261129.29.1/Linux X64, Python3.12.3, PHP CGI8.3.6/cgi-fcgi, GD2.3.3, Chrome/driver158.0.8127.88 are required. Actual image environment values pass unchanged across entry→namespace→worker; constants are not substituted for missing metadata. CGI, GD and seven module hashes are enforced from the exact QA20 gate/profile. Historical Chrome/driver binary SHA was not measured; null is explicit.

PHP roots retain /tmp/qa743-shop-qa7417-owned-<8>/runtime and the original observer/schema guards. Each browser independently receives /tmp/q21-<8>/r/w-<8>/b, TMPDIR≤32B and profile≤40B. The unchanged webdriver creates each fresh b/profile; helper checks real ancestors, owner0, mode0700, canonical paths and no symlink roots/profile. XAUTHORITY stays0600 inside the owned PHP/runtime root. No diagnostic driver-log adapter is loaded.

Future entry requires a nonroot private Actions caller, first attempt, matching installed environment and actual Git checkout. It opens one fresh empty network namespace containing only lo and no external route. Product CGI has its existing network/mail/process disables, a fixed loopback CONNECT proxy and local closed OTP receiver. External connections are never forwarded; denial attempts are not misreported as zero attempts. Runtime uid0 differs from the accepted isolated CGI probe uid1001; no same-VM/identity claim is made.

All temporary directories are0700 and staged/input files0600. The worker first closes its browsers, local gateway/receiver and fresh private MySQL/datadir, then removes known source/media/temp/profile resources. Before SQL, owned Xvfb lock/socket identities are bound to its PID/start time/UID/group/session and fresh namespace. After xvfb-run exits, both exact owned paths must be absent; the existing shared /tmp/.X11-unix parent is checked unchanged and never removed. The test-only runtime close guard confirms gateway/handler/process shutdown before permitting the unchanged baseline's filesystem removal; uncertainty retains owned paths and blocks.

A bounded3s read-only observation may wait for the already captured own Xvfb to finish its normal wrapper teardown; zero-process and exact path-absence requirements remain strict. Every incomplete process scan (permission, I/O or parse uncertainty) produces an explicit unknown receipt and prevents removal. Inner worker timeout/cleanup signals also use the verified process identity and pidfd. The external entry-created sudo-wrapper group has its own PID/start/PGRP/SID/UID guard and a separately labelled scope.

Namespace cleanup binds each signalled process instance to PID/start time/net namespace/group/session/UID and pidfd. Identity mismatches or remaining processes block the new coordinator's final root deletion. The immutable historical runtime's destructive close is invoked only after the new guard confirms owned processes and handlers have stopped and the private tree identity still matches; unknown state retains the tree and yields BLOCKED. The historical runtime bytes remain unchanged. Final outer root removal rechecks device/inode/owner/mode and uses fd-safe rmtree; unknown/live state is retained and reported BLOCKED. Only bounded allowlisted JSON and redacted PNG evidence survives; raw OTP/credentials/cookies/CSRF/request or response bodies and raw logs are excluded.

## Future activation is separate

A future owner-authorized phase must provide a private caller; no such workflow is created here. It must accept the exact package commit and independent `safety-review/ACCEPTANCE.json` commit. The entry checks git ancestry **and** reads the accepted package manifest and independent acceptance bytes by immutable commits: status PASS, exact package/manifest, STATIC_PACKAGE_ONLY, execution_authorized=false, runtime_executions0. Static acceptance itself does not authorize execution.

Only after separate owner authorization may the parked request be filled with those accepted commits and explicit true authorization fields, preserving its manifest SHA and single-scenario/no-retry limits. The future caller invokes entry explicitly with that request. A fresh own output path is required; any version/hash/schema/role/owner mismatch stops before the affected phase without install, substitution or retries.

No Python syntax interpreter, product, SQL, CGI, browser, shell, local sandbox, DeepSeek or public repository was invoked for this QA21 preparation. New Python has source/structure review only; an independent reviewer must accept the final immutable hashes. Missing/unavailable runtime requirements remain BLOCKED at future preflight. There is no claim of a runtime PASS.

Timeweb HOLD. No live database, main domain, payment/mail provider or production setting is part of this package.
