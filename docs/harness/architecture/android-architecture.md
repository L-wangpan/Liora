# Liora Android Architecture

本文档是 Liora 所有 Android Module 和 Feature 的项目级 Architecture Baseline。
Feature Architecture Note 可以补充或收紧本规范，但不能静默绕开本规范；确需例外时，
必须记录原因、影响范围和退出方案。

## Rule Levels And Sources

本规范使用稳定 Rule ID。`Required` 是 Liora 的合并门禁；`Recommended` 默认遵守，
偏离时必须在 Feature Architecture Note 中记录理由、范围、风险和退出方案。官方文档中的
“recommendation”只有在本规范明确标记为 `Required` 后，才成为 Liora 的阻塞规则。

规则依据优先使用 Android Developers、Kotlin 官方文档和 Jetpack API 文档。项目对官方
建议的取舍属于 Liora Decision，不能表述成官方原文。主要来源：

1. [Guide to app architecture](https://developer.android.com/topic/architecture)
2. [Recommendations for Android architecture](https://developer.android.com/topic/architecture/recommendations)
3. [UI layer and Unidirectional Data Flow](https://developer.android.com/topic/architecture/ui-layer)
4. [Localize your app](https://developer.android.com/guide/topics/resources/localization)
5. [String resources](https://developer.android.com/guide/topics/resources/string-resource)
6. [Best practices for coroutines in Android](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)
7. [Testing Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines/test)
8. [Kotlin coding conventions](https://kotlinlang.org/docs/coding-conventions.html)

## Architecture Goals

1. 使用 MVI、Kotlin Flow 和 Coroutines 建立响应式、数据驱动的 UI。
2. 使用 Unidirectional Data Flow 保证状态变化可追踪、可测试。
3. 按业务边界拆分 Gradle Module，避免形成超级大模块。
4. 通过组件化和服务化控制跨业务协作，保持依赖关系简单、稳定。
5. 让下层能力可以独立测试，让上层只负责组合和呈现。

## Android Component Rules

1. `ANDROID-001`（Required）：Activity、Fragment、Service 和 BroadcastReceiver 是系统
   入口或 UI Host，不作为应用数据的 Single Source of Truth，不承载可下沉的业务规则。
2. `ANDROID-002`（Required）：Domain、Service 和 Data 层不得无必要依赖 `Context`、
   `View`、`Fragment`、`Activity` 或其他 Android UI 类型。确需平台能力时，通过最小接口
   或 Foundation Component 隔离。
3. `ANDROID-003`（Required）：UI 必须能应对配置变化和进程重建；需要恢复的用户状态进入
   `SavedStateHandle`、持久化数据源或其他明确的 State Owner，不能依赖 View 实例存活。
4. `ANDROID-004`（Recommended）：优先使用 Jetpack 提供的生命周期、状态保存和后台任务
   能力，不重新实现等价基础设施。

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

## Resources And Localization

1. `RES-001`（Required）：所有用户可见文本必须定义为 Android String Resource。范围包括
   XML/Compose 页面、按钮、标题、菜单、通知、Toast/Snackbar、对话框、错误提示和
   accessibility content description。XML 使用 `@string/...`；Kotlin View 使用
   `getString`；Compose 使用 `stringResource` 或等价资源 API。
2. `RES-002`（Required）：每个被引用的文本在默认 `res/values/strings.xml` 中必须存在。
   Locale 目录可以只覆盖已翻译内容，但不能成为某个 Resource 的唯一来源。
3. `RES-003`（Required）：带变量的句子使用带位置参数的 String Resource；数量相关文本
   使用 `plurals`。禁止在代码中拼接可翻译句子，也不以多个 Fragment String 模拟语序。
4. `RES-004`（Required）：品牌名、协议 Token、产品内部专名等确认不可翻译的资源使用
   `translatable="false"`；格式占位符不得被译文破坏。对按钮长度、上下文或占位符含义不明显
   的文本添加 Translator Comment。
5. `RES-005`（Required）：Resource Name 使用小写 `snake_case`，表达 Feature、位置或语义，
   例如 `family_task_empty_title`，不使用 `text1`、`label`、`message` 等脱离上下文的名称。
6. `RES-006`（Required）：日志、埋点事件、协议字段、数据库列名和内部调试文本不放入
   `strings.xml`。它们不是 UI 文本，但仍受常量、隐私和协议兼容性规则约束。
7. `RES-007`（Recommended）：新增或修改用户可见文本时，至少验证默认 Locale 和一种长度
   明显不同或未支持 Locale 下的回退；关键格式化和复数规则应有测试。

## Constants And Literal Values

1. `CONST-001`（Required）：重试次数、超时、分页大小、阈值、状态码、Intent/Bundle Key、
   协议字段、数据库键等具有稳定语义的 String 或 Number 不得以无名字面量散落在实现中。
2. `CONST-002`（Required）：常量放在拥有该语义的最小边界。仅单文件使用时优先使用文件级
   `private const val` 或类内 `private companion object`；同一 Contract 多处使用时放在该
   Contract 或职责明确的命名对象旁。禁止建立跨领域、无边界的 `Constants`、
   `CommonConstants` 或 `AppConstants` 杂物类。
3. `CONST-003`（Required）：Kotlin 编译期常量使用 `const val` 并按官方约定采用
   `UPPER_SNAKE_CASE`。不是编译期常量、具有行为或可变状态的对象不得伪装成常量。
4. `CONST-004`（Required）：有限状态优先使用 `enum class` 或 `sealed interface`；有单位、
   校验或领域不变量的 String/Number 优先使用 Value Object 或 `value class`；可按环境变化的
   值使用配置或依赖注入，不使用编译期常量。
5. `CONST-005`（Required）：用户可见文本使用 String Resource，颜色、尺寸和样式使用对应
   Android Resource 或 Design System Token，不能为了“统一常量”转移到 Kotlin 常量类。
6. `CONST-006`（Recommended）：局部且语义显然的值可以保留字面量，例如空集合判断中的
   `0`、单次递增的 `1` 或测试 Arrange 数据。若值重复、影响行为或需要解释，必须命名。
7. `CONST-007`（Required）：常量名称描述业务含义和单位，例如
   `SYNC_TIMEOUT_MILLIS`，不能只描述值或类型，例如 `NUMBER_30`、`DEFAULT_STRING`。

## Kotlin Coding Rules

1. `KOTLIN-001`（Required）：包名使用小写；Class、Interface、Object 使用 UpperCamelCase；
   Function、Property 和局部变量使用 lowerCamelCase；Constant 使用 `UPPER_SNAKE_CASE`。
2. `KOTLIN-002`（Required）：文件名描述主要声明或紧密相关的一组声明，不使用无语义的
   `Utils.kt`、`Helpers.kt`、`Common.kt`；不建立只为容纳所有 Extension 的全局文件。
3. `KOTLIN-003`（Required）：默认使用最小可见性。跨 Module API 明确声明可见性、返回类型
   和稳定 Contract；不得因省略修饰符意外扩大公共 API。
4. `KOTLIN-004`（Required）：优先使用 `val`、只读集合和不可变数据结构；可变状态必须由
   单一 Owner 封装，不向调用方暴露可变集合或 `MutableFlow`。
5. `KOTLIN-005`（Recommended）：优先使用 Kotlin 惯用表达而非 Java 风格样板，但不以嵌套
   Scope Function、过度 Operator 或隐晦 Extension 牺牲可读性。
6. `KOTLIN-006`（Required）：生产代码不得使用 `!!` 掩盖可空性设计。只有已由同一局部控制流
   明确证明非空且无法用类型表达时才允许，并应在 Review 中说明。
7. `KOTLIN-007`（Required）：Function 和 Class 保持单一职责；名称表达业务意图。出现
   `Manager`、`Helper`、`Processor` 等泛化名称时，必须能明确说明其边界。
8. `KOTLIN-008`（Required）：公共 Kotlin API 不泄漏平台类型、可变实现类型、DTO、Entity
   或不属于该层的框架类型。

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

1. `MVI-001`（Required）：Intent/Event 是 UI 向 State Holder 的唯一业务入口；UI 不直接
   调 Repository、DataSource 或修改 State。
2. `MVI-002`（Required）：Intent 名称表达用户或系统意图，例如 `RetryRequested`，不使用
   `ButtonClicked` 等控件实现名，除非点击本身就是领域语义。

### State

`State` 是页面在某一时刻渲染所需的完整、不可变快照：

1. 使用 `data class`、`sealed interface` 和只读集合。
2. 由 ViewModel/Store 作为 Single Source of Truth。
3. 通过 `StateFlow<State>` 对 UI 暴露。
4. UI 只根据 State 渲染，不在 View 内维护第二份业务状态。
5. Loading、Empty、Content 和 Error 必须被显式建模，不能依靠多个互相矛盾的 Boolean。
6. `MVI-003`（Required）：公开 UI State 是不可变完整快照，并具有唯一 Owner；State Holder
   仅暴露只读 `StateFlow<State>`。
7. `MVI-004`（Required）：进度、空态、内容、可恢复错误与不可恢复错误不得形成不可表示或
   互相矛盾的 Boolean 组合；优先使用 `sealed interface` 或结构化子状态。
8. `MVI-005`（Required）：State 只保存渲染与交互决策需要的数据，不保存 `View`、`Context`、
   `Drawable`、可变集合或 Data Layer 实现类型。

### Effect

Android 官方 Architecture Recommendations 强烈建议 ViewModel 处理事件并更新 UI State，
而不是向 UI 发送一次性事件。Liora 采用该 State-first 原则：用户消息、错误恢复、操作完成
和需要消费确认的导航请求，默认建模为可确认、可恢复的 State。

`Effect` 只表示无法由持久 State 合理表达的外部动作，例如移交给系统组件且不需要恢复的
即时调用。Effect 不得承载业务数据、Loading、错误恢复或操作完成状态，也不能作为简化
State 设计的捷径。Channel 或 `SharedFlow<Effect>` 只是获批例外的可选传输机制，不是默认
架构。

1. `MVI-006`（Required）：ViewModel/State Holder 默认处理事件并更新可恢复、可确认的 UI
   State。只有无法由持久 State 合理表达的外部动作才允许 Effect；业务数据、Loading、错误
   恢复和操作完成不得放入 Effect。
2. `MVI-007`（Required）：使用 Effect 及 Channel/SharedFlow 前，Feature Architecture Note
   必须记录理由、范围、buffer、重放、未订阅、配置变化、丢失、重复消费、验证证据和退出
   方案。无法接受丢失或需要恢复的动作必须建模为 State 或持久队列。

### Reducer

State 变化必须集中、可预测：

```kotlin
newState = reduce(oldState, result)
```

Reducer 应是纯函数或等价的无副作用逻辑。I/O、时间读取和随机数生成在 Reducer 外完成，
并以 Result 输入，确保状态转换可以使用 JVM Unit Test 验证。

1. `MVI-008`（Required）：相同旧 State 与 Result 必须产生相同新 State。Reducer 中禁止 I/O、
   启动 Coroutine、读取系统时间或生成随机值。
2. `MVI-009`（Required）：每个重要 Intent 至少覆盖成功、失败、边界和重复触发中的适用
   State Transition；Reducer 优先使用 JVM Unit Test。

## Flow Rules

1. `FLOW-001`（Required）：UI State 使用 `StateFlow`，Repository 和 Service 使用 `Flow`
   暴露持续数据；一次性异步结果使用 `suspend`，不为单值强行创建 Flow。
2. `FLOW-002`（Required）：UI 收集必须绑定 Lifecycle；View 页面使用
   `repeatOnLifecycle`，Compose 使用生命周期感知的 State 收集 API。
3. `FLOW-003`（Required）：不在 UI 层直接修改 `MutableStateFlow`；可变 Flow 只保留在
   拥有者内部。
4. `FLOW-004`（Required）：使用 `stateIn`、`shareIn` 时必须明确 Scope、
   `SharingStarted`、replay 和初始值，并说明无订阅者时的上游行为。
5. `FLOW-005`（Required）：不用 `catch` 吞掉 `CancellationException`，也不把异常静默
   转换为空数据。Error 必须在合适边界转换为稳定 Contract。
6. `FLOW-006`（Required）：Backpressure、去重、合并和最新值语义通过合适的 Operator
   显式表达；`collectLatest`、`flatMapLatest` 等取消语义必须符合业务要求。
7. `FLOW-007`（Required）：数据源组合发生在 Repository、UseCase 或 ViewModel 中，UI 不
   负责拼装业务数据。

## Coroutines Rules

1. `COROUTINE-001`（Required）：遵守 Structured Concurrency，禁止使用 `GlobalScope`
   或无 Owner 的长期 `CoroutineScope`。
2. `COROUTINE-002`（Required）：ViewModel 发起的 UI 工作使用 `viewModelScope`。Repository
   和 DataSource 默认遵循调用方生命周期；需要长于页面的工作必须由 Application Scope、
   WorkManager 或其他明确 Owner 管理。
3. `COROUTINE-003`（Required）：`Dispatcher` 由构造参数或统一 Provider 注入，生产逻辑和
   测试不得硬编码后无法替换的 `Dispatchers.IO`、`Default` 或 `Main`。
4. `COROUTINE-004`（Required）：提供 `suspend` API 的组件负责自身主线程安全；调用方不
   需要猜测或重复切换线程。
5. `COROUTINE-005`（Required）：并行任务使用明确父 Scope；使用 `coroutineScope` 或
   `supervisorScope` 由失败传播语义决定，不能为避免取消而无差别使用 Supervisor。
6. `COROUTINE-006`（Required）：不得吞掉 `CancellationException`。异常在合适边界转换为
   稳定 Error Contract，不能把网络、数据库或框架异常直接泄漏到 UI。
7. `COROUTINE-007`（Required）：Coroutine 测试使用 `runTest` 和共享 Test Scheduler；
   不依赖真实延时、真实 Main Dispatcher 或不可控后台 Scope。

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
8. 用户可见文本的 Resource、本地化和格式化策略。
9. 稳定常量、状态类型、单位和配置值的归属。
10. Kotlin 公共 API、不可变性和可见性是否符合本规范。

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
