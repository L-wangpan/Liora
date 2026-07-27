# Verify Run 20260727T-control-verify-r3

- Feature: `harness-control-plane-closure-v1`
- Revision: `2`
- Status: `PASSED`
- Source Commit: `242f7320c95e5c05c8443146b2a5c69d0ab76074`

## Commands

### Command 1

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-control-plane-closure-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:22:58.544451Z`
- finishedAt: `2026-07-27T08:22:59.492047Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.meta.json\",\n    \"report\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:22:59.492331Z`
- finishedAt: `2026-07-27T08:23:00.244498Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-control-plane-closure-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:23:00.244732Z`
- finishedAt: `2026-07-27T08:23:00.281540Z`
- stdout: `"{\"featureId\": \"harness-control-plane-closure-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:23:00.325449Z`
- finishedAt: `2026-07-27T08:23:00.661631Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:23:00.661904Z`
- finishedAt: `2026-07-27T08:23:00.939077Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.173s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:23:00.939346Z`
- finishedAt: `2026-07-27T08:23:03.460656Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 2.437s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T08:23:03.460893Z`
- finishedAt: `2026-07-27T08:23:33.679447Z`
- stdout: `""`
- stderr: `"...............................................................................................................................................................\n----------------------------------------------------------------------\nRan 159 tests in 30.026s\n\nOK"`

## Fresh Test Reports

- None
