# Liora Android Architecture

本文档是 Liora 所有 Android Module 和 Feature 的项目级 Architecture Baseline。
Feature Architecture Note 可以补充或收紧本规范，但不能静默绕开本规范；确需例外时，
必须记录原因、影响范围和退出方案。

## Architecture Goals

1. 使用 MVI、Kotlin Flow 和 Coroutines 建立响应式、数据驱动的 UI。
2. 使用 Unidirectional Data Flow 保证状态变化可追踪、可测试。
3. 按业务边界拆分 Gradle Module，避免形成超级大模块。
4. 通过组件化和服务化控制跨业务协作，保持依赖关系简单、稳定。
5. 让下层能力可以独立测试，让上层只负责组合和呈现。

## Layer Model

依赖方向只能自上而下：

```text
App Layer
    |
    v
Business Feature Layer
    |
    v
Business Component / Service Layer
    |
    v
Foundation Component Layer
    |
    v
Utility Library Layer
```

同层 Module 默认不能互相依赖。确有协作需要时，应下沉稳定 Contract，或由上层负责
编排，不能形成横向依赖链。

| Layer | Module 示例 | 职责 | 禁止事项 |
| --- | --- | --- | --- |
| App Layer | `:app` | Application、Activity、顶层 Navigation、DI Composition Root、Feature 装配 | 业务规则、数据访问实现、可复用 UI 组件 |
| Business Feature Layer | `:feature:family-task`、`:feature:growth` | 完整用户场景、UI、MVI Contract、ViewModel、Feature 内协调 | 依赖其他 Feature、直接访问其他业务实现 |
| Business Component / Service Layer | `:service:account-api`、`:service:account-impl` | 跨 Feature 复用的业务能力、稳定 Service Contract、业务策略 | Android 页面、上层 Feature 类型、暴露实现细节 |
| Foundation Component Layer | `:core:database`、`:core:network`、`:core:designsystem` | 数据库、网络、设计系统、Navigation 等无具体业务语义的基础能力 | 家庭任务、成长计划等产品业务规则 |
| Utility Library Layer | `:library:datetime`、`:library:result` | 小型、稳定、通用的 Kotlin 工具和类型 | Android UI、业务流程、依赖任何上层 Module |

### Dependency Matrix

`Allowed` 表示可以按需依赖，不表示默认就应添加依赖。

| From \ To | App | Feature | Service | Foundation | Library |
| --- | --- | --- | --- | --- | --- |
| App | Same Module | Allowed | Allowed | Allowed | Allowed |
| Feature | Forbidden | Forbidden | API only | Allowed | Allowed |
| Service | Forbidden | Forbidden | API Contract only | Allowed | Allowed |
| Foundation | Forbidden | Forbidden | Forbidden | 受控 | Allowed |
| Library | Forbidden | Forbidden | Forbidden | Forbidden | 受控 |

Foundation 和 Library 同层依赖必须保持无环，并在 Architecture Note 中说明必要性。
禁止通过 Gradle `api` 或公共类型间接泄漏不允许的上层依赖。

## Modularization Rules

大型业务能力必须建立独立 Gradle Module。是否拆分不按页面数量机械判断，而应同时考虑：

1. 是否具有清晰、稳定的业务边界。
2. 是否可以独立开发和测试。
3. 是否被多个 Feature 复用。
4. 是否需要隐藏实现或隔离依赖。
5. 是否能改善构建隔离和长期维护。

出现以下任一信号时，应评估拆分：

1. 一个 Module 包含多个互不相关的业务域。
2. 改动一个业务经常触发无关业务重新编译或测试。
3. 公共代码开始依赖具体 Feature 类型。
4. Module 的公开 API 持续扩大，职责无法用一句话描述。
5. 团队无法明确该 Module 的 Owner、输入和输出。

禁止建立无边界的 `common`、`base` 或 `utils` 超级模块。公共能力必须按职责命名，并拥有
最小公开 API。

每个新增 Module 必须在对应 Architecture Note 中声明：

```text
Responsibility:
Public API:
Allowed Dependencies:
Forbidden Dependencies:
Owner:
Test Strategy:
```

## Service Contract

跨 Feature 调用必须通过 Business Service Contract，不得直接依赖另一个 Feature 的
ViewModel、UI、Repository、数据库表或内部 State。

需要隐藏实现或支持替换时，Service 使用 `api/impl` 拆分：

```text
:service:<name>-api
  - Service interface
  - 对外 domain model
  - error contract

:service:<name>-impl
  - Service implementation
  - Repository implementation
  - DataSource coordination
```

Business Feature 只能依赖 `-api`。`:app` 作为 Composition Root 装配 `-impl`，实现模块
可以依赖对应 API、Foundation 和 Library。

Service API 根据语义选择：

1. 持续变化的数据使用 `Flow<T>`。
2. 单次异步操作使用 `suspend` function。
3. 立即完成的纯计算使用普通 function。
4. 跨模块模型保持最小、稳定，不暴露 Entity、DTO 或框架类型。

## MVI Contract

每个含 UI 的 Feature 维护独立 MVI 闭环：

```text
UI
  -> Intent
  -> ViewModel / Store
  -> UseCase or Service Contract
  -> Flow<Result>
  -> Reducer
  -> StateFlow<State>
  -> UI Render
```

### Intent

