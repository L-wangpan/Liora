# Harness Screenshot Verification v1 Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
在 Harness 流程的测试环节加入截图验证，避免 UI 元素截断、布局未对齐、重叠和系统栏遮挡。
```

#### Scenario

现有 Run Report 可以附带真机截图，但缺少统一场景、设备规格、自动边界断言和独立视觉结论。
截图是否存在、是否覆盖小屏与大字体，以及控件是否越界或错位，都依赖执行者临时判断，不能稳定
阻止 UI 回归进入 Completion Gate。

#### MVP Scope

1. UI 变更在 Feature Manifest 中显式声明，并引用 Screenshot Plan。
2. Test Design Gate 强制覆盖紧凑屏和大字体场景。
3. Harness 校验 PNG 尺寸、UIAutomator hierarchy、视口边界、对齐组和重叠组。
4. `screenshot-test` 成为可被 `verify` 调度的标准 Harness Task。
5. Verification Run Report 保存截图证据索引；独立 Review 检查截断、错位、重叠和系统栏遮挡。
6. 非 UI 变更显式声明 `uiChange: false`，不制造截图文件。

#### Non-Goals

1. 本版不引入仅适用于 Compose 的 Preview Screenshot Testing。
2. 不自动操作业务流程或替代 UI 自动化用例负责的页面导航。
3. 不把所有临时截图长期保存；只保存 Screenshot Plan 要求的 Gate 证据。
4. 不用像素完全一致替代人工视觉判断。

#### Success Criteria

1. 缺截图、缺 hierarchy、尺寸不符、控件越界、未对齐或禁止重叠时，Gate 失败并给出场景定位。
2. UI Feature 缺 Screenshot Plan，或未覆盖紧凑屏与大字体时，protocol/verify 失败。
3. 非 UI Feature 和历史 Manifest 保持兼容。
4. Test Plan、Run Report 与 Review Report 模板都包含截图验证信息。
5. 校验器单元测试、Harness protocol 和独立 Review 通过。

#### Assumptions

1. 截图由设备测试、UIAutomator、ADB 或人工导航后采集，Harness 只校验声明的证据。
2. UIAutomator hierarchy 的 `bounds` 是自动边界和对齐检查的稳定输入。
3. 视觉质量仍需独立 Reviewer 查看图片，机器检查不能判断所有排版观感。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `DONE`，当前 Role 为 `workflow-coordinator`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Source

`docs/harness/features/harness-screenshot-verification-v1/plan.md`

#### Rules

##### HSV-001 — UI Change Declaration

Schema v2 的 `verification` 可声明 `uiChange` 与 `screenshotPlan`。`uiChange: true` 时必须引用
`docs/harness/screenshot-plans/<feature>.json`；缺省按 `false` 处理以兼容历史 Manifest。

##### HSV-002 — Screenshot Plan Contract

Plan 使用 schema v1，绑定 Feature ID，声明 Device Profile 和 Scenario。每个 Scenario 必须引用
一个 Profile、唯一的 PNG/XML 文件名，并至少声明一个自动 Check。
Plan 只描述测试输入与断言，不保存审批结论。

##### HSV-003 — Required Responsive Coverage

UI Feature 的全部 Scenario 合计必须使用带 `compact` 标签的 Profile 和带 `large-font` 标签的
Profile，且每个声明的 Profile 至少被一个 Scenario 使用。Profile 记录像素尺寸、density、
font scale、locale 和 coverage tags。`compact` 的逻辑宽度不得超过 600dp，`large-font` 的
font scale 不得低于 1.3。

##### HSV-004 — Automatic Validation

1. PNG IHDR 尺寸必须与 Profile 一致。
2. PNG 必须具有完整、CRC 正确且可解压的 IHDR/IDAT/IEND Chunk；解压后的每行长度和
   Filter Byte 必须符合 IHDR 像素布局。本版拒绝交错 PNG，设备截图必须使用 non-interlaced。
3. hierarchy 中所有具有有效 `bounds` 的 Node 必须具有正面积且位于视口内。
4. `withinViewport` 要求指定 resource ID 存在且不越界。
5. `aligned` 按 left/right/top/bottom/centerX/centerY 检查同组元素，偏差不得超过 tolerance。
6. `noOverlap` 要求指定元素两两不产生正面积交集。
7. 缺失、重复或非法 resource ID、证据文件名、路径越界、符号链接和未知 Check 必须失败；
   Plan 自身也必须经过同一安全路径校验。

##### HSV-005 — Gate Integration

`scripts/harness.sh screenshot-test <feature>` 执行完整证据校验；`protocol` 只校验 Manifest 与
Plan 结构，允许规划阶段尚未生成截图。`verify` 遇到 required task `screenshot-test` 时必须
传递当前 Feature ID；在读取 Feature 自列 Task 前还必须无条件校验 UI 声明，防止删 Task
绕过 Gate。

##### HSV-006 — Visual Review

独立 Review Agent 必须查看所有 Scenario 的截图，并对文本/图标截断、基线与边缘对齐、
非预期重叠、滚动/裁切边界和系统栏遮挡分别给出 PASS/FINDING。自动校验通过不能替代该结论。

##### HSV-007 — Evidence Lifecycle

长期证据位于 `docs/harness/screenshots/<feature>/<run-id>/`；目录不得经过符号链接，并包含
绑定 Feature、Run ID、Integration Commit 的 `evidence.json`。Manifest 的 `screenshotRunId`
选择当前证据包；Run Report 建立 Scenario 到截图、hierarchy 和命令结果的索引。不同
Scenario 不得复用同一 PNG/XML，临时采集文件不因 Agent 数量重复归档。

##### HSV-008 — Framework Compatibility

当前 XML/View 页面使用设备截图与 UIAutomator hierarchy。Compose 页面可在未来把官方
Preview Screenshot Testing 或其他渲染器接入 Screenshot Plan，但不能降低 HSV-003 至
HSV-007 的 Gate 要求。

#### Acceptance Criteria

1. 校验器覆盖成功、缺证据、尺寸错误、越界、未对齐、重叠与结构模式。
2. Scheduler 校验 UI Manifest/Plan 引用，旧 Manifest 不需迁移。
3. Harness 命令、Role Scope、Artifact 规范和三类模板一致。
4. 文档明确自动检查与独立视觉 Review 的责任边界。

## Architecture And Design

### Migrated Architecture Note

#### Decision

使用“设备证据 + 标准库校验器 + 独立视觉 Review”的两层模型：PNG 提供实际渲染结果，
UIAutomator XML 提供可机械判断的边界与对齐数据，Reviewer 负责机器无法可靠识别的视觉质量。

#### Why

Liora 当前 UI 主要是 XML/View；Compose Preview Screenshot Testing 不能覆盖这些页面。
直接引入第三方渲染框架还会增加 Gradle Plugin、基线维护和渲染差异成本。标准证据格式能立即
覆盖真机布局，并为以后按模块接入渲染器保留统一 Gate。

参考：

- [Android Screenshot Testing](https://developer.android.com/training/testing/ui-tests/screenshot)
- [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator)
- [Compose Preview Screenshot Testing](https://developer.android.com/studio/preview/compose-screenshot-testing)
- [Roborazzi](https://github.com/takahirom/roborazzi)

#### Components

1. Feature Manifest：声明是否触达 UI 与 Screenshot Plan 路径。
2. Screenshot Plan：声明 Profile、Scenario、唯一证据文件名与几何断言。
3. Evidence Bundle：以 `evidence.json` 把无符号链接的 Run 目录绑定到 Integration Commit。
4. `screenshot_validator.py`：无第三方依赖地校验结构、完整 PNG 和 hierarchy bounds。
5. Harness Runner：执行 `screenshot-test` 并把结果归档到一份 Run Report。
6. Review Agent：查看实际图片并记录 Visual Layout 结论。

#### Trade-offs

1. hierarchy 几何检查能稳定发现越界、错位和重叠，但无法判断颜色、字形和视觉层级。
2. 人工视觉 Review 能补足语义判断，但不可完全机械复现，因此必须绑定截图与 Commit。
3. 本版不做像素基线 Diff，避免动画、字体栅格化和系统版本差异产生大量伪失败。

#### Exit Strategy

当某 UI 模块具备稳定的离屏渲染环境时，可增加 renderer/baseline adapter；Screenshot Plan 和
Review Gate 保持不变，迁移无需改写 Feature 工作流。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

`docs/harness/features/harness-screenshot-verification-v1/plan.md`

Required Harness Tasks：

```text
protocol
screenshot-validator-test
```

#### Test Matrix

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
| HSV-T011 | HSV-004 | 截断、CRC 错误或不可解压 PNG 失败 |
| HSV-T012 | HSV-007 | Scenario 重复使用证据文件名失败 |
| HSV-T013 | HSV-007 | Evidence Metadata 与当前 Run/Commit 不一致失败 |
| HSV-T014 | HSV-007 | Plan、证据目录或证据文件经过符号链接失败 |
| HSV-T015 | HSV-005 | UI Feature 删除 Screenshot Task/Plan 时 `verify` 仍强制失败 |
| HSV-T016 | HSV-004 | PNG 解压数据缺少完整扫描线或 Filter Byte 非法时失败 |
| HSV-T017 | HSV-004/007 | 独立 `validate-plan` 入口拒绝符号链接 Plan |

#### RED Expectation

实现前 `python3 -m unittest scripts.tests.test_screenshot_validator` 失败，因为 Screenshot
Validator 尚不存在；失败原因是缺少目标能力。

#### Screenshot Verification

本 Feature 只修改 Harness 治理与脚本，不修改 Android UI：`uiChange: false`，截图验证 N/A。

#### Not Tested In This Version

1. 自动导航每个业务页面。
2. 像素级基线 Diff。
3. Compose Preview Screenshot Testing Adapter。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
