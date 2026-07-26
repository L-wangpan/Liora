# Harness Screenshot Verification v1 Feature Spec

## Source

`docs/harness/requests/harness-screenshot-verification-v1.md`

## Rules

### HSV-001 — UI Change Declaration

Schema v2 的 `verification` 可声明 `uiChange` 与 `screenshotPlan`。`uiChange: true` 时必须引用
`docs/harness/screenshot-plans/<feature>.json`；缺省按 `false` 处理以兼容历史 Manifest。

### HSV-002 — Screenshot Plan Contract

Plan 使用 schema v1，绑定 Feature ID，声明 Device Profile 和 Scenario。每个 Scenario 必须引用
一个 Profile、一张 PNG、一个 UIAutomator XML hierarchy，并至少声明一个自动 Check。
Plan 只描述测试输入与断言，不保存审批结论。

### HSV-003 — Required Responsive Coverage

UI Feature 的全部 Scenario 合计必须使用带 `compact` 标签的 Profile 和带 `large-font` 标签的
Profile，且每个声明的 Profile 至少被一个 Scenario 使用。Profile 记录像素尺寸、density、
font scale、locale 和 coverage tags。

### HSV-004 — Automatic Validation

1. PNG IHDR 尺寸必须与 Profile 一致。
2. hierarchy 中所有具有有效 `bounds` 的 Node 必须具有正面积且位于视口内。
3. `withinViewport` 要求指定 resource ID 存在且不越界。
4. `aligned` 按 left/right/top/bottom/centerX/centerY 检查同组元素，偏差不得超过 tolerance。
5. `noOverlap` 要求指定元素两两不产生正面积交集。
6. 缺失、重复或非法 resource ID、路径越界和未知 Check 必须失败。

### HSV-005 — Gate Integration

`scripts/harness.sh screenshot-test <feature>` 执行完整证据校验；`protocol` 只校验 Manifest 与
Plan 结构，允许规划阶段尚未生成截图。`verify` 遇到 required task `screenshot-test` 时必须
传递当前 Feature ID。

### HSV-006 — Visual Review

独立 Review Agent 必须查看所有 Scenario 的截图，并对文本/图标截断、基线与边缘对齐、
非预期重叠、滚动/裁切边界和系统栏遮挡分别给出 PASS/FINDING。自动校验通过不能替代该结论。

### HSV-007 — Evidence Lifecycle

长期证据位于 `docs/harness/screenshots/<feature>/<run-id>/`；Run Report 建立 Scenario 到截图、
hierarchy 和命令结果的索引。临时采集文件不因 Agent 数量重复归档。

### HSV-008 — Framework Compatibility

当前 XML/View 页面使用设备截图与 UIAutomator hierarchy。Compose 页面可在未来把官方
Preview Screenshot Testing 或其他渲染器接入 Screenshot Plan，但不能降低 HSV-003 至
HSV-007 的 Gate 要求。

## Acceptance Criteria

1. 校验器覆盖成功、缺证据、尺寸错误、越界、未对齐、重叠与结构模式。
2. Scheduler 校验 UI Manifest/Plan 引用，旧 Manifest 不需迁移。
3. Harness 命令、Role Scope、Artifact 规范和三类模板一致。
4. 文档明确自动检查与独立视觉 Review 的责任边界。
