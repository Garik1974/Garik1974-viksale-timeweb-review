# QA74-22 — inert private caller for one ADSRC

**Prepared for independent static review. NEW_CALLER_AV_REQUIRED. No execution.**

Only root integrates and may execute the one already authorized ADSRC. Current files are inert private repository content under reviews/qa74-22-20261206/caller/. No active workflow or activation/claim is created by this package.

## Exact scope

Repository Garik1974/Garik1974-viksale-timeweb-review, Private; execution branch qa74-22-adsrc-20261206-001. Main remains d934e304c0d1443e8f12bfe553c3606ac7bd3d9b. Candidate869d56919c50f5c4c6a6ab443ed977cff8d6d767; accepted package7e81ebe21901c57f88ad105d83c39564930d59bd, independent acceptance306853ce38cafbdbe42bf1355637f7e191c701b5, manifestSHA256df9a80082e10279792ff2ea055ecc6937d86b322516f7fe71f5e7ebc9cd3c202.

One ADSRC-01/native-publication-to-p59, one multipart, one draft, one native publish; no case substitution or retries. Existing CGI47625804628 and browser47621420411 are not replayed. Product, accepted manifest, entry and all QA21 Git blobs remain unchanged.

## Why REQUEST uses a QA21 ID

The accepted entry intentionally only accepts package/FUTURE-REQUEST.json and qa7421-adsrc-* IDs. The new, authorized request has unique ID qa7421-adsrc-qa7422-001. Its temporary output is QA21/future-results/that-ID; permanent evidence belongs to QA22/execution/run-<run_id>-attempt-1/.

After all gates and the one-use claim, caller copies new REQUEST.json over only the owned ephemeral checkout's working copy of FUTURE-REQUEST.json. It preserves/verifies/restores the exact original disabled bytes. The Git original, package manifest and source code are never edited. Restoration failure is BLOCKED and retains the private checkout.

## Antimalware gate and inventory

The owner supplied installed Kaspersky evidence for the unchanged base355 inputs:65package + ACCEPTANCE +289archive members,649/649checks,0detections/suspicious/skips/errors,exit0,12:45:16–20MSK06Dec2026. This is owner-attested base evidence; this author did not run antivirus or read the raw local scan log. Do not rescan unchanged base solely because this caller is new.

NEW_CALLER_AV is still missing. Scan every new caller file listed in CALLER-FILES.json plus CALLER-FILES.json itself. Include workflow-template.yml, its exact embedded bootstrap.py, caller.py and the fixed git-askpass.py. There are no remote uses/actions, pip/apt/npm installation steps or extra dependency downloads. Hash/static review is not an antivirus result.

AV-RECEIPT-TEMPLATE.json is unfilled evidence, not a clean result. A future normalized receipt must bind exact base and new-caller evidence, immutable full inventory commit/path/SHA, safe primary scan report, scanner/definitions/times/method/source/exit/detections, and complete NEW caller source coverage. CLI uses the actual command_argv; GUI uses the factual owner/controlling-Codex procedure or saved-report source with null/empty argv. Both require the same immutable primary_report; no fictitious command is requested. inventory/all_inventory_files_scanned refer only to the NEW scan scope; the separately pinned base_scan supplies the already accepted355 inputs. Separate base/new scans are a coverage union; no false single-scan claim. Unknown, unsupported nested inputs, skipped/error/excluded active files or findings block execution.

Installed runner binaries retain the accepted version/hash gates; this source scan does not claim their current antivirus scan. Archived start_site CGI shell wrappers are inactive in selected ADSRC; fixed embedded PHP/JS are covered through the scanned parent sources. No artificial active blocker is added for inactive wrappers.

## Activation is a separate final action

Do not place ACTIVATE-TEMPLATE.json at activation/ACTIVATE.json now. All activation evidence fields are null/false. Root must first freeze/review exact caller inputs, retain the accepted base scan and confirm a clean new-caller scan. Then root may copy exact workflow-template bytes to .github/workflows/qa7422-adsrc.yml on the separate execution branch and create the fully pinned ACTIVATE.json as the last action. No change to main or manual workflow_dispatch registration is needed for the planned branch-specific push event.

The workflow watches only this branch and this exact activation path. It grants contents:write for the same-branch claim/results and actions:read for duplicate detection. It uses no secrets from Timeweb or owner PAT. The built-in GitHub token is confined to the external control plane. Source checkout and GitHub evidence writes are outside the scenario namespace; entry receives a clean allowlisted environment without the token.

The workflow's Ubuntu24 label does not guarantee image20261129.29.1. Actual ImageOS/ImageVersion/RUNNER_OS/RUNNER_ARCH are forwarded unchanged, never injected as expected values. Mismatch blocks. The owned checkout is under GITHUB_WORKSPACE, not /tmp; all ancestor/owner/mode checks remain. No shared ancestor is chmodded.

## Single attempt

run_attempt must be1. Branch history must contain exactly the current run. Concurrency serializes jobs but is not the uniqueness proof. After all gates, caller atomically creates execution/ATTEMPT-CLAIM.json on the same execution branch through create-only Contents API (sha absent). Any existing claim, conflict, changed parent or network uncertainty stops before entry, without retry. A successful claim is consumed even if a subsequent preflight/scenario is BLOCKED. Nothing deletes/resets it.

## Evidence and cleanup

Caller invokes unchanged entry exactly once, captures only bounded safe JSON stdout and never exposes raw child stderr. The accepted coordinator controls its services, SQL/browser resources, namespaced processes, short profiles and Xvfb; caller does not duplicate destructive inner cleanup. Allowed evidence is QA7421-ENTRY/EXECUTION plus the existing adsrc JSON/redacted PNG allowlist. It is committed atomically only to QA22 execution paths on the same branch.

After entry returns, the request must be restored. Only when inner cleanup is confirmed and the primary evidence is published does bootstrap remove its exact own checkout, checking device/inode/UID/GID/mode and fd-safe rmtree. A separate QA7422-BOOTSTRAP.json records the actual checkout cleanup on the private execution branch. Unknown process/file cleanup retains resources and blocks. External hard cancellation/timeout can prevent receipts; never infer cleanup from a green/terminated Actions status.

The job hard timeout is30minutes; there is no outer timeout-kill/retry that bypasses the accepted entry's bounded cleanup. Source checkout and control-plane operations have bounded calls. Any failed publication is BLOCKED; already published primary evidence is not replaced by a success claim.

## Current verification

Files and owner instructions were read through the private GitHub connector, sources were written/hashed in memory, and detached commits were used. No local filesystem, shell, Python parser/compiler, SQL, browser, CGI, antivirus execution, public repository, DeepSeek or Timeweb was used. This is source preparation; independent review and the new-caller scan remain necessary before activation.

Timeweb HOLD. ACT and GROWTH remain outside this task.
