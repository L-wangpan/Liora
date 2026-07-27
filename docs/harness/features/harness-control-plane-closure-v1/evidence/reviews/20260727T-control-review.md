# Harness Control Plane Closure v1 Review Report

## Identity

- Feature ID：`harness-control-plane-closure-v1`
- Review ID：`20260727T-control-review`
- Feature Revision：`2`
- Reviewed Commit：`d73775dc64d72f1bb9c465a82eb5bdad72d04077`
- Diff Range：`6999153aec63bc3dcf641621451fe892142151cd..d73775dc64d72f1bb9c465a82eb5bdad72d04077`
- Planning Artifact：`docs/harness/features/harness-control-plane-closure-v1/plan.md`
- Run Report：`docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-verify.md`
- Reviewer ID：`independent-harness-reviewer-20260727`
- Implementation Participants：`["root"]`
- Independence Attestation：Reviewer ID is absent from both the Manifest implementer list and the Review Sidecar implementation participants. This attests the declared independent review relationship; it does not claim external identity proof.

## Verdict

`CHANGES_REQUIRED`

No P1 finding was found. Six P2 findings and one P3 finding remain, so this Revision cannot advance to `APPROVED`.

## Findings

### P2-1 — The reviewed Git history deletes append-only Harness Evidence

- Severity：`P2`
- Rules：`HCC-005`, `HCC-012`; Harness Governance append-only Evidence rule.
- Evidence：`docs/harness/roles.md:142-147` requires existing Run/Review/Screenshot Evidence never be modified, deleted, or renamed; `scripts/harness_control.py:1725-1736` intentionally rejects any such history entry. In the reviewed range, commit `815099d56b27e13cd57468cbafafbb69c448e805` adds `docs/harness/features/family-hub-ui-v1/evidence/runs/family-hub-ui-v1.20260726T-reminder-calendar.run.meta.json`, and commit `0b2866b9093b9ba1476c142ca083b997617a2d5d` deletes that same path.
- Reproduction：`scripts/harness.sh ci-validate 6999153aec63bc3dcf641621451fe892142151cd d73775dc64d72f1bb9c465a82eb5bdad72d04077` exits `1` with `append-only Harness Evidence was changed in Git history at 0b2866b...`.
- Impact：The required Base→Head CI gate cannot pass even after later Review/Completion commits, and the history contradicts the Feature's own preservation contract even though the final tree no longer contains the synthesized Sidecar.
- Minimal fix direction：Rebuild the integration history from the declared base without ever adding the untrustworthy legacy Sidecar. Preserve the legacy Markdown unbound as planned, then bind a new implementation commit and generate new append-only Verify/Review Evidence.

### P2-2 — CI rejects the pre-control active Manifests this Feature is required to migrate

- Severity：`P2`
- Rules：`HCC-002`, `HCC-012`, `HCC-013`; progressive migration truthfulness.
- Evidence：`scripts/harness_control.py:1795` applies strict `validate_manifest_shape` to every snapshot, while `scripts/harness_control.py:1975-2018` snapshots and validates the Base version of every modified existing Manifest before calling transition validation. At base `6999153...`, `docs/harness/features/codelocator-debug-v1/manifest.json:1` is active (`IMPLEMENTED`) and has no `control`; the same is true of the other active migration inputs.
- Reproduction：Loading that exact Base snapshot and calling the production shape validator exits `1` with `active Feature requires control contractVersion 1` (`status=IMPLEMENTED`, `hasControl=false`).
- Impact：After P2-1 is removed, PR CI still cannot validate this Feature's core migration from active non-strict schema-v3 Manifests to truthful strict states. Existing tests cover strict→strict and new strict additions, but not the actual repository migration boundary.
- Minimal fix direction：Add a narrow, explicit CI migration transition for pre-control active schema-v3 Base snapshots. It must validate the permitted strict Head mapping, evidence clearing, provenance, blockers, and BLOCKED-UI declaration exception, with a regression over the real four migration shapes.

### P2-3 — Verify executes the working tree without proving it matches the bound source commit

- Severity：`P2`
- Rules：`HCC-004`, `HCC-008`; Verification Gate snapshot binding.
- Evidence：`docs/harness/contracts.md:192-199` requires the Integration Commit to match the verified checkout. `scripts/harness_control.py:975-999` starts Verify against the current repository root, while the historical scope check only validates `baseCommit..implementationCommit`; no preflight compares tracked or uncommitted in-scope content at execution time with `implementationCommit`.
- Observed run：The Task report records the Manifest binding commit `5ca8ff31d91871a7af4dc9ba738ae2399c8ea2ec` before Verify, while the emitted Sidecar claims source `d73775dc64d72f1bb9c465a82eb5bdad72d04077`. Those commits happen to differ only in control state here, but the command does not mechanically establish that condition.
- Impact：Tests can run against later or dirty implementation content while the immutable Run Evidence claims an older commit, so a PASSED Verify does not by itself prove the reviewed snapshot was executed.
- Minimal fix direction：Run verification in a detached clean worktree at `implementationCommit`, or fail unless every relevant tracked/untracked implementation path matches that commit. Record the checked execution tree identity and add dirty/later-content negative tests.

