# Contracts

门禁契约定义输入、允许写入、证据和退出条件。所有 Agent 都必须先阅读
`HARNESS.md` 和目标功能清单。

## Universal Contract

1. 不依赖聊天上下文作为唯一交接方式。
2. 只修改当前角色允许写入的文件。
3. 假设、失败和未解决问题必须进入工程产物。
4. 不覆盖历史运行报告和审查报告；每次执行使用新的 ID。
5. 不修改上游产物来掩盖下游失败。
6. 内容作者不能审批自己的产物。
7. Android 实现遵守 `docs/harness/architecture/android-architecture.md`。

## Request Gate

输入：Human Intent、`docs/product-positioning.md`

输出：Product Request

退出条件：用户场景、MVP、非目标、假设和可验证成功标准完整。

## Specification Gate

输入：Feature Manifest 指向的 Product Request

输出：Feature Spec；必要时输出 Architecture Note

退出条件：

1. 每条业务规则有稳定 ID。
2. 领域模型、边界条件和 Android 接入点明确。
3. `minSdk`、日期时间、存储等平台约束已经检查。
4. Module 所属 Layer、允许依赖和跨模块 Contract 已明确。
5. UI Feature 的 MVI、Flow 和 Coroutine 边界已明确。
6. 未决问题不会阻塞下一阶段。

## Standards Gate

本 Gate 适用于项目级 Architecture Baseline 或 Review Checklist 的新增和修改，不替代
Feature 状态机中的 Specification Gate。

输入：Human Intent、现有 Architecture Baseline、官方一手资料。

输出：

```text
docs/harness/architecture/android-architecture.md
docs/harness/review-checklist.md
```

退出条件：

1. 新增规则具有稳定 Rule ID，并能映射到 Review Checklist。
2. 官方建议、Liora 强制规则和允许例外的建议项被明确区分。
3. 外部依据使用可访问的官方一手来源；项目推导不得伪装成官方原文。
4. 规则说明适用范围、例外方式和最低验证证据。
5. Baseline、Review Checklist、Role 和 Gate 之间没有职责冲突。
6. 规范变更不顺带修改产品实现或 Feature 行为。

## Test Design Gate

输入：Feature Manifest 指向的 Feature Spec

输出：Test Plan

退出条件：

1. 每条核心规则至少映射一个测试 ID。
2. 包含规则组合、边界和失败路径。
3. 标明 JVM 测试、设备测试，或明确不测试的原因。
4. 测试类名与执行选择器已写入功能清单。

## Red Gate

输入：测试代码、Test Plan

证据：定向测试失败，并且失败原因是缺少预期行为，而不是编译、环境或依赖错误。

退出条件：Harness Runner Agent 归档 RED Run Report，Workflow Coordinator Agent 推进到
`RED_CONFIRMED`。

## Implementation Gate

输入：Feature Spec、Test Plan、已确认失败的测试

输出：源码差异、测试差异、实现 Commit

退出条件：

1. 实现范围没有超出规格。
2. 功能清单记录非空的 `implementationCommit`。
3. 当前 Git HEAD 与该 Commit 一致。
4. 实现已对 `docs/harness/review-checklist.md` 的适用项完成自检。

## Verification Gate

执行：

```bash
scripts/harness.sh verify <feature>
```

退出条件：

1. Feature Manifest 状态为 `IMPLEMENTED`。
2. 实现 Commit 与当前 HEAD 一致。
3. Feature Manifest 声明的必要测试类确实执行并通过。
4. 必要 Harness Task 全部通过。
5. Run Report 绑定 Commit、Feature Revision 和唯一 Run ID。

## Review Gate

输入：Feature Manifest、Feature Spec、Test Plan、Run Report、实现 Commit Diff

输出：Review Report

退出条件：

1. 问题按严重程度排序，并指向文件、规则 ID 或测试 ID。
2. 审查结论为 `APPROVED` 或 `CHANGES_REQUIRED`。
3. Review Report 绑定 Feature Revision 和被审查 Commit。
4. Module 依赖、Service Contract、MVI State 和 Coroutine 生命周期符合 Architecture Baseline。
5. Review Report 覆盖 `docs/harness/review-checklist.md` 的所有适用类别；不适用项说明原因。
6. 用户可见文本、常量与魔法值、Kotlin 约定的违规项指向对应 Rule ID。

## Completion Gate

只有审查结论为 `APPROVED`、验证证据仍对应当前 Commit，且没有未解决阻塞项时，
Workflow Coordinator Agent 才能推进到 `DONE`。
