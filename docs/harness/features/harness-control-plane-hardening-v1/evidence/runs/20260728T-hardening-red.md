# RED — Harness Control Plane Hardening v1

- Gate: RED
- Revision: 1
- Source Commit: 3e7aa98fa6a66448524d078d085638e9dfed6d82
- Command: `python3 -m unittest scripts.tests.test_harness_control.ControlPlaneHardeningTest`
- Result: 15 tests, 11 errors — failures are missing behavior (changed_strict_features,
  verify_changed, _validate_review_git_identity, _git_commit_authors, contractVersion 2
  enforcement, chained ci-validate). No environment/dependency errors.
