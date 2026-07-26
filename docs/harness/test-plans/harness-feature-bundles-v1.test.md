# Harness Feature Bundles v1 Test Plan

## Source

`docs/harness/specs/harness-feature-bundles-v1.spec.md`

## Test Matrix

| Test ID | Rule | Test |
| --- | --- | --- |
| HFB-T001 | HFB-001, HFB-004 | v1/v2 平铺与 v3 Bundle Manifest 同时被发现。 |
| HFB-T002 | HFB-002 | v3 Plan 路径和必填章节通过，缺失或越界失败。 |
| HFB-T003 | HFB-003 | v3 UI Screenshot Plan/Evidence 只能位于 Bundle evidence 路径。 |
| HFB-T004 | HFB-004 | 重复 Feature ID、目录名不匹配和未知 schema 失败。 |
| HFB-T005 | HFB-005 | `plan-integrator` 仅能写当前 Feature 的 `plan.md`。 |
| HFB-T006 | HFB-006 | v3 三种 Profile 均只要求 `plan`，旧 Profile Artifact Contract 不变。 |
| HFB-T007 | HFB-007 | 通用 Run Template 与 Decision Log 不再要求所有 Feature 四份规划文件。 |
| HFB-T008 | HFB-001, HFB-004 | Shell `schedule/verify/screenshot-test` 能定位 v3 Manifest。 |

## RED Expectation

先添加 schema v3、Bundle Locator、Plan Contract 与 Role Scope 测试。当前实现只接受 schema 2、
只扫描 `features/*.json` 且 Shell 只定位平铺路径，因此测试必须因缺少目标行为失败。

## Verification Commands

```bash
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh protocol
scripts/harness.sh unit
scripts/harness.sh build
```

## Screenshot Verification

- UI Change：`false`
- Screenshot Plan：N/A；本变更不修改 Android UI。

## Not Tested In This Version

1. 不执行历史文件物理迁移或删除测试。
