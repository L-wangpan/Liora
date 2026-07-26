# <Feature> Run Report

## Identity

- Feature ID：
- Run ID：
- Feature Revision：
- Source Commit：
- Feature Spec：
- Test Plan：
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
- Evidence Metadata：`docs/harness/screenshots/<feature>/<run-id>/evidence.json`
- `screenshot-test` 退出码：
- Scenario Evidence：逐项记录 Profile、PNG 与 UIAutomator XML 路径。
- 非 UI 时说明 N/A，不创建占位截图。

## Failures

无。
