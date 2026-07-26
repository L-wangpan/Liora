# Harness Screenshot Verification v1 Test Plan

## Source

`docs/harness/specs/harness-screenshot-verification-v1.spec.md`

Required Harness Tasks：

```text
protocol
screenshot-validator-test
```

## Test Matrix

| Test ID | Spec Rule | 场景 |
| --- | --- | --- |
| HSV-T001 | HSV-002/003 | 合法 compact + large-font Plan 通过 |
| HSV-T002 | HSV-004 | PNG 尺寸不符失败 |
| HSV-T003 | HSV-004 | hierarchy Node 越界失败 |
| HSV-T004 | HSV-004 | aligned 超过 tolerance 失败 |
| HSV-T005 | HSV-004 | noOverlap 出现正面积交集失败 |
| HSV-T006 | HSV-002/005 | structure-only 不要求证据文件存在 |
| HSV-T007 | HSV-001 | UI Manifest 缺 Plan 或类型非法失败 |
| HSV-T008 | HSV-001 | 非 UI 与历史 Manifest 保持兼容 |
| HSV-T009 | HSV-005 | verify 可调度 `screenshot-test <feature>` |
| HSV-T010 | HSV-006/007 | 模板和 Review Checklist 要求截图索引及视觉结论 |

## RED Expectation

实现前 `python3 -m unittest scripts.tests.test_screenshot_validator` 失败，因为 Screenshot
Validator 尚不存在；失败原因是缺少目标能力。

## Screenshot Verification

本 Feature 只修改 Harness 治理与脚本，不修改 Android UI：`uiChange: false`，截图验证 N/A。

## Not Tested In This Version

1. 自动导航每个业务页面。
2. 像素级基线 Diff。
3. Compose Preview Screenshot Testing Adapter。
