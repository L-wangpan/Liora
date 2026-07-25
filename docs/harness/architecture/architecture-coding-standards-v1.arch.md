# Android Kotlin MVI Coding Standards Architecture Note

## Context

现有 Architecture Baseline 已规定分层、MVI、Flow 和 Coroutine 的基本方向，但没有覆盖
Android Resource、本地化、魔法值与 Kotlin 官方约定，也缺少 Review Agent 可逐项执行的
统一清单。

## Module Placement

```text
Layer: Harness Governance / Project Architecture
Module: docs/harness
Responsibility: 定义项目级编码规则并提供审查映射
Public API: Stable Rule IDs、Architecture Baseline、Review Checklist
Allowed Dependencies: HARNESS.md、官方 Android/Kotlin 文档、Feature Architecture Note
Forbidden Dependencies: 产品源码、特定 MVI 框架、非官方博客作为规范权威来源
Owner: Standards Curator Agent
Test Strategy: 规则映射检查、链接检查、Harness protocol
```

## Decision

1. Baseline 继续作为规则事实源；Checklist 只提供审查视图，不复制或改写规则。
2. 每条新增规则使用稳定 ID，Review finding 必须引用 ID。
3. 规则分为 `Required` 与 `Recommended`；只有 Required 默认阻塞 Review。
4. 官方资料作为依据，但 Liora 的强制程度由项目明确决定，不能伪装为官方强制要求。
5. 资源与常量按“是否用户可见”和“是否具有稳定领域语义”分类，不采用“一切字面量集中”
   的机械规则。
6. MVI 不绑定第三方框架，以 Android 官方 UDF、SSOT、State Holder 和 Lifecycle 指南
   作为最低语义基础。
7. UI 事件默认由 ViewModel/State Holder 处理并归约为 UI State。只有无法由持久 State
   合理表达的外部动作才允许使用 Effect；Channel 或 SharedFlow 不是默认架构。

## MVI And Data Flow

```text
Intent: 规范变更请求
State: Feature Manifest 与版本化 Markdown 产物
Effect: Review Gate 对后续实现执行新增检查
Flow Ownership: Workflow Coordinator 管理状态；Standards Curator 管理规范内容
Coroutine Scope: 不适用
Error Contract: 缺少来源、规则映射或权限时进入 BLOCKED
```

## Service Contracts

不修改运行时 Service Contract。治理契约为：

```text
Architecture Rule ID -> Review Checklist Item -> Review Finding / N/A Evidence
```

## Consequences

1. 后续 Feature 会增加资源、本地化、常量、Kotlin 和 MVI 的审查成本。
2. 规则违规能够稳定引用，不再依赖审查者个人偏好。
3. 现有代码不会因规范落地自动重构；触达旧代码时按 Boy Scout Rule 渐进修复。
4. 规范升级可能使旧 Feature 出现技术债，但不会追溯性篡改历史 Review 结论。

## Rejected Alternatives

1. 所有值放入全局 `Constants`：破坏职责边界，混合无关语义，降低可发现性。
2. 复制第三方 Style Guide 全文：难以执行且会随上游变化失真。
3. 绑定某个 MVI Library：把架构语义与框架 API 耦合，不符合当前最小依赖策略。
4. 只在 Review 文档写规则：造成 Architecture Baseline 与审查标准双重事实源。

## Baseline Exceptions

本 Feature 经用户明确批准执行一次协议引导，新增 Standards Curator Role 与 Standards Gate。
首次一次性授权覆盖 `roles.md`、`contracts.md` 中与规范治理直接相关的条目；新增角色本身
无权在未来修改 Role 或 Contract。

在实现过程中发现 `HARNESS.md` 已声明、但 `scripts/harness.sh` 未实现 `protocol` 命令。
用户随后明确批准一次范围扩展，允许本 Feature 只为补齐非写入型 `protocol` 校验修改
`scripts/harness.sh`。该例外不授权 Standards Curator 长期维护 Harness Script，也不覆盖
产品构建、发布或其他脚本行为；后续脚本变更必须由独立 Feature 和获批 Role 承担。

MVI Effect 不构成对 Android 官方事件建议的默认偏离：Liora 采用 State-first。若 Feature
确有无法用持久 State 表达的外部动作并选择 Channel/SharedFlow，必须在 Feature Architecture
Note 中记录理由、范围、投递/丢失/重放风险、验证证据和退出方案。
