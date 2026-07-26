# Harness Feature Bundles v1 RED Run Report

## Identity

- Feature ID：`harness-feature-bundles-v1`
- Run ID：`20260726T-red`
- Feature Revision：1
- Source Commit：`b3949a4`（规划基线；测试变更尚未提交）
- Feature Spec：`docs/harness/specs/harness-feature-bundles-v1.spec.md`
- Test Plan：`docs/harness/test-plans/harness-feature-bundles-v1.test.md`

## Gate

- Gate：RED
- Status：PASSED

## Commands

```bash
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
```

## Evidence

- Scheduler：33 tests，4 errors；仅因缺少 `find_manifest_path`、schema v3 支持、单 Plan
  Artifact Contract 和 `plan-integrator` Role。
- Screenshot Validator：18 tests，1 failure；仅因当前实现仍强制旧
  `docs/harness/screenshot-plans/<feature>.json` 路径，不接受 Bundle 路径。
- 原有 Scheduler 29 项和 Screenshot Validator 17 项测试继续通过，失败不是环境、编译或
  依赖问题。

## Screenshot Evidence

- UI Change：`false`
- N/A。

## Failures

预期缺失行为与 HFB-T001 至 HFB-T006、HFB-T008 一致，可以进入实现。
