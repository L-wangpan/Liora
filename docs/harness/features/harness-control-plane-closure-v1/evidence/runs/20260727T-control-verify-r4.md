# Verify Run 20260727T-control-verify-r4

- Feature: `harness-control-plane-closure-v1`
- Revision: `3`
- Status: `PASSED`
- Source Commit: `eb30ad729cf80b286ea7eb7ff22350ec3fc5ec52`

## Commands

### Command 1

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-control-plane-closure-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:27.585660Z`
- finishedAt: `2026-07-27T11:06:28.084118Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-integrity-red-r3.meta.json\",\n    \"report\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-integrity-red-r3.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:28.084349Z`
- finishedAt: `2026-07-27T11:06:29.278631Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-control-plane-closure-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:29.278955Z`
- finishedAt: `2026-07-27T11:06:29.318201Z`
- stdout: `"{\"featureId\": \"harness-control-plane-closure-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:29.368908Z`
- finishedAt: `2026-07-27T11:06:29.765778Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:29.766072Z`
- finishedAt: `2026-07-27T11:06:30.084702Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.198s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:30.084952Z`
- finishedAt: `2026-07-27T11:06:33.045745Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 2.883s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T11:06:33.045962Z`
- finishedAt: `2026-07-27T11:07:26.833054Z`
- stdout: `""`
- stderr: `"...........................................................................................................................................................................................................................\n----------------------------------------------------------------------\nRan 219 tests in 53.572s\n\nOK"`

## Fresh Test Reports

- None
