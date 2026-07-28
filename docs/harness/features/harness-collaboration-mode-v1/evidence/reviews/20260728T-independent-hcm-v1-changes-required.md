# Harness Collaboration Mode v1 Independent Review

## Identity

- Feature ID: `harness-collaboration-mode-v1`
- Review ID: `20260728T-independent-hcm-v1-changes-required`
- Feature Revision: `1`
- Reviewed Commit: `78fbe6e2ed61f97b541024c5dabda8797e4b17a3`
- Diff Range: `e80ca542fec4f3ef085fcbf2e0138dbe1db81f58..78fbe6e2ed61f97b541024c5dabda8797e4b17a3`
- Planning Artifact: `docs/harness/features/harness-collaboration-mode-v1/plan.md`
- Run Report: `docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-verify.md`
- Review Context Attestation: `independent-review-context-hcm-v1` did not participate in the reviewed implementation.

## Verdict

`CHANGES_REQUIRED`

## Findings

### P1 — `allowSelfReview` bypasses both mandatory Context isolation and TEAM author isolation

- Rules: `HCM-003`, `HCM-004`, `HCM-005`
- Location: `scripts/harness_control.py:2470-2481`
- Impact: Both rejection branches are conditional on `allowSelfReview is None`. A contractVersion 2 TEAM Feature can therefore declare `allowSelfReview`, use a Review Context that appears in `implementationContexts`, and have the same Git author implement and review. This defeats the central independent-review guarantees. It also conflicts with the Plan's explicit requirements that Review Context must never participate in implementation and that TEAM reviewer authors must not be implementation authors.
- Reproduction: Calling `_validate_review_git_identity` with TEAM mode, identical implementation/review author, identical implementation/review Context, and a non-empty `allowSelfReview.reason` returns successfully.
- Minimum fix: Never exempt Context independence. Enforce the Plan's TEAM author-independence rule without `allowSelfReview`, or revise the Feature semantics through a new planning Revision before retaining any narrower exception. Add end-to-end tests for `allowSelfReview` in SOLO and TEAM with both same-author and same-Context combinations.

### P1 — the repository-wide policy can be absent while protocol and CI validation accept the repository

- Rule: `HCM-001`; Test ID: `HCM-T001`
- Locations: `scripts/harness_control.py:1038-1040`, `scripts/harness_control.py:3670-3679`, `scripts/harness_control.py:4363-4365`
- Impact: `validate_all`, `validate_ci_range`, and doctor load the policy only when it already exists. With no active contractVersion 2 Feature, deleting or omitting `docs/harness/policy.json` leaves no mandatory policy source and still passes the principal repository gates.
- Reproduction: In an archive of the reviewed commit, moving `docs/harness/policy.json` out of the repository and running `scripts/harness.sh protocol` reported `manifestsValidated: 17` and passed.
- Minimum fix: Require and validate `docs/harness/policy.json` unconditionally at repository protocol, doctor, and CI-head entry points. Add integration tests that exercise those public entry points with the file missing, including a repository containing only contractVersion 1 Features.

### P1 — policy switching violates old-Revision binding and cannot enforce TEAM review for a downgrade

- Rules: `HCM-007`, `HCM-008`; Test ID: `HCM-T007`
- Locations: `scripts/harness_control.py:2509-2518`, `scripts/harness_control.py:3661-3679`
- Impact: Every non-DONE contractVersion 2 Manifest is forced to equal the repository's current policy, so changing SOLO to TEAM invalidates all still-active older Revisions bound to SOLO. Conversely, TEAM to SOLO validation only sees the new policy value; a switching Feature must bind SOLO to remain valid and its Review is consequently evaluated under SOLO, not under the required pre-change TEAM rules. CI validates only the head policy shape and does not model the old-to-new mode transition or its downgrade review requirement.
- Minimum fix: Preserve each existing Revision's bound mode and apply the current repository mode only when a contractVersion 2 Feature is created or its Revision increases. Add explicit Base-to-Head policy-transition validation that requires a FULL governance owner and evaluates TEAM-to-SOLO approval under the previous TEAM policy. Cover active old Revisions, SOLO-to-TEAM, and TEAM-to-SOLO histories with real multi-commit CI tests.

## Test Gaps

- No public-entry-point test proves a missing policy fails `protocol`, `doctor`, and `ci-validate`.
- No test combines `allowSelfReview` with same implementation/review Context or a TEAM implementation author.
- No multi-commit CI test covers policy upgrades, policy downgrades, old active Revisions, or the policy in force for downgrade Review.
- Existing identity tests mock Git helpers and do not exercise append-only schema v2 Review Sidecars through a real transition history.

## Checklist Coverage

- Scope And Architecture: `N/A` — no Android product or module implementation changed.
- Resources And Localization: `N/A` — no Android resources changed.
- Constants And Literal Values: `N/A` — no Android/Kotlin implementation changed.
- Kotlin: `N/A` — no Kotlin implementation changed.
- MVI And UI State: `N/A` — no UI state implementation changed.
- Flow And Coroutines: `N/A` — no Flow or coroutine implementation changed.
- Visual Layout And Screenshot: `N/A` — Manifest declares `uiChange: false`; no UI diff exists.
- Harness Governance: `FINDING` — three P1 contract and CI enforcement defects are listed above.

## Verify Evidence Assessment

The schema v2 Verify Sidecar binds revision `1`, source commit `78fbe6e2ed61f97b541024c5dabda8797e4b17a3`, source tree `894c0bea9735430358395df3b96159bad8068654`, and the declared scopes. Its recorded commands all exited zero, including 253 control tests. The findings above are semantic and test-coverage gaps not exercised by those passing commands.

## Architecture Notes

No approved exception applies.

## Required Transition

`CHANGES_REQUIRED`
