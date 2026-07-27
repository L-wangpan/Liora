# Harness Control Plane Closure v1 Independent Re-review

## Findings

No P1, P2, or P3 finding remains. Counts: P1 `0`, P2 `0`, P3 `0`.

## Verdict

`APPROVED`

The Revision 2 rework closes all six prior P2 findings and the prior P3 finding. The reviewed implementation can advance from `VERIFIED` to `APPROVED` using this append-only Review Evidence.

## Identity And Independence

- Feature ID: `harness-control-plane-closure-v1`
- Review ID: `20260727T-control-review-r2`
- Feature Revision: `2`
- Reviewed Commit: `f45eaaad2e0baed272f08a33aeb404e3030c0bfa`
- Integration Diff: `6999153aec63bc3dcf641621451fe892142151cd..f45eaaad2e0baed272f08a33aeb404e3030c0bfa`
- Current integration history inspected through: `b313c2fb52050a5bea3cefd2c308aa0efc05afc8`
- Planning Artifact: `docs/harness/features/harness-control-plane-closure-v1/plan.md`
- Verify Run: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-verify-r2.md`
- Reviewer ID: `independent-harness-reviewer-20260727-r2`
- Implementation Participants: `["root"]`
- Independence attestation: the Reviewer did not implement the reviewed change. The Reviewer ID is absent from both the Manifest implementer list and the Sidecar implementation participants. This is a declared independence check, not external identity proof.

## Diff And History Review

- The declared Base-to-implementation range is a linear five-commit history. Its final diff contains 33 paths, all within the 20 declared `control.writeScopes`.
- The clean history never adds the synthetic family-hub legacy Sidecar rejected in the first Review. Every Harness Evidence entry in `6999153...f45eaaad` is addition-only; the pinned deletion/modification/rename history probe is empty.
- The four active schema-v3 Features migrate conservatively: `codelocator-debug-v1`, `family-hub-ui-v1`, and `nanobanana-image-v1` enter truthful `BLOCKED` states; `family-task-v1` remains `TEST_READY`. Evidence is cleared rather than reconstructed, provenance resolves to real Git objects, and both UI migrations retain `uiChange=true` under the exact missing-screenshot exception.
- The only commits after the reviewed implementation are the atomic `CHANGES_REQUIRED -> IMPLEMENTED` binding and the append-only schema-v2 Verify pair plus `IMPLEMENTED -> VERIFIED`. No implementation path changed after `f45eaaad`.
- `git diff --check 6999153...b313c2f` is silent and the tracked worktree was clean before this Review was created.

## Prior Finding Closure

| Prior finding | Result | Independent evidence |
| --- | --- | --- |
| P2-1 append-only history deletion | PASS | Clean integration history contains no Evidence `D/M/R/T` entry; production `ci-validate` advances past append-only enforcement. |
| P2-2 pre-control active migration | PASS | CI-only migration uses an explicit delta allowlist, preserves identity/profile/revision/plan/test selectors, clears stale Evidence, and fails closed outside the narrow conservative mapping. The real four migrations and negative variants pass focused tests. |
| P2-3 Verify/source snapshot mismatch | PASS | Preflight covers tracked, index, mode, ignored/excluded and untracked scoped content; commands run in a detached shared snapshot at the bound commit. The validated Manifest alone is overlaid. Schema-v2 Evidence records Commit, Git Tree, and exact scopes. |
| P2-4 malformed PASSED Verify commands | PASS | VERIFY entries require the exact six-field schema, non-empty argv, timezone-aware ordered timestamps, integer exit code and string outputs; PASSED requires every exit code to be zero. Transition/completion consumers use the same loader. |
| P2-5 non-atomic expected-state check | PASS | A persistent mode-0600 per-Manifest lock serializes callers; state/revision is re-read under lock; payload/inode are compared before descriptor-relative atomic replace and fsync. The canonical filesystem-root-to-Bundle descriptor chain is revalidated before and after the write and before success. |
| P2-6 stale rework implementation commit | PASS | `--implementation-commit` is mandatory only for `CHANGES_REQUIRED -> IMPLEMENTED`; it must be new, exist, descend from Base, equal HEAD, and satisfy scopes. Commit `099da27` atomically binds `f45eaaad` while clearing old Verify/Review bindings. |
| P3-1 role display drift | PASS | Scheduler owns the canonical Role catalog; strict validation rejects a present mismatch and transitions update stable ID and display together. The current pair is `review` / `Review Agent`. |
| Detached Android SDK bridge | PASS | Only one validated absolute existing `sdk.dir` from a regular non-symlink `local.properties` is copied into the snapshot as mode 0600; unrelated properties are omitted. Without the file, explicit SDK environment variables remain inherited. |

## Verify Run Binding

- Sidecar schema: `2`; Gate/Status: `VERIFY` / `PASSED`; Run ID: `20260727T-control-verify-r2`.
- `sourceCommit` and `executionTree.sourceCommit` both equal the reviewed Commit `f45eaaad2e0baed272f08a33aeb404e3030c0bfa`.
- `executionTree.sourceTree` is `3fb58f62b335b85e338cd20da6249d4b9c16b645`, exactly matching `git rev-parse f45eaaad^{tree}`.
- `executionTree.checkedScopes` exactly equals the Manifest's ordered 20-scope list.
- All seven command entries have the exact command schema, ordered timezone-aware timestamps, and exit code `0`.
- Recorded immutable results: Control `159/159`, Scheduler `39/39`, Screenshot Validator `24/24`, Protocol `15` Manifests / `3` UI Features. `requiredTestClasses` is correctly empty, so fresh Android/JVM XML is not applicable.

## Fresh Tests And Production Probes

1. `scripts/harness.sh control-test` — `159/159` PASS.
2. `scripts/harness.sh scheduler-test` — `39/39` PASS.
3. `scripts/harness.sh screenshot-validator-test` — `24/24` PASS.
4. `scripts/harness.sh protocol` — PASS, `15` Manifests and `3` UI Features.
5. Focused old-finding and late-hardening production-path set — `29/29` PASS. It covers the real four migrations; ignored/excluded, mode and symlink execution identity; detached-snapshot mutation; SDK sanitization; command-schema consumers; two-process CAS; descriptor-chain replacement; atomic rework binding; and role synchronization.
6. `scripts/harness.sh validate-feature harness-control-plane-closure-v1 --phase review` — PASS and resolves the current RED and schema-v2 Verify pair.
7. Direct Sidecar/Manifest comparison — PASS for exact revision, Commit, Tree, ordered scopes, empty required classes, seven command schemas, and zero exits.
8. `scripts/harness.sh ci-validate 6999153... b313c2f...` — expected exit `1` only with `Harness governance changes require a completed strict FULL Feature with current RED, Verify and Review bindings`. No append-only, migration, transition, scope, identity, or Evidence error precedes that owner-completion Gate.
9. Pinned Evidence history probe — silent for every deletion, modification, rename, or type change in the clean Base-to-current range.

Total broad Python tests: `222/222` PASS. The focused `29` tests are a subset and are not added to that total.

## Checklist Coverage

| Category | Result | Evidence / reason |
| --- | --- | --- |
| Scope And Architecture | N/A | No Android product source, Module, dependency, or platform architecture change is present. |
| Resources And Localization | N/A | No Android resources or user-visible product strings changed. |
| Constants And Literal Values | N/A | No Kotlin/Android production constants changed. |
| Kotlin | N/A | No Kotlin production code changed. |
| MVI And UI State | N/A | No Android UI/MVI implementation changed. |
| Flow And Coroutines | N/A | No Flow or Coroutine implementation changed. |
| Visual Layout And Screenshot | N/A | Target Manifest declares `uiChange=false`; no product UI Diff or screenshot evidence applies. |
| Strict/progressive state and Evidence contracts | PASS | Strict state invariants, schema-v2 identity, exact commands, review independence, and revision/commit bindings are enforced and current. |
| Actual Git Diff scope, deletion, rename and mode coverage | PASS | Full integration range and clean history are in scope; both path sides and mode identities are checked. |
| Task claims and Verify Evidence | PASS | Target has no execution DAG; all four declared Harness tasks ran successfully in the detached snapshot. |
| Stale/failed test XML | PASS | Existing negative coverage rejects unchanged, failed, error, zero-test and wrong-class reports; no required class applies to this governance-only Feature. |
| Append-only Evidence | PASS | Prior and new Run/Review pairs remain immutable; the clean history has additions only. |
| Atomic transitions and completion | PASS | CAS, descriptor-relative replace, file/directory fsync, rework commit binding and full canonical path-chain checks pass. |
| Role, FAST and scope-alias protections | PASS | Canonical role display, stable IDs, Profile restrictions and canonical POSIX scopes pass. FULL remains the truthful Profile. |
| Active migration and BLOCKED-UI exception | PASS | All four real migrations and conservative negative cases pass; UI truth is retained and stale Evidence is not fabricated. |
| CI snapshot/mode/history/governance binding | PASS | CI advances through append-only, migrations, transitions, scope and immutable path identities to the expected pre-completion owner Gate. |
| Shell arbitrary-CWD and quoting | PASS | Root resolution and argument-array routing are covered by the passing Control suite. |
| Tests, docs and templates | PASS | Contracts and templates match the implemented schema-v2 Verify, CAS/rework, migration and role behavior. |

## Visual Layout And Screenshot

- Verdict: `N/A`
- Reviewed Scenarios: none; there is no Android/UI Diff.
- Screenshot Evidence Run / Source Commit binding: `N/A`
- Clipping / truncation: `N/A`
- Alignment / spacing: `N/A`
- Overlap / viewport / system bars: `N/A`
- Automatic check correlation: `N/A`

## Residual Limits

- Reviewer independence is a declared, mechanically cross-checked attestation; it does not prove external identity.
- `fcntl.flock` is Unix-specific, consistent with the repository's Bash/Git/Android CI environment.
- Descriptor reconciliation detects observed canonical-path drift and prevents a false success result; it does not claim to remove every infinitely precise hostile race available to an actor with the same filesystem permissions.
- CI must continue to fail at the governance-owner completion Gate until the Coordinator binds this Review, advances to `APPROVED`, and completes the Feature. That expected pre-completion failure is not an implementation finding.

## Required Transition

The Workflow Coordinator may bind this Review Sidecar and transition Revision 2 from `VERIFIED` to `APPROVED`, then execute the Completion Gate. The Reviewer performed no Manifest transition.

## Metadata Sidecar

The same-stem Sidecar is `docs/harness/features/harness-control-plane-closure-v1/evidence/reviews/20260727T-control-review-r2.meta.json`.
