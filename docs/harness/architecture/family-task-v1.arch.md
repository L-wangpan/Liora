# FamilyTask v1 Architecture Note

## Context

FamilyTask v1 只实现纯 Kotlin domain 规则和 JVM 测试。Android UI、Room、同步和
通知不在当前范围。本 Feature 遵守项目级
[`android-architecture.md`](android-architecture.md)；当前范围尚未达到创建独立
Gradle Module 的时机。

## Decision

1. 代码放在 `com.lwangpan.liora.familytask` 包。
2. Domain 不依赖 Android framework class。
3. 日期使用 `java.time.LocalDate`。
4. 因项目支持 API 23，接入 Android runtime 前必须启用 core library desugaring。
5. 排序实现必须显式表达：状态、逾期、优先级、截止日期存在性及最终稳定顺序。
6. 当前代码暂留在 `:app`，完整 FamilyTask UI 或持久化启动时迁移到
   `:feature:family-task`。
7. 后续 UI 使用 MVI 和 `StateFlow`；当前纯 Domain 不提前引入 ViewModel、Flow 或
   Coroutine 依赖。

## Consequences

JVM 测试可以快速运行。后续接入 Android UI 时无需迁移 domain model，但 Gradle
必须先满足 `LocalDate` 在 API 23-25 的兼容要求。

## Rejected For v1

1. Room entity 与 domain model 合并。
2. 在 domain 中读取系统当前时间。
3. 引入 ViewModel、Repository 或依赖注入框架。

## Baseline Exceptions

无。