### P2-4 — A PASSED Verify Sidecar may record failing or malformed commands

- Severity：`P2`
- Rules：`HCC-005`, `HCC-008`; exact Verify Evidence contract.
- Evidence：`scripts/harness_control.py:1148-1152` accepts every command that is merely a string or object; it does not enforce the documented Verify command fields or require `exitCode == 0` when top-level status is `PASSED`. `scripts/harness_control.py:1210-1224` then returns the metadata as valid for transition/completion consumers.
- Reproduction：A focused isolated probe loaded a `VERIFY` Sidecar with `status=PASSED` and `commands=[{"argv":["false"],"exitCode":99}]`; production validation accepted it and returned the recorded exit code `99`.
- Impact：Internally contradictory evidence can authorize `VERIFIED`, `APPROVED`, and `DONE`, weakening the strict evidence contract independently of the correctness of the current Run file.
- Minimal fix direction：For `VERIFY`, require an exact command-entry schema (`argv`, timestamps, exit code, stdout, stderr), reject unknown/missing fields and nonzero exits under `PASSED`, and add transition/completion negative tests.

### P2-5 — Expected state/revision checks are not an atomic compare-and-swap

- Severity：`P2`
- Rules：`HCC-010`; atomic transition and stale-writer protection.
- Evidence：`docs/harness/contracts.md:38-39` promises expected state/revision will reject stale operations. `scripts/harness_control.py:2179-2188` reads and checks them once, but `scripts/harness_control.py:2211-2214` later replaces the file without a lock or a final content/version comparison; `scripts/harness_control.py:2146-2162` makes each individual replace atomic but does not serialize competing transitions.
- Reproduction：A barrier-controlled focused probe launched valid `INTENT→REQUEST_READY` and `INTENT→BLOCKED` transitions against the same Manifest. Both calls returned success (`BLOCKED`, `REQUEST_READY`), and the last replace silently won.
- Impact：Two Coordinators using the same expected status/revision can both succeed, losing one valid transition and its blockers/evidence despite the advertised stale-write protection.
- Minimal fix direction：Serialize per-Manifest transitions with a lock and re-read/compare the source under that lock, or implement an equivalent filesystem CAS. Add a deterministic concurrent-transition regression and fsync the parent directory after replace for durability.

### P2-6 — Direct Review rework cannot atomically bind the new implementation commit

- Severity：`P2`
- Rules：`HCC-004`, `HCC-010`; Task 9 rework contract.
- Evidence：`docs/harness/features/harness-control-plane-closure-v1/plan.md:1179-1183` requires a new Integration Commit after `CHANGES_REQUIRED`. `scripts/harness_control.py:2200-2210` clears Verify/Review Evidence for `CHANGES_REQUIRED→IMPLEMENTED` but deliberately leaves `provenance.implementationCommit` unchanged, and `transition_manifest` has no new-commit argument.
- Reproduction：The focused production-path probe returned the same value for `reviewedCommit` and post-rework `implementationCommit` (`2222...2222`).
- Impact：The advertised direct rework edge reaches `IMPLEMENTED` still bound to the rejected commit. Editing the commit before transition invalidates the existing Review binding; editing it afterward is outside the atomic transition and is rejected by Git transition validation as a same-state change.
- Minimal fix direction：Accept and validate a new implementation commit as part of the `CHANGES_REQUIRED→IMPLEMENTED` atomic transition, or remove that direct edge and document/enforce the planning-reset route. Add a regression asserting the replacement commit and invalidated evidence together.

### P3-1 — Role display metadata drifts from the authoritative role

- Severity：`P3`
- Rules：`HCC-003`; role/control truthfulness.
- Evidence：`docs/harness/features/harness-control-plane-closure-v1/manifest.json:9-10` currently declares `currentRole=review` but `currentRoleDisplayName=Harness Maintainer Agent`. `scripts/harness_control.py:2194-2197` updates only the stable role ID during every transition, and no strict validator checks the derived display value.
- Impact：Human handoff and audit views identify the wrong active role even though stable-ID authorization remains correct.
- Minimal fix direction：Update both fields from one canonical role catalog inside the atomic transition and reject inconsistent display metadata, or remove the derived display field from strict Manifests.

## Test Gaps

1. No test runs `ci-validate` across the actual pre-control active-Manifest migration boundary.
2. No negative Verify Sidecar test covers missing command fields or `PASSED` with nonzero command exits.
3. No Verify test proves the executed worktree content equals the bound implementation commit.
4. No concurrent transition test exercises two callers with the same expected status/revision.
5. The direct rework test checks Evidence clearing but does not require a replacement implementation commit.
6. No test validates `currentRoleDisplayName` against `currentRole`.

