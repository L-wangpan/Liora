# Harness Screenshot Verification v1 Reverification Run Report

## Identity

- Feature ID：`harness-screenshot-verification-v1`
- Run ID：`20260726T072411Z-reverify`
- Feature Revision：1
- Source Commit：`faa13d31f5619326d9b9468aefdb7eb5b6221050`
- Prior Review：`docs/harness/reviews/harness-screenshot-verification-v1.20260726T-independent.review.md`
- 完成时间：2026-07-26T07:24:11Z

## Gate

- Gate：VERIFY
- Status：PASSED

## Commands And Evidence

```bash
PYTHONDONTWRITEBYTECODE=1 bash scripts/harness.sh verify harness-screenshot-verification-v1
PYTHONDONTWRITEBYTECODE=1 bash scripts/harness.sh scheduler-test
git diff --check
```

- `verify`：退出码 0；Manifest Screenshot Declaration、protocol 与 required tasks 通过。
- `screenshot-validator-test`：15 个测试通过，包含 verify bypass、完整 PNG、证据唯一性、
  Run/Commit binding 和 symlink escape 反例。
- `scheduler-test`：29 个测试通过。
- `git diff --check`：通过。
- Implementation Commit：`faa13d31f5619326d9b9468aefdb7eb5b6221050`。

## Screenshot Evidence

- UI Change：`false`
- N/A：本 Feature 未修改 Android UI；`verify` 对该声明执行了不可绕过的前置校验。

## Findings Resolution

1. P1 verify bypass：已增加前置 declaration validation 与真实 Shell 集成测试。
2. P2 truncated PNG：已检查完整 Chunk、CRC、IDAT 解压与 IEND。
3. P2 reused/stale evidence：已要求唯一文件名和绑定当前 Run/Commit 的 `evidence.json`。
4. P2 symlink escape：已拒绝 Plan、证据目录和证据文件符号链接。

## Failures

无。
