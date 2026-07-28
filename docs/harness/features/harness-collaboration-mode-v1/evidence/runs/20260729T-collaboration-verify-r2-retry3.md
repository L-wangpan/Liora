# Verify Run 20260729T-collaboration-verify-r2-retry3

- Feature: `harness-collaboration-mode-v1`
- Revision: `2`
- Status: `PASSED`
- Source Commit: `54fbce2ea05c22384170583323c2f60ca4de2e22`

## Commands

### Command 1

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-collaboration-mode-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:28.068151Z`
- finishedAt: `2026-07-28T16:28:28.445288Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.meta.json\",\n    \"report\": \"docs/harness/features/harness-collaboration-mode-v1/evidence/runs/20260728T-collaboration-red-r2.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:28.445531Z`
- finishedAt: `2026-07-28T16:28:29.568409Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/usr/local/opt/python@3.14/bin/python3.14", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-collaboration-mode-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:29.568597Z`
- finishedAt: `2026-07-28T16:28:29.678829Z`
- stdout: `"{\"featureId\": \"harness-collaboration-mode-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:29.710604Z`
- finishedAt: `2026-07-28T16:28:30.823990Z`
- stdout: `"{\n  \"collaborationMode\": \"SOLO\"\n}\n{\"manifestsValidated\": 17, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:30.824199Z`
- finishedAt: `2026-07-28T16:28:31.412635Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.397s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:31.412825Z`
- finishedAt: `2026-07-28T16:28:38.139866Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 6.581s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-28T16:28:38.140052Z`
- finishedAt: `2026-07-28T16:29:48.184753Z`
- stdout: `"{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"FAILED\"\n    }\n  ]\n}\n{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"PASSED\"\n    }\n  ]\n}"`
- stderr: `".................................................................................................................................................................................................................................................................\n----------------------------------------------------------------------\nRan 257 tests in 69.670s\n\nOK"`

## Fresh Test Reports

- None
