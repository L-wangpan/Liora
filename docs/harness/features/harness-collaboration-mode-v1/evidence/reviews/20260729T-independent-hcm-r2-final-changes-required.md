# Harness Collaboration Mode v1 Revision 2 Final Independent Review

## Identity

- Feature ID: `harness-collaboration-mode-v1`
- Review ID: `20260729T-independent-hcm-r2-final-changes-required`
- Feature Revision: `2`
- Reviewed Commit: `73118fcb4db680e057f7acfe6d322c7768361ebd`
- Planning Artifact: `docs/harness/features/harness-collaboration-mode-v1/plan.md`
- Verify Report: `docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260729T-collaboration-verify-r2-retry2.md`
- Verify Sidecar: `docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260729T-collaboration-verify-r2-retry2.meta.json`
- Review Context Attestation: `independent-review-context-hcm-v1-r2-final` did not participate in the reviewed implementation.

## Verdict

`CHANGES_REQUIRED`

## Findings

### P1 — an existing INTENT Revision still becomes invalid after a repository policy switch

- Rules: `HCM-002`, `HCM-008`; Test ID: `HCM-T007`
- Location: `scripts/harness_control.py:2524-2533`
- Impact: The validator uses `manifest.status == "INTENT"` as a proxy for “new Feature.” An existing contractVersion 2 Feature may legitimately remain at INTENT after it was created and bound to the then-current policy. If the repository later switches mode, ordinary protocol validation rejects that unchanged old Revision because its bound mode differs from the new repository policy. This contradicts the Plan's explicit guarantee that all old active Revisions retain their own bound mode.
- Reproduction: Create a valid Revision 1 contractVersion 2 Feature in INTENT bound to SOLO, then change only repository policy to TEAM. `validate_feature(..., "protocol")` raises `ControlError: new contractVersion 2 Feature collaborationMode must match docs/harness/policy.json` even though the Feature is an existing Revision.
- Minimum fix: Do not infer creation from the current status. Enforce policy equality in a change-aware creation path (including CI new-manifest validation) and on Revision increments, while validating unchanged existing INTENT Revisions against their persisted binding. Add a regression test for an unchanged old INTENT Revision across a SOLO/TEAM policy switch, alongside tests that truly new Features and incremented Revisions must bind the current policy.

## Previous P1 Closure Assessment

1. **`allowSelfReview` bypass:** `PASS`. Review Context reuse is rejected unconditionally, and TEAM implementation-author reuse is rejected unconditionally. The compatibility field no longer bypasses either rule.
2. **Mandatory policy artifact:** `PASS`. Protocol, `validate_all`, doctor, and CI Head validation require the exact policy artifact. Temporary current-contract fixtures now provide it, and the historical pre-policy CI Head is correctly expected to be rejected.
3. **Policy switching and old Revision binding:** `FINDING`. Non-INTENT active Revisions and TEAM-to-SOLO ownership are corrected, but the INTENT case above remains invalidated.

## IMPLEMENTED Retry Binding Assessment

The new `IMPLEMENTED -> IMPLEMENTED` Verify-failure retry edge is mechanically sound for the requested guarantees:

- `FULL`, `LIGHTWEIGHT`, and derived `FAST` transition tables retain the Feature in `IMPLEMENTED`.
- `_validate_implementation_identity_transition` requires both old and new commits and rejects an identical commit, including case-only identity reuse.
- The transition command requires `--implementation-commit`, canonicalizes it, requires a real Git commit descended from `baseCommit`, requires it to equal current HEAD, and revalidates Feature/Task diff scope.
- The self-transition does not create or attach successful Verify Evidence. Advancement still requires a schema v2 Verify Sidecar bound to the new implementation commit.
- Review validation still requires `VERIFIED`; the retry edge cannot transition directly to Review, APPROVED, or DONE.
- The recorded history demonstrates two distinct rebinding commits and a final successful Verify bound to `73118fcb4db680e057f7acfe6d322c7768361ebd`.

No blocking issue was found in this retry edge.

## Verify Evidence Assessment

The successful schema v2 Verify Sidecar is internally consistent:

- revision: `2`;
- source commit: `73118fcb4db680e057f7acfe6d322c7768361ebd`;
- source tree: `94cb14ffcf37ff3f58059ed28158d78c230bd425`, matching the Git object;
- checked scopes: exact Manifest `control.writeScopes` order and content;
- commands: all seven entries exited zero;
- control tests: 257 tests passed;
- UI: `uiChange: false`, so Screenshot Evidence is not applicable.

The passing Verify does not cover the old-INTENT policy-switch scenario, so it does not close the finding.

## Test Gaps

- No regression test keeps an existing contractVersion 2 Feature at INTENT while switching repository collaboration mode.
- The existing old-active-Revision test uses `TEST_READY`, which bypasses the status-specific rejection and therefore misses the defect.

## Checklist Coverage

- Scope And Architecture: `N/A` — no Android product or module implementation changed.
- Resources And Localization: `N/A` — no Android resources changed.
- Constants And Literal Values: `N/A` — no Android/Kotlin implementation changed.
- Kotlin: `N/A` — no Kotlin implementation changed.
- MVI And UI State: `N/A` — no UI state implementation changed.
- Flow And Coroutines: `N/A` — no Flow or coroutine implementation changed.
- Visual Layout And Screenshot: `N/A` — Manifest declares `uiChange: false`; no UI diff exists.
- Harness Governance: `FINDING` — HCM-002/HCM-008 remain violated for an existing INTENT Revision; retry rebinding and Evidence binding otherwise pass.

## Architecture Notes

No approved exception applies.

## Required Transition

`CHANGES_REQUIRED`