## Checklist Coverage

| Category | Result | Evidence / reason |
| --- | --- | --- |
| Scope And Architecture | N/A | No Android product source, Module, dependency, or platform architecture change is in the reviewed Diff; governance scope is covered below. |
| Resources And Localization | N/A | No Android resources or user-visible product strings changed. |
| Constants And Literal Values | N/A | No Kotlin/Android production constants changed. |
| Kotlin | N/A | No Kotlin production code changed. |
| MVI And UI State | N/A | No Android UI/MVI implementation changed. |
| Flow And Coroutines | N/A | No Flow or Coroutine implementation changed. |
| Visual Layout And Screenshot | N/A | Target Manifest declares `uiChange=false`; no product UI or screenshot evidence is applicable. |
| Strict/progressive state and Evidence contracts | FINDING | P2-3, P2-4, P2-6, and P3-1. |
| Actual Git Diff scope, deletions, and renames | FINDING | Final 29-path scope is declared, including deletion/rename-aware code, but P2-1 exposes a hidden append-only deletion in history. |
| Task claims and Verify evidence | FINDING | The reported 177 tests passed, but P2-1 contradicts the claim that no blocking Phase-A concern remains; P2-3/P2-4 weaken snapshot/evidence binding. |
| Stale/failed test XML | PASS | Fresh XML parsing rejects unchanged, failed, error, zero-test, and wrong-class reports. Current Feature has no required Android/JVM class and correctly records no fresh XML. |
| Append-only Evidence | FINDING | P2-1. Review files were absent before this Review and are created with a new unique ID. |
| Atomic transitions and completion | FINDING | Atomic file replacement and dry-run preservation pass, but P2-5 and P2-6 remain. |
| Role, FAST, and scope-alias protections | FINDING | Stable role scopes, FAST restrictions, canonical POSIX scope checks, and reviewer separation pass; P3-1 remains for human-readable role truth. |
| Active migration and BLOCKED-UI exception | FINDING | Final active migration declarations are conservative and the exact-prefix/null-key/runtime fail-closed exception is covered; P2-2 prevents CI acceptance of the migration itself. |
| CI snapshot/mode/history/governance binding | FINDING | Snapshot symlink/mode and reviewed-governance identity checks are present; P2-1, P2-2, and P2-3 remain. |
| Shell arbitrary-CWD and quoting | PASS | Repository root derives from the physical script path; control arguments use Bash arrays; arbitrary-CWD and run-ID forwarding tests are present. |
| Tests, docs, and templates | FINDING | The broad suites passed in immutable Verify Evidence, but the six targeted gaps above remain. Templates otherwise match the top-level Sidecar constants. |

## Visual Layout And Screenshot

- Verdict：`N/A`
- Reviewed Scenarios：None; no Android/UI Diff.
- Evidence Run ID / Source Commit binding：`N/A` for screenshot evidence; Verify Run is `20260727T-control-verify` bound to `d73775dc64d72f1bb9c465a82eb5bdad72d04077`.
- Clipping / truncation：`N/A`
- Alignment / spacing：`N/A`
- Overlap / viewport / system bars：`N/A`
- Automatic check correlation：`N/A`

## Architecture Notes

- The Diff remains within Harness governance and does not change Android product behavior.
- `FULL` is the truthful Profile for this governance change; no FAST/Profile-upgrade concern was found.
- No approved Architecture Note exception applies to any finding.
- The final active `family-hub-ui-v1` and `nanobanana-image-v1` BLOCKED declarations truthfully retain `uiChange=true` only under the narrow missing-screenshot-binding exception.

## Focused Probes

1. Pinned `ci-validate` range: exit `1`, append-only Sidecar deletion at `0b2866b...`.
2. Git Evidence history listing: only additions except the add/delete pair for the family-hub legacy Sidecar.
3. Base-snapshot strict validation: exit `1`, active pre-control Manifest rejected.
4. Contradictory Verify Sidecar: accepted `PASSED` with command exit `99`.
5. Concurrent transition barrier: both stale callers succeeded; last writer won.
6. Direct rework transition: implementation commit remained equal to the rejected reviewed commit.

The already-evidenced full Control/Scheduler/Screenshot/Protocol suites were not rerun.

## Required Transition

Transition to `CHANGES_REQUIRED`. Address every P2/P3 finding through the state machine, bind a new Integration Commit, create a new append-only Verify run, and request a new independent Review. Do not overwrite this Review or either existing Run Evidence pair.

## Metadata Sidecar

The same-stem Sidecar is `docs/harness/features/harness-control-plane-closure-v1/evidence/reviews/20260727T-control-review.meta.json`.
