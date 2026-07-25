# Android Kotlin MVI Coding Standards Re-review Report

## Findings

无。

第一次 Review 的两项 P1 均已关闭：

1. `scripts/harness.sh` 的 `protocol` 补齐已在 Feature Architecture Note 中持久化为一次性、
   非写入型授权，并明确排除 Standards Curator 对 Harness Script 的长期维护权以及产品构建、
   发布和其他脚本行为。
2. Effect 规则已改为 State-first：ViewModel/State Holder 默认处理事件并更新 UI State；
   Channel/SharedFlow 不再是默认架构，只能作为具有完整 Architecture Note、投递风险、
   验证证据和退出方案的例外。

## Identity

- Feature ID：`architecture-coding-standards-v1`
- Review ID：`20260725T063027Z`
- Feature Revision：1
- Reviewed Commit：`1b55e1baeaabd910f7df04487afa0d8ab5790a35`
- Repair Diff Range：`4fc8702..1b55e1baeaabd910f7df04487afa0d8ab5790a35`
- Original Standards Diff Range：
  `8bd224e5e32923e846e48661db3e3ebcbe08ed1b..acff5122eafe672d0da46027f1ed9e121e0435a8`
- Superseded Review：
  `docs/harness/reviews/architecture-coding-standards-v1.20260725T062002Z.review.md`
- Verification Run：
  `docs/harness/runs/architecture-coding-standards-v1.20260725T062520Z-verified.run.md`
- Feature Spec：`docs/harness/specs/architecture-coding-standards-v1.spec.md`
- Test Plan：`docs/harness/test-plans/architecture-coding-standards-v1.test.md`
- Feature Architecture Note：
  `docs/harness/architecture/architecture-coding-standards-v1.arch.md`

## Standards Gate Review

- Stable Rule IDs and Checklist mapping：`PASS`。最新 Verification Run 绑定 revision 1 和
  Reviewed Commit；复审再次执行 `scripts/harness.sh protocol`，Rule ID 双向映射通过。
- Official guidance versus Liora decisions：`PASS`。Baseline 明确区分 Android 官方的
  State-first 建议和 Liora Required Rule；Android 官方当前仍将“不从 ViewModel 向 UI
  发送事件，而应处理事件并更新 UI State”标为 Strongly recommended。
- Official primary sources：`PASS`。规范继续以 Android Developers、Kotlin 官方文档和
  Jetpack 文档为依据，没有把第三方资料作为规范事实源。
- Scope, exceptions, and evidence：`PASS`。脚本权限例外包含原因、精确范围和后续变更要求；
  Effect 例外要求记录范围、buffer/replay、未订阅、配置变化、丢失、重复消费、验证证据和
  退出方案。
- Baseline, Checklist, Role, and Gate consistency：`PASS`。一次性脚本授权不扩大
  Standards Curator 在 `roles.md` 中的长期写入范围；Baseline 与 Checklist 的 Effect
  条目一致。
- Product behavior isolation：`PASS`。Standards 实现与本次修复未修改产品源码、资源、
  Gradle 依赖或运行时 Feature 行为。

## Review Checklist

### Scope And Architecture

`PASS`。Harness Governance 的责任、公开规则、允许依赖、Owner 和测试策略已声明；
Standards Curator 的长期写入边界保持为 Baseline 与 Checklist。`protocol` 脚本修改由
Feature Architecture Note 中的窄范围一次性例外覆盖，不形成新的隐式脚本 Owner。

### Resources And Localization

`PASS`。`RES-001` 至 `RES-007` 覆盖默认资源、格式化、`plurals`、不可翻译内容、翻译上下文、
命名与 Locale 回退，并把日志、协议字段和内部调试文本正确排除在 String Resource 之外。

### Constants And Literal Values

`PASS`。`CONST-001` 至 `CONST-007` 区分稳定语义值、局部字面量、领域类型、配置和 Android
Resource；规则明确禁止无边界的全局 `Constants` 容器。

### Kotlin

`PASS`。`KOTLIN-001` 至 `KOTLIN-008` 覆盖命名、文件组织、最小可见性、不可变性、可读性、
空安全、职责边界和公共 API 泄漏，Checklist 与 Baseline 一致。

### MVI And UI State

`PASS`。`MVI-001` 至 `MVI-009` 覆盖 UDF、SSOT、不可变 State、唯一 Owner、Intent、Reducer
纯度与 State Transition 测试。`MVI-006` 明确 State-first；`MVI-007` 禁止把 Channel 或
SharedFlow 当作默认架构，并对确需 Effect 的 Feature 设置完整例外门槛。这与当前
[Android architecture recommendations](https://developer.android.com/topic/architecture/recommendations)
和 [UI events](https://developer.android.com/topic/architecture/ui-layer/events) 的事件处理
建议一致。

### Flow And Coroutines

`PASS`。`FLOW-001` 至 `FLOW-007` 与 `COROUTINE-001` 至 `COROUTINE-007` 覆盖生命周期感知
收集、Mutable Flow 封装、共享语义、取消、错误边界、Structured Concurrency、Scope Owner、
Dispatcher 注入、主线程安全和受控测试调度器。

## Verification Evidence

- 最新 Run Report：`PASSED`，Source Commit 为
  `1b55e1baeaabd910f7df04487afa0d8ab5790a35`，Feature Revision 为 1。
- 复审执行 `scripts/harness.sh protocol`：退出码 0。
- 复审执行 `git diff --check`：退出码 0。
- Required Test Classes：无；本 Feature 只修改 Harness 治理与规范文档。

## Residual Risk

`protocol` 能检查 Rule ID 双向映射和 Manifest 结构，但不能自动判断官方资料与项目规则的
语义一致性，也不能自动证明一次性治理授权的范围。上述两项继续依赖独立人工 Review；
本次已针对原 P1 逐项完成检查，不构成阻塞。

## Verdict

`APPROVED`

## Required Transition

Review Gate 已满足。Workflow Coordinator Agent 可以在确认最新 Verification Run 仍绑定
Reviewed Commit 且 Manifest 没有 blocker 后推进 Completion Gate。
