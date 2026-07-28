# Verify Run 20260729T-collaboration-verify-r2-retry2

- Feature: `harness-collaboration-mode-v1`
- Revision: `2`
- Status: `PASSED`
- Source Commit: `73118fcb4db680e057f7acfe6d322c7768361ebd`

## Commands

### Command 1

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-collaboration-mode-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:19:57.525430Z`
- finishedAt: `2026-07-28T16:19:57.908130Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.meta.json\",\n    \"report\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:19:57.908343Z`
- finishedAt: `2026-07-28T16:19:59.102006Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-collaboration-mode-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:19:59.102330Z`
- finishedAt: `2026-07-28T16:19:59.219429Z`
- stdout: `"{\"featureId\": \"harness-collaboration-mode-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:19:59.249180Z`
- finishedAt: `2026-07-28T16:20:00.083645Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:20:00.083860Z`
- finishedAt: `2026-07-28T16:20:00.572888Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.331s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:20:00.573085Z`
- finishedAt: `2026-07-28T16:20:06.780620Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 6.067s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:20:06.780824Z`
- finishedAt: `2026-07-28T16:21:15.222471Z`
- stdout: `"{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"FAILED\"\n    }\n  ]\n}\n{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"PASSED\"\n    }\n  ]\n}"`
- stderr: `".................................................................................................................................................................................................................................................................\n----------------------------------------------------------------------\nRan 257 tests in 68.086s\n\nOK"`

## Fresh Test Reports

- None
