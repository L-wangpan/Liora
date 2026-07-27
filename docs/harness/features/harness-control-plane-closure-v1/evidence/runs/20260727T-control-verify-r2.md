# Verify Run 20260727T-control-verify-r2

- Feature: `harness-control-plane-closure-v1`
- Revision: `2`
- Status: `PASSED`
- Source Commit: `f45eaaad2e0baed272f08a33aeb404e3030c0bfa`

## Commands

### Command 1

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-control-plane-closure-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:40.551774Z`
- finishedAt: `2026-07-27T07:54:41.401741Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.meta.json\",\n    \"report\": \"docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:41.402034Z`
- finishedAt: `2026-07-27T07:54:42.490501Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-control-plane-closure-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:42.490892Z`
- finishedAt: `2026-07-27T07:54:42.528930Z`
- stdout: `"{\"featureId\": \"harness-control-plane-closure-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:42.581073Z`
- finishedAt: `2026-07-27T07:54:42.975109Z`
- stdout: `"{\"manifestsValidated\": 15, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:42.975542Z`
- finishedAt: `2026-07-27T07:54:43.284276Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.161s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:43.284508Z`
- finishedAt: `2026-07-27T07:54:45.877593Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 2.510s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T07:54:45.877810Z`
- finishedAt: `2026-07-27T07:55:15.907904Z`
- stdout: `""`
- stderr: `"...............................................................................................................................................................\n----------------------------------------------------------------------\nRan 159 tests in 29.839s\n\nOK"`

## Fresh Test Reports

- None
