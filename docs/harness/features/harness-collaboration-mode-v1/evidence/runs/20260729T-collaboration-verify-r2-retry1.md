# Verify Run 20260729T-collaboration-verify-r2-retry1

- Feature: `harness-collaboration-mode-v1`
- Revision: `2`
- Status: `FAILED`
- Source Commit: `023ac70c69e9ef2d74bd91edd87f82fbb5da69a5`

## Commands

### Command 1

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-collaboration-mode-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:17:57.713570Z`
- finishedAt: `2026-07-28T16:17:58.078013Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.meta.json\",\n    \"report\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:17:58.078223Z`
- finishedAt: `2026-07-28T16:17:59.366689Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-collaboration-mode-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:17:59.366875Z`
- finishedAt: `2026-07-28T16:17:59.476860Z`
- stdout: `"{\"featureId\": \"harness-collaboration-mode-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:17:59.505493Z`
- finishedAt: `2026-07-28T16:18:00.319643Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:18:00.320053Z`
- finishedAt: `2026-07-28T16:18:00.797633Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.325s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:18:00.797903Z`
- finishedAt: `2026-07-28T16:18:07.155278Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 6.218s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `1`
- startedAt: `2026-07-28T16:18:07.155459Z`
- finishedAt: `2026-07-28T16:19:15.839861Z`
- stdout: `"{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"FAILED\"\n    }\n  ]\n}\n{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"PASSED\"\n    }\n  ]\n}"`
- stderr: `".......................................................................................................................................................................................................F.........................................................\n======================================================================\nFAIL: test_doctor_entry_point_does_not_report_active_schema_one_as_error (scripts.tests.test_harness_control.LegacyValidationEntryPointTest.test_doctor_entry_point_does_not_report_active_schema_one_as_error)\n----------------------------------------------------------------------\nTraceback (most recent call last):\n  File \"/private/var/folders/5c/nj4b34j12hj25f013r96ww700000gn/T/harness-verify-snapshot-66f0a283/repository/scripts/tests/test_harness_control.py\", line 969, in test_doctor_entry_point_does_not_report_active_schema_one_as_error\n    self.assertEqual(0, result.returncode, result.stderr)\n    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\nAssertionError: 0 != 1 : missing docs/harness/policy.json\n\n\n----------------------------------------------------------------------\nRan 257 tests in 68.328s\n\nFAILED (failures=1)"`

## Fresh Test Reports

- None

## Failure

Harness task failed with exit 1
