# <Feature> Run Report

## Identity

- Feature ID：
- Run ID：
- Feature Revision：
- Source Commit：
- Workflow Profile：
- Planning Artifact：
- 开始时间：
- 完成时间：

## Gate

- Gate：RED / VERIFY
- Status：PASSED / FAILED / BLOCKED

## Commands

```bash
scripts/harness.sh verify <feature>
```

## Evidence

- 退出码：
- 实际执行的测试类：
- 测试数量：
- 构建产物：

## Screenshot Evidence

- UI Change：`true / false`
- Screenshot Plan：
- Screenshot Run ID / Source Commit：
- Evidence Metadata：`docs/harness/features/<feature>/evidence/screenshots/<run-id>/evidence.json`
- 历史 schema v1/v2 使用 Manifest 声明的旧路径。
- `screenshot-test` 退出码：
- Scenario Evidence：逐项记录 Profile、PNG 与 UIAutomator XML 路径。
- 非 UI 时说明 N/A，不创建占位截图。

## Failures

无。

## Metadata Sidecar

在同目录创建同 Stem 的 `<run-id>.meta.json`。Manifest
`control.evidence.red|verify` 引用 Sidecar，`artifacts.latestRun` 引用下面 `reportPath`
对应的 Markdown；不得覆盖已有 ID。

```json
{
  "schemaVersion": 1,
  "kind": "run",
  "featureId": "<feature>",
  "revision": 1,
  "gate": "RED | VERIFY",
  "runId": "<run-id>",
  "status": "PASSED | FAILED | BLOCKED",
  "sourceCommit": "<full-40-character-commit>",
  "reportPath": "docs/harness/features/<feature>/evidence/runs/<run-id>.md",
  "commands": [],
  "requiredTestClasses": []
}
```

Verify 生成的每个 `commands` 条目记录 `argv`、`startedAt`、`finishedAt`、`exitCode`、
`stdout` 与 `stderr`；手工 RED Evidence 可以记录实际执行的命令字符串。Sidecar 只能由
Harness Runner 生成。