`Intent` 表达用户意图或 UI 可观察到的外部事件。名称描述“要做什么”，不描述具体控件。
Intent 是不可变值，不携带 View、Context 或可变对象。

### State

`State` 是页面在某一时刻渲染所需的完整、不可变快照：

1. 使用 `data class`、`sealed interface` 和只读集合。
2. 由 ViewModel/Store 作为 Single Source of Truth。
3. 通过 `StateFlow<State>` 对 UI 暴露。
4. UI 只根据 State 渲染，不在 View 内维护第二份业务状态。
5. Loading、Empty、Content 和 Error 必须被显式建模，不能依靠多个互相矛盾的 Boolean。

### Effect

`Effect` 只表示不能由持久 State 合理表达的一次性行为，例如外部 Navigation 或短暂
消息。Effect 不得用于承载业务数据，也不能替代 State。

Effect 默认通过受控的 `SharedFlow<Effect>` 或 Channel 暴露。Feature 必须明确
buffer、订阅时机和未订阅时的语义，避免事件丢失或重复消费。能够由 State 表达的行为
优先放入 State。

### Reducer

State 变化必须集中、可预测：

```kotlin
newState = reduce(oldState, result)
```

Reducer 应是纯函数或等价的无副作用逻辑。I/O、时间读取和随机数生成在 Reducer 外完成，
并以 Result 输入，确保状态转换可以使用 JVM Unit Test 验证。

## Flow Rules

1. UI State 使用 `StateFlow`，Repository 和 Service 使用 `Flow` 暴露持续数据。
2. UI 收集必须绑定 Lifecycle；View 页面使用 `repeatOnLifecycle`。
3. 不在 UI 层直接修改 `MutableStateFlow`；可变 Flow 只保留在拥有者内部。
4. 使用 `stateIn`、`shareIn` 时必须明确 Scope、`SharingStarted` 和初始值。
5. 不用 `catch` 吞掉 `CancellationException`，也不把异常静默转换为空数据。
6. Backpressure、去重、合并和最新值语义应通过合适的 Flow Operator 显式表达。
7. 数据源之间的组合发生在 Repository、UseCase 或 ViewModel 中，UI 不负责拼装业务数据。

## Coroutines Rules

1. 遵守 Structured Concurrency，禁止使用 `GlobalScope`。
2. ViewModel 发起的 UI 工作使用 `viewModelScope`。
3. Repository 和 DataSource 不创建脱离调用方生命周期的任意 `CoroutineScope`。
4. `Dispatcher` 由构造参数或统一 Provider 注入，测试不得依赖真实 `Dispatchers.IO`。
5. 主线程安全由提供 suspend API 的组件负责，调用方不需要猜测线程要求。
6. 并行任务使用明确的父 Scope；一个子任务失败是否取消同组任务必须由业务语义决定。
7. 所有异常都必须在合适边界转换为稳定 Error Contract，不能把框架异常泄漏到 UI。

## Data Ownership

1. 本地持久化数据的 Single Source of Truth 默认由 Repository 管理。
2. DataSource 负责具体 I/O，不包含跨数据源业务规则。
3. Repository 负责数据一致性、缓存策略和模型映射。
4. UseCase 只在需要复用业务规则、组合多个 Service，或降低 ViewModel 复杂度时引入。
5. ViewModel 负责把业务结果归约为 UI State，不直接操作数据库或网络 Client。
6. UI 负责发送 Intent 和渲染 State，不拥有业务数据。

## Feature Structure

目录应按职责组织，不要求为了形式创建空层：

```text
feature/<name>/
  contract/       # Intent, State, Effect
  presentation/   # View, Fragment, ViewModel
  domain/         # Feature-local model and UseCase
  navigation/     # Feature entry contract
```

跨 Feature 复用的业务能力移入 Service；无业务语义的能力移入 Foundation 或 Library。
只有一个调用点且逻辑简单时，保留在 Feature 内，避免过度抽象。

## Architecture Gate

Architecture Agent 在 Feature Spec 和 Architecture Note 中确认：

1. Feature 所属 Module 与 Layer。
2. 新增 Module 的职责、公开 API 和依赖边界。
3. 跨 Feature 协作是否通过 Service Contract。
4. MVI 的 Intent、State、Effect 和状态归约方式。
5. Flow 的拥有者、生命周期和错误语义。
6. Coroutine Scope、Dispatcher 和取消策略。
7. 是否存在反向依赖、横向 Feature 依赖、循环依赖或框架类型泄漏。

Implementation Agent 必须遵守本规范。Review Agent 必须检查架构边界和依赖变化；
发现违规时输出 `CHANGES_REQUIRED`。如果实现需要偏离本规范，必须先更新 Architecture
Note 并重新通过 Specification Gate。

## Current Adoption

当前工程只有 `:app`，FamilyTask v1 是纯 Kotlin Domain 与 JVM Unit Test 的第一条学习
链路。此阶段不为尚未实现的业务创建空 Module。

当某个完整业务 Feature 开始接入 UI 或持久化时，再按本规范建立对应 Module，并以一次
小型可验证的迁移完成 Gradle 配置、依赖检查和测试。长期目标包括：

```text
:app
:feature:family-task
:feature:growth
:feature:work-record
:feature:toolbox
:feature:knowledge
```

Service、Foundation 和 Library Module 只在出现真实复用或隔离需求时创建。
