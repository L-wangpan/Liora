# Android Kotlin MVI Coding Standards Review Report

## Findings

### P1 — Protocol script change has no authorized Role or persisted exception

- Contract：Universal Contract 2、Standards Gate 5
- Files：
  - `scripts/harness.sh:11`
  - `docs/harness/roles.md:54`
  - `docs/harness/architecture/architecture-coding-standards-v1.arch.md:66`
- Impact：Reviewed Commit adds the `protocol` implementation to `scripts/harness.sh`, while the
  Standards Curator Role can write only the Architecture Baseline and Review Checklist. The
  one-time bootstrap exception persisted in the Feature Architecture Note explicitly covers only
  `roles.md` and `contracts.md`. Therefore the commit contains a governance change that no Role or
  repository-persisted exception authorizes, and the Role/Gate model is not self-consistent.
- Minimum fix：move the script change into a separately authorized governance change, or update the
  persisted protocol and Role model through an approved bootstrap so that `scripts/harness.sh` has
  a narrowly scoped owner. A chat-only approval must not be the sole durable authority.

### P1 — The default Effect channel conflicts with the cited Android guidance without a declared Liora deviation

- Rules：`STD-SOURCE-001`、`STD-MVI-002`、Standards Gate 2–4
- Files：
  - `docs/harness/architecture/android-architecture.md:252`
  - `docs/harness/architecture/architecture-coding-standards-v1.arch.md:27`
- Impact：The Baseline makes `SharedFlow<Effect>` or Channel the default for one-off UI behavior.
  The cited Android architecture recommendations currently strongly recommend that a ViewModel not
  send events to the UI, but instead handle the event and update UI state. The general statement
  that Required rules are Liora rules does not identify this specific divergence, its tradeoffs, or
  its exit plan. Future reviewers could therefore treat a project-specific event-channel policy as
  aligned with the official UDF guidance, contrary to the Standards Gate source-separation
  requirement.
- Minimum fix：prefer state-based event handling in line with the official guidance, or explicitly
  record `MVI-006`/`MVI-007` as a deliberate Liora deviation with rationale, scope, delivery-loss
  risk, verification evidence, and exit plan. In either case, remove the unqualified “default”
  wording and add the official
  [Android architecture recommendations](https://developer.android.com/topic/architecture/recommendations)
  event guidance to the source mapping.

## Identity

- Feature ID：`architecture-coding-standards-v1`
- Review ID：`20260725T062002Z`
- Feature Revision：1
- Reviewed Commit：`acff5122eafe672d0da46027f1ed9e121e0435a8`
- Diff Range：`8bd224e5e32923e846e48661db3e3ebcbe08ed1b..acff5122eafe672d0da46027f1ed9e121e0435a8`
- Verification Run：`docs/harness/runs/architecture-coding-standards-v1.20260725T061501Z-verified.run.md`
- Feature Spec：`docs/harness/specs/architecture-coding-standards-v1.spec.md`
- Test Plan：`docs/harness/test-plans/architecture-coding-standards-v1.test.md`
- Feature Architecture Note：`docs/harness/architecture/architecture-coding-standards-v1.arch.md`

## Standards Gate Review

- Stable Rule IDs and Checklist mapping：`PASS`。Baseline 与 Checklist 的 Rule ID 双向映射
  完整，Verification Run 的 `protocol` 检查已通过。
- Official guidance versus Liora decisions：`FINDING`。Effect 默认通道策略缺少针对性的
  Liora 偏离说明，见第二项 P1。
- Official primary sources：`PASS`。采用 Android Developers、Kotlin 官方文档与 Jetpack
  指南，没有将第三方博客作为规范权威来源。
- Scope, exceptions, and evidence：`FINDING`。Effect 偏离缺少风险与退出方案；脚本写入缺少
  持久化权限例外。
- Baseline, Checklist, Role, and Gate consistency：`FINDING`。见第一项 P1。
- Product behavior isolation：`PASS`。Diff 未修改 `src/`、`res/`、Gradle 依赖或产品行为。

## Review Checklist

### Scope And Architecture

`FINDING`。新增 Standards Curator 与 Standards Gate 的职责边界本身清晰，Module、Service
Contract 和 Android Component 规则覆盖充分；但 `scripts/harness.sh` 的写入没有 Role Owner
或持久化例外，违反治理边界。

### Resources And Localization

`PASS`。`RES-001` 至 `RES-007` 覆盖默认资源、格式化、`plurals`、不可翻译内容、翻译上下文、
命名与回退验证；同时把日志、协议字段和内部调试文本排除在 String Resource 之外。

### Constants And Literal Values

`PASS`。`CONST-001` 至 `CONST-007` 区分局部字面量、最小职责边界、编译期常量、有限状态、
Value Object、配置和 Android Resource，并明确禁止无边界的全局 `Constants` 容器。

### Kotlin

`PASS`。`KOTLIN-001` 至 `KOTLIN-008` 覆盖命名、文件组织、最小可见性、不可变性、可读性、
空安全、职责边界和公共 API 泄漏，且 Checklist 与 Baseline 一致。

### MVI And UI State

`FINDING`。UDF、SSOT、不可变 State、唯一 Owner、Reducer 纯度和 State Transition 测试规则
完整；但 Effect 默认通道策略与引用的 Android 官方事件建议之间缺少明确的项目偏离记录，
见第二项 P1。

### Flow And Coroutines

`PASS`。`FLOW-001` 至 `FLOW-007` 与 `COROUTINE-001` 至 `COROUTINE-007` 覆盖生命周期感知
收集、Mutable Flow 封装、共享语义、取消、错误边界、Structured Concurrency、Scope Owner、
Dispatcher 注入、主线程安全和受控测试调度器。

## Test Gaps

`scripts/harness.sh protocol` 能验证 Manifest JSON 和 Rule ID 双向映射，但不能发现规则与
官方来源的语义冲突，也不能验证被修改文件是否位于当前 Role 的允许写入范围。本次独立人工
审查因此发现了两项自动验证未覆盖的问题。修复后至少应在 Feature 证据中加入关键规则到官方
来源/项目偏离的人工映射，以及脚本治理权限的持久化证据。

## Architecture Notes

未发现已批准且同时覆盖上述两项问题的 Architecture Baseline 例外。现有一次性例外仅覆盖
`roles.md` 和 `contracts.md`，不覆盖 `scripts/harness.sh`；Effect 规则也没有声明为对官方
事件建议的项目偏离。

## Verdict

`CHANGES_REQUIRED`

## Required Transition

推进到 `CHANGES_REQUIRED`。由有权限的角色修复治理授权与 MVI Effect 来源边界，形成新的
Implementation Commit，并重新运行 Verification Gate 后再提交独立审查。
