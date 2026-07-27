# Verify Run 20260727T-control-verify

- Feature: `harness-control-plane-closure-v1`
- Revision: `2`
- Status: `PASSED`
- Source Commit: `d73775dc64d72f1bb9c465a82eb5bdad72d04077`

## Commands

### Command 1

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-control-plane-closure-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:57.641430Z`
- finishedAt: `2026-07-27T05:51:57.766777Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.meta.json\",\n    \"report\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:57.767240Z`
- finishedAt: `2026-07-27T05:51:58.095079Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-control-plane-closure-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:58.095307Z`
- finishedAt: `2026-07-27T05:51:58.130417Z`
- stdout: `"{\"featureId\": \"harness-control-plane-closure-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:58.169565Z`
- finishedAt: `2026-07-27T05:51:58.476533Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:58.476761Z`
- finishedAt: `2026-07-27T05:51:58.739385Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.187s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:51:58.739644Z`
- finishedAt: `2026-07-27T05:52:01.189859Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 2.384s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T05:52:01.190069Z`
- finishedAt: `2026-07-27T05:52:18.056402Z`
- stdout: `""`
- stderr: `"..................................................................................................................\n----------------------------------------------------------------------\nRan 114 tests in 16.725s\n\nOK"`

## Fresh Test Reports

- None
