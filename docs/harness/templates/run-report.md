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
  "schemaVersion": 2,
  "kind": "run",
  "featureId": "<feature>",
  "revision": 1,
  "gate": "VERIFY",
  "runId": "<run-id>",
  "status": "PASSED | FAILED | BLOCKED",
  "sourceCommit": "<full-40-character-commit>",
  "reportPath": "docs/harness/features/<feature>/evidence/runs/<run-id>.md",
  "commands": [
    {
      "argv": ["scripts/harness.sh", "protocol"],
      "startedAt": "<ISO-8601-with-timezone>",
      "finishedAt": "<ISO-8601-with-timezone>",
      "exitCode": 0,
      "stdout": "<captured-output>",
      "stderr": "<captured-output>"
    }
  ],
  "executionTree": {
    "sourceCommit": "<full-40-character-commit>",
    "sourceTree": "<full-40-character-tree>",
    "checkedScopes": ["<declared-write-scope>"]
  },
  "requiredTestClasses": []
}
```

新 Verify 固定使用 schema v2。每个 `commands` 条目只允许示例中的六个字段；PASSED 时
所有退出码必须为零。`executionTree` 绑定执行前已对账的 Commit Tree 与 Scope。手工 RED
Evidence 可以继续使用 schema v1、删除 `executionTree` 并记录实际命令字符串。Verify 命令
在该 Commit 的隔离 detached snapshot 中执行，且 `finishedAt` 不得早于 `startedAt`。Sidecar
只能由 Harness Runner 生成。
