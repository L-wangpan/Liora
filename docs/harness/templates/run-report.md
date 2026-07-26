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
