# Harness Collaboration Mode v1 Revision 2 Independent Review

## Identity

- Feature ID: `harness-collaboration-mode-v1`
- Review ID: `20260729T-independent-hcm-r2-verify-failure`
- Feature Revision: `2`
- Reviewed Commit: `3da391582dd7338eb12e8d5611e670c30979b77a`
- Reviewed Diff: `3da391582dd7338eb12e8d5611e670c30979b77a^..3da391582dd7338eb12e8d5611e670c30979b77a`
- Planning Artifact: `docs/harness/features/harness-collaboration-mode-v1/plan.md`
- Failed Verify Report: `docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-verify-r2.md`
- Failed Verify Sidecar: `docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-verify-r2.meta.json`
- Review Context Attestation: `independent-review-context-hcm-v1-r2` did not participate in the reviewed implementation.

## Verdict

`CHANGES_REQUIRED`

## Findings

### P1 — required `control-test` gate fails after policy validation became mandatory

- Rules: `HCM-001`, `HCM-006`; Test IDs: `HCM-T001`, `HCM-T006`
- Locations: `scripts/tests/test_harness_control.py:880-913`, `scripts/tests/test_harness_control.py:1000-1036`
- Evidence: Verify run `20260728T-collaboration-verify-r2`, command 7, exited `1`. The run records two errors and one failure. At minimum, `test_validate_all_reports_strict_and_legacy_modes` invokes `validate_all` on a temporary repository without the now-required `docs/harness/policy.json`, and `test_real_pre_control_active_migrations_match_owner_lifecycle` expects a historical pre-policy CI Head to validate successfully even though the revised contract requires every CI Head to contain policy.
- Impact: The required Verify gate is red, so Revision 2 cannot advance to `VERIFIED` or Review approval. Treating these failures as implementation regressions would also weaken the intended HCM-001 boundary: temporary current-contract repositories need policy, while immutable historical Heads that predate policy must be rejected when used as a current CI Head.
- Minimum fix:
  1. Add a valid `docs/harness/policy.json` fixture to the temporary repository used by `test_validate_all_reports_strict_and_legacy_modes` and any equivalent current-contract fixture.
  2. Change the historical pre-policy CI Head test to expect `ControlError` for the missing policy. Do not add policy to, rewrite, or otherwise fabricate the historical Git object.
  3. Rerun the formal Harness Verify and record a new append-only schema v2 Verify Evidence bound to the resulting implementation commit.

## Implementation Assessment

The reviewed diff addresses the Revision 1 semantic findings in the intended direction:

- repository protocol, doctor, and CI Head policy validation are mandatory;
- `allowSelfReview` no longer bypasses Review Context isolation or TEAM author isolation;
- existing active Revisions retain their bound collaboration mode;
- new Features and incremented Revisions bind the applicable policy;
- TEAM-to-SOLO downgrade requires a completed TEAM-bound governance owner.

These implementation changes are not approved because their declared required test gate fails.

## Test Gaps

- Temporary repository fixtures are not consistently initialized with the mandatory policy artifact.
- Historical pre-policy CI coverage still asserts the superseded success behavior instead of the new required rejection.
- A fresh formal Verify is required after the fixture and expectation corrections; local or partial test success is insufficient.

## Checklist Coverage

- Scope And Architecture: `N/A` — no Android product or module implementation changed.
- Resources And Localization: `N/A` — no Android resources changed.
- Constants And Literal Values: `N/A` — no Android/Kotlin implementation changed.
- Kotlin: `N/A` — no Kotlin implementation changed.
- MVI And UI State: `N/A` — no UI state implementation changed.
- Flow And Coroutines: `N/A` — no Flow or coroutine implementation changed.
- Visual Layout And Screenshot: `N/A` — Manifest declares `uiChange: false`; no UI diff exists.
- Harness Governance: `FINDING` — the required Verify gate fails because policy-aware test fixtures and historical expectations are inconsistent with Revision 2's contract.

## Verify Evidence Assessment

The failed schema v2 Verify Sidecar binds Feature revision `2`, source commit `3da391582dd7338eb12e8d5611e670c30979b77a`, source tree `32ed97a7e594a720e7054329cf348299a3d0ba2b`, and the Manifest's declared scopes. Commands 1–6 passed; command 7 (`scripts/harness.sh control-test`) failed. The Evidence is internally sufficient to establish a failed gate and is intentionally not referenced as successful Verify Evidence by the `IMPLEMENTED` Manifest.

## Architecture Notes

No approved exception applies.

## Required Transition

Remain at `IMPLEMENTED` until a corrected implementation commit receives a passing formal Verify. Review verdict: `CHANGES_REQUIRED`.
