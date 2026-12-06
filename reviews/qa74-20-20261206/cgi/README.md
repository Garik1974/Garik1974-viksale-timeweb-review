# QA74-20 · isolated installed CGI capability package

**Prepared, static checks PASS; no CGI execution by this author.** Only root may trigger the single reviewed request after independent verification. Browser PASS 47621420411 is accepted and is not repeated. Product candidate `869d56919c50f5c4c6a6ab443ed977cff8d6d767` remains unchanged; no product file is in this capability package.

This document, `MANIFEST.json`, and `STATIC-CHECKS.json` belong in the closed review repository. Publish only the four explicitly listed generic files to the public synthetic repository. The public request template contains only preparation and synthetic input hashes; root fills the actual public preparation commit and adds the request in its own final commit. Never publish this README or private product/source pins to that repository.

## Exact execution venue and frozen profile

The root integrator identified the authorized synthetic target as `Garik1974/github-actions-sandbox`, whose initial main is `cd4529c4a8ce17d80bff3f41c1c5028c2d4cb163`. Its existing smoke run is not this capability test and must not be repeated or used as CGI evidence.

The new workflow is a single `ubuntu-24.04` job, one push request, no matrix/retry, no dependency installation, no product/database/browser action. It requires the already observed `ImageOS=ubuntu24`, `ImageVersion=20261129.29.1`, `RUNNER_OS=Linux`, `RUNNER_ARCH=X64`, and Python3.12.3. A different image yields exact BLOCKED before the isolated check. The checkout action is pinned to the previously used SHA and disables persisted credentials. The workflow token has `contents:read` only and never enters the clean child environment.

`CGI-PROFILE.json` fixes `/usr/bin/php-cgi8.3`, effective PHP8.3.6 and `cgi-fcgi`, `-n`, the original seven extension names (`pdo,mysqlnd,pdo_mysql,mbstring,ctype,fileinfo,iconv`), and only the already installed canonical `/usr/lib/php/20230831/gd.so`. CGI and module files/ancestors must be regular/canonical/no-symlink, root-owned, not group/world writable, and ELF64 little-endian x86-64. Their actual hashes are measured before and after the single CGI call. Historical CGI binary SHA is not known: this proves the required installed version/profile, not byte identity to an unrecorded historical binary.

The explicit module addition is isolated harness configuration, not an installation. No replacement CGI, module search/fallback, package manager, PHP version/lint invocation, or retry is used. Missing CGI or GD yields `PINNED_CGI_MISSING` / `EXISTING_GD_MODULE_MISSING` in `INSTALLED_COMPONENT_PREFLIGHT`, with `cgi_invocations=0`. A present but incompatible/unavailable capability returns the actual measured reason and stops.

The `disable_functions` literal equals pinned QA17 `environment/linux_flow.py` SHA256 `b9aa933a0ca8e579f30163cc8a177f7b33cc7e83b9229d865c0bb0c6393d85ac`. Preserve this extension/security/temporary-path profile for the future ADSRC HTTP CGI. Its product observer/entry script is deliberately absent from this synthetic capability probe; their allowed local path must still be validated by the future harness.

## Isolation, one CGI call, and evidence

The outer dispatcher verifies that the commit contains exactly one newly added request at `requests/cgi-capability-20261206-001.json`, based on the reviewed preparation commit, with exact three input SHA256 hashes. It rejects rerun attempts and any other change.

The dispatcher creates a new `/tmp/gd-<8>` directory, records uid/gid/mode/dev/ino, then enters a fresh network namespace through the already installed sudo/unshare/Python. The worker verifies its namespace differs from the outer one and reads **`/proc/self/net`**, not an inherited sysfs view: only loopback, no non-loopback routes. It drops supplementary groups and root privilege to the original runner before launching PHP. The CGI process has no credentials in its environment, no route out, all native network/mail/process/dl functions disabled, `allow_url_*` false, sendmail `/bin/false`, and `open_basedir` restricted to its own root.

One fictional 99-byte PNG32×32 with IHDR/IDAT/IEND only is written to `f/synthetic.png` mode0600, under mode0700 ancestors. PHP decodes PNG, creates/resamples a true-color image, encodes one WebP at native quality82, and reads back its type/dimensions/regular-file identity and hash. This is explicitly **WebP encode plus metadata readback**, not a claim that WebP input decoding or every application upload path has passed. The receipt fields `webp_encoded_readback=true` and `webp_decoded=false` preserve that distinction.

Effective CGI checks include PHP/SAPI, no host ini/scanned ini, all requested loaded extensions/functions, GD PNG/WebP flags and image-type bits, module directory, same disabled functions, owned root/sys/upload temp, actual file-upload/post limits at least99/263 bytes and max_file_uploads≥1. Existing limits are measured, not raised. Raw CGI output/errors are not exported. A nonempty stderr/PHP error log is a measured BLOCKED with byte count and hash; an allowed JSON result is retained only after CGI framing checks.

CGI timeout is22 seconds, outer isolation timeout55 seconds. There is one Popen for CGI and no automatic second attempt. A bounded JSON receipt is printed in numbered4096-character base64 chunks with a full SHA256 so root can read the original Actions log and preserve identical bytes in the closed repository. No generic sandbox publisher is imported or installed; no product/material upload occurs. Only synthetic measurements go into the public job log.

A bounded, correctly framed/schema-valid CGI measurement is retained **before** checking independent exit/log acceptance guards. Likewise a valid worker receipt is retained before outer stderr/timeout/process-topology/status-exit guards. These guards still block acceptance exactly as before; they no longer discard a measured version, phase, capability or cleanup result when a different guard fails.

## Cleanup and limits

The worker terminates/reaps its CGI child on all error paths, rechecks canonical uid/mode/dev/ino of its root, rejects unexpected links/types/owners, removes its fixture, PHP script/log, upload/sys temp and generated WebP, and records the count of removed filesystem descendants. That count is not a process count.

The outer controller independently checks the created process group by PGID/session/start ticks/effective owner, without command lines, and records live members before/after. It signals only that group and reports BLOCKED if a live member or unreaped wrapper remains. It independently verifies root absence or removes the same owned tree after worker failure. Public input hashes remain equal after the diagnostic. Output JSON is written only into the directory newly created and identity-checked by this invocation.

No temporary runtime exists during static preparation. Static PASS does not attest installed GD/WebP, actual cleanup, or full ADSRC readiness. Root must preserve the exact runtime PASS/FAIL/BLOCKED and phase of the one invocation. No SQL, native publication, authentication, browser, ACT, GROWTH, Timeweb, payments, delivery, or live setting is invoked. Timeweb remains HOLD.

## Minimum next step

Root verifies owner instructions, independent review, public remote bytes and exact image/script bounds; then adds the one request after the preparation commit. Read the resulting job log, reassemble and hash its primary JSON, preserve it privately with public run ID/environment/time/commit, and bind the actual CGI/module/profile hashes to the prepared future ADSRC gate. If installed CGI/GD or the pinned image is unavailable, preserve that BLOCKED without replacement or another run.
