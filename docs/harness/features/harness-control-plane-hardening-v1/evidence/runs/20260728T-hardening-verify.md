# Verify Run 20260728T-hardening-verify

- Feature: `harness-control-plane-hardening-v1`
- Revision: `1`
- Status: `PASSED`
- Source Commit: `5aa7fb1290049f3ae5d1b0bc9053a33c14aef91b`

## Commands

### Command 1

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/harness_control.py", "validate-feature", "docs/harness/features/harness-control-plane-hardening-v1/manifest.json", "--phase", "verify"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:20.220228Z`
- finishedAt: `2026-07-27T17:06:20.424458Z`
- stdout: `"[\n  {\n    \"kind\": \"run\",\n    \"path\": \"docs/harness/features/harness-control-plane-hardening-v1/evidence/runs/20260728T-hardening-red.meta.json\",\n    \"report\": \"docs/harness/features/harness-control-plane-hardening-v1/evidence/runs/20260728T-hardening-red.md\"\n  }\n]"`
- stderr: `""`

### Command 2

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:20.424594Z`
- finishedAt: `2026-07-27T17:06:21.102236Z`
- stdout: `"{\"manifestsValidated\": 16, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 3

- argv: `["/Applications/Xcode.app/Contents/Developer/usr/bin/python3", "scripts/screenshot_validator.py", "validate-manifest", "docs/harness/features/harness-control-plane-hardening-v1/manifest.json"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:21.102371Z`
- finishedAt: `2026-07-27T17:06:21.132994Z`
- stdout: `"{\"featureId\": \"harness-control-plane-hardening-v1\", \"uiChange\": false}"`
- stderr: `""`

### Command 4

- argv: `["scripts/harness.sh", "protocol"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:21.174344Z`
- finishedAt: `2026-07-27T17:06:21.522263Z`
- stdout: `"{\"manifestsValidated\": 16, \"uiFeaturesValidated\": 3}\nHarness protocol checks passed."`
- stderr: `""`

### Command 5

- argv: `["scripts/harness.sh", "scheduler-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:21.522427Z`
- finishedAt: `2026-07-27T17:06:21.802266Z`
- stdout: `""`
- stderr: `".......................................\n----------------------------------------------------------------------\nRan 39 tests in 0.180s\n\nOK"`

### Command 6

- argv: `["scripts/harness.sh", "screenshot-validator-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:21.802403Z`
- finishedAt: `2026-07-27T17:06:24.724028Z`
- stdout: `""`
- stderr: `"........................\n----------------------------------------------------------------------\nRan 24 tests in 2.840s\n\nOK"`

### Command 7

- argv: `["scripts/harness.sh", "control-test"]`
- exitCode: `0`
- startedAt: `2026-07-27T17:06:24.724216Z`
- finishedAt: `2026-07-27T17:07:29.165661Z`
- stdout: `"{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"FAILED\"\n    }\n  ]\n}\n{\n  \"features\": [\n    {\n      \"featureId\": \"impl-v1\",\n      \"status\": \"PASSED\"\n    }\n  ]\n}"`
- stderr: `"............................................................................................................................................................................................................................................\n----------------------------------------------------------------------\nRan 236 tests in 64.248s\n\nOK"`

## Fresh Test Reports

- None
