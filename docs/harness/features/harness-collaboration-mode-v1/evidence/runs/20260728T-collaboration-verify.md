# Verify Run 20260728T-collaboration-verify

- Feature: `harness-collaboration-mode-v1`
- Revision: `1`
- Status: `PASSED`
- Source Commit: `78fbe6e2ed61f97b541024c5dabda8797e4b17a3`

## Commands

### Command 1

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-collaboration-mode-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:54.091508Z`
- finishedAt: `2026-07-28T15:26:54.464606Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red.meta.json\",\n    \"report\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:54.464906Z`
- finishedAt: `2026-07-28T15:26:55.516092Z`
- stdout: `"{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-collaboration-mode-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:55.516310Z`
- finishedAt: `2026-07-28T15:26:55.630862Z`
- stdout: `"{\"featureId\": \"harness-collaboration-mode-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:55.661749Z`
- finishedAt: `2026-07-28T15:26:56.331090Z`
- stdout: `"{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:56.331286Z`
- finishedAt: `2026-07-28T15:26:56.818952Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.330s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:26:56.819325Z`
- finishedAt: `2026-07-28T15:27:02.794698Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 5.832s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T15:27:02.794922Z`
- finishedAt: `2026-07-28T15:28:10.874141Z`
- stdout: `"{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"FAILED\"\n    }\n  ]\n}\n{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"PASSED\"\n    }\n  ]\n}"`
- stderr: `".............................................................................................................................................................................................................................................................\n----------------------------------------------------------------------\nRan 253 tests in 67.739s\n\nOK"`

## Fresh Test Reports

- None
