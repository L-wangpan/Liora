# Harness Screenshot Verification v1 Feature Spec

## Source

`docs/harness/requests/harness-screenshot-verification-v1.md`

## Rules

### HSV-001 — UI Change Declaration

Schema v2 的 `verification` 可声明 `uiChange` 与 `screenshotPlan`。`uiChange: true` 时必须引用
`docs/harness/screenshot-plans/<feature>.json`；缺省按 `false` 处理以兼容历史 Manifest。

### HSV-002 — Screenshot Plan Contract

Plan 使用 schema v1，绑定 Feature ID，声明 Device Profile 和 Scenario。每个 Scenario 必须引用
一个 Profile、唯一的 PNG/XML 文件名，并至少声明一个自动 Check。
Plan 只描述测试输入与断言，不保存审批结论。

### HSV-003 — Required Responsive Coverage

UI Feature 的全部 Scenario 合计必须使用带 `compact` 标签的 Profile 和带 `large-font` 标签的
Profile，且每个声明的 Profile 至少被一个 Scenario 使用。Profile 记录像素尺寸、density、
font scale、locale 和 coverage tags。`compact` 的逻辑宽度不得超过 600dp，`large-font` 的
font scale 不得低于 1.3。

### HSV-004 — Automatic Validation

1. PNG IHDR 尺寸必须与 Profile 一致。
2. PNG 必须具有完整、CRC 正确且可解压的 IHDR/IDAT/IEND Chunk；解压后的每行长度和
   Filter Byte 必须符合 IHDR 像素布局。本版拒绝交错 PNG，设备截图必须使用 non-interlaced。
3. hierarchy 中所有具有有效 `bounds` 的 Node 必须具有正面积且位于视口内。
4. `withinViewport` 要求指定 resource ID 存在且不越界。
5. `aligned` 按 left/right/top/bottom/centerX/centerY 检查同组元素，偏差不得超过 tolerance。
6. `noOverlap` 要求指定元素两两不产生正面积交集。
7. 缺失、重复或非法 resource ID、证据文件名、路径越界、符号链接和未知 Check 必须失败；
   Plan 自身也必须经过同一安全路径校验。

### HSV-005 — Gate Integration

`scripts/harness.sh screenshot-test <feature>` 执行完整证据校验；`protocol` 只校验 Manifest 与
Plan 结构，允许规划阶段尚未生成截图。`verify` 遇到 required task `screenshot-test` 时必须
传递当前 Feature ID；在读取 Feature 自列 Task 前还必须无条件校验 UI 声明，防止删 Task
绕过 Gate。

### HSV-006 — Visual Review

独立 Review Agent 必须查看所有 Scenario 的截图，并对文本/图标截断、基线与边缘对齐、
非预期重叠、滚动/裁切边界和系统栏遮挡分别给出 PASS/FINDING。自动校验通过不能替代该结论。

### HSV-007 — Evidence Lifecycle

长期证据位于 `docs/harness/screenshots/<feature>/<run-id>/`；目录不得经过符号链接，并包含
绑定 Feature、Run ID、Integration Commit 的 `evidence.json`。Manifest 的 `screenshotRunId`
选择当前证据包；Run Report 建立 Scenario 到截图、hierarchy 和命令结果的索引。不同
Scenario 不得复用同一 PNG/XML，临时采集文件不因 Agent 数量重复归档。

### HSV-008 — Framework Compatibility

当前 XML/View 页面使用设备截图与 UIAutomator hierarchy。Compose 页面可在未来把官方
Preview Screenshot Testing 或其他渲染器接入 Screenshot Plan，但不能降低 HSV-003 至
HSV-007 的 Gate 要求。

## Acceptance Criteria

1. 校验器覆盖成功、缺证据、尺寸错误、越界、未对齐、重叠与结构模式。
2. Scheduler 校验 UI Manifest/Plan 引用，旧 Manifest 不需迁移。
3. Harness 命令、Role Scope、Artifact 规范和三类模板一致。
4. 文档明确自动检查与独立视觉 Review 的责任边界。
