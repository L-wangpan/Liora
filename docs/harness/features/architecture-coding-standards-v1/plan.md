# Android Kotlin MVI Coding Standards Plan

## Intent

此 Plan 由 schema 1 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
我发现架构还存在一些问题，比如字符串需要定义在string.xml方便多语言切换，另外常量的
字符串数字的定义需要在单独的常量类中声明，另外帮我找一些比较权威的Andr、kotlin、mvi
编码规范整合到代码架构规范和review规范中
```

#### Family Scenario

Liora 将持续增加家庭任务、成长记录、工作记录、工具和知识库页面。多人或多个 Agent
并行扩展功能时，需要一套一致、可审查的 Android/Kotlin/MVI 规范，确保用户文本可本地化、
业务值语义明确、状态流可预测，并避免每个 Feature 采用不同编码习惯。

#### MVP Scope

第一版包含：

1. 在项目级 Android Architecture Baseline 中增加资源与本地化规则。
2. 增加魔法字符串、魔法数字、常量、枚举和 Value Object 的选择规则。
3. 整合 Android 官方 Architecture/UDF、Coroutine/Flow 最佳实践和 Kotlin 官方编码约定。
4. 细化 Liora 的 MVI Contract、UI State、Intent、Effect、生命周期和错误处理规则。
5. 建立可逐项执行的 Review Checklist，并将其接入 Review Agent 与 Review Gate。
6. 保存权威来源、项目决策和适用边界，区分官方建议与 Liora 强制规则。

#### Non-Goals

第一版不包含：

1. 批量重构现有业务源码、布局或资源。
2. 引入特定 MVI 框架、静态检查插件或格式化工具。
3. 要求所有字面量机械迁移到一个全局 `Constants` 类。
4. 翻译现有文本或交付新的语言包。
5. 修改产品功能、依赖版本或 Gradle Module 边界。

#### Success Criteria

1. 用户可见文本、格式化文本、复数和不可翻译文本都有明确资源规则。
2. 常量规则能区分 UI 文本、协议标识、业务阈值、局部实现值、枚举和强类型值。
3. Android、Kotlin、MVI、Flow 与 Coroutine 规则均有官方一手来源或明确的项目决策说明。
4. Review Checklist 能直接判断违规项，并要求问题指向规则 ID 和代码位置。
5. Architecture、Role、Contract 与 Review Checklist 之间没有互相冲突的职责或门禁。
6. `scripts/harness.sh protocol` 通过。

#### Assumptions

1. “MVI 权威规范”以 Android 官方 UDF、SSOT、UI State 与 State Holder 指南为基础；
   Android 官方并不存在唯一的独立 MVI 标准。
2. 用户可见文本默认进入 Android Resource；日志、协议字段、数据库字段和内部调试文本
   不因本地化而进入 `strings.xml`。
3. 稳定跨文件常量按最小业务边界放置；禁止建立无职责边界的全局 `Constants` 容器。
4. 官方文档作为依据，Liora 可以在 Architecture Baseline 中把选定建议收紧为项目规则。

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

```text
docs/harness/features/architecture-coding-standards-v1/plan.md
```

#### Domain Model

1. Official Guidance：Android Developers 或 Kotlin 官方公开的一手建议。
2. Liora Required Rule：Liora 将官方建议或项目决策收紧为必须遵守的规则。
3. Liora Recommendation：默认遵守，但可在 Feature Architecture Note 中说明理由后偏离。
4. Review Check：与稳定 Rule ID 映射的可验证审查项。
5. User-facing Text：用户在 UI、通知、无障碍描述或错误提示中可感知的文本。
6. Semantic Constant：具有跨语句或跨文件稳定业务含义的字符串、数值或时长。

#### Rules

1. `STD-SOURCE-001`：规范引用必须优先采用 Android Developers、Kotlin 官方文档等一手
   来源，并区分官方建议与 Liora 项目决策。
2. `STD-RES-001`：用户可见文本必须使用 Android String Resource；默认资源必须完整。
3. `STD-RES-002`：格式化、复数、不可翻译文本、翻译上下文和 Resource 命名必须有明确规则。
4. `STD-CONST-001`：禁止无语义的魔法字符串和魔法数字；稳定值必须按最小职责边界命名。
5. `STD-CONST-002`：禁止全局无边界 `Constants` 类；应根据语义选择局部常量、领域对象、
   `enum class`、`sealed interface`、`value class`、配置或 Android Resource。
6. `STD-KOTLIN-001`：Kotlin 源码遵守官方 Coding Conventions，包括命名、文件组织、
   可见性、不可变性和常量命名。
7. `STD-MVI-001`：Liora MVI 必须建立在 UDF、SSOT、不可变 UI State 和明确事件入口上。
8. `STD-MVI-002`：State、Intent、Effect、Reducer 和 ViewModel 的职责与禁止事项必须可审查。
9. `STD-FLOW-001`：Flow 收集、StateFlow 暴露、错误、取消、共享和生命周期必须明确。
10. `STD-COROUTINE-001`：Coroutine 遵守结构化并发、Dispatcher 注入、主线程安全和可测试性。
11. `STD-REVIEW-001`：Review Checklist 必须覆盖上述规则，并要求 finding 指向 Rule ID 与代码位置。
12. `STD-GOV-001`：规范例外必须进入 Feature Architecture Note，说明理由、范围、风险和退出方案。

#### Boundary Cases

1. 日志、埋点事件名、协议字段、数据库列名和内部调试文本不是用户可见文本，不放入
   `strings.xml`；它们仍受常量和敏感信息规则约束。
2. 格式参数使用 String Resource placeholder；数量变化使用 `plurals`，不能拼接句子模拟翻译。
3. 品牌名、协议 Token 等不可翻译文本使用 `translatable="false"` 或语义常量，按使用层选择。
4. `0`、`1`、`-1` 等只在语义完全清晰且局部时允许直接使用；重试次数、超时、分页大小、
   状态码等必须命名或强类型化。
5. 单文件私有常量优先放在使用点附近；只有同一业务边界多处复用时才建立命名对象。
6. 一次性 UI 事件不能用来绕开持久 State；导航或短暂消息必须声明丢失、重放和订阅语义。
7. 官方 Architecture 文档中的推荐项不是自动成为项目强制项；只有写入 Baseline 并标为
   Required 的规则才作为阻塞审查依据。

#### Android Integration

1. 更新 `docs/harness/architecture/android-architecture.md`。
2. 新增 `docs/harness/review-checklist.md`。
3. Review Agent 和 Implementation Agent 使用同一 Checklist，避免实现与审查标准漂移。
4. 本 Feature 不修改 `src/`、`res/`、Gradle 配置或产品行为。

#### Out Of Scope

1. 批量修复现有代码违规。
2. 引入 ktlint、detekt、Android Lint 自定义规则或 MVI Framework。
3. 提供翻译内容。
4. 改变当前 Feature 状态或业务契约。

#### Open Questions

1. `scripts/harness.sh protocol` 是否已实现由验证阶段确认；若命令缺失，记录为现有 Harness
   阻塞，不在本 Feature 中静默扩展脚本范围。

## Architecture And Design

### Migrated Architecture Note

#### Context

现有 Architecture Baseline 已规定分层、MVI、Flow 和 Coroutine 的基本方向，但没有覆盖
Android Resource、本地化、魔法值与 Kotlin 官方约定，也缺少 Review Agent 可逐项执行的
统一清单。

#### Module Placement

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

#### Decision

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

#### MVI And Data Flow

```text
Intent: 规范变更请求
State: Feature Manifest 与版本化 Markdown 产物
Effect: Review Gate 对后续实现执行新增检查
Flow Ownership: Workflow Coordinator 管理状态；Standards Curator 管理规范内容
Coroutine Scope: 不适用
Error Contract: 缺少来源、规则映射或权限时进入 BLOCKED
```

#### Service Contracts

不修改运行时 Service Contract。治理契约为：

```text
Architecture Rule ID -> Review Checklist Item -> Review Finding / N/A Evidence
```

#### Consequences

1. 后续 Feature 会增加资源、本地化、常量、Kotlin 和 MVI 的审查成本。
2. 规则违规能够稳定引用，不再依赖审查者个人偏好。
3. 现有代码不会因规范落地自动重构；触达旧代码时按 Boy Scout Rule 渐进修复。
4. 规范升级可能使旧 Feature 出现技术债，但不会追溯性篡改历史 Review 结论。

#### Rejected Alternatives

1. 所有值放入全局 `Constants`：破坏职责边界，混合无关语义，降低可发现性。
2. 复制第三方 Style Guide 全文：难以执行且会随上游变化失真。
3. 绑定某个 MVI Library：把架构语义与框架 API 耦合，不符合当前最小依赖策略。
4. 只在 Review 文档写规则：造成 Architecture Baseline 与审查标准双重事实源。

#### Baseline Exceptions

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

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

```text
docs/harness/features/architecture-coding-standards-v1/plan.md
```

Required Test Classes：

```text
无。本 Feature 只修改 Harness Markdown，不新增运行时代码。
```

#### Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `STANDARDS-TEST-001` | `STD-SOURCE-001` | Baseline 包含官方来源章节和 Android/Kotlin 官方链接 | 文档结构 |
| `STANDARDS-TEST-002` | `STD-RES-001`, `002` | Baseline 与 Checklist 均包含资源、本地化和格式化规则映射 | 文档结构 |
| `STANDARDS-TEST-003` | `STD-CONST-001`, `002` | Baseline 与 Checklist 区分魔法值、局部常量、领域类型及资源 | 文档结构 |
| `STANDARDS-TEST-004` | `STD-KOTLIN-001` | Kotlin 规则覆盖命名、文件、可见性和不可变性 | 文档结构 |
| `STANDARDS-TEST-005` | `STD-MVI-001`, `002` | MVI 规则覆盖 UDF、SSOT、State、Intent、Effect 和 Reducer | 文档结构 |
| `STANDARDS-TEST-006` | `STD-FLOW-001`, `STD-COROUTINE-001` | Flow/Coroutine 规则与官方生命周期和并发建议一致 | 文档结构 |
| `STANDARDS-TEST-007` | `STD-REVIEW-001`, `STD-GOV-001` | Checklist 每个类别引用 Rule ID，并定义 N/A 与例外证据 | 文档结构 |
| `STANDARDS-TEST-008` | 全部 | `scripts/harness.sh protocol` 通过 | Harness |

#### Red Expectation

实现前，检查 `docs/harness/review-checklist.md` 以及 Baseline 中的 `RES-*`、`CONST-*`、
`KOTLIN-*` 规则应失败，因为这些产物和 Rule ID 尚不存在。

#### Verification Commands

```bash
test -f docs/harness/review-checklist.md
rg -q 'RES-001' docs/harness/architecture/android-architecture.md
rg -q 'CONST-001' docs/harness/architecture/android-architecture.md
rg -q 'KOTLIN-001' docs/harness/architecture/android-architecture.md
rg -q 'MVI-001' docs/harness/review-checklist.md
rg -q 'COROUTINE-001' docs/harness/review-checklist.md
scripts/harness.sh protocol
```

#### Not Tested In This Version

1. 不编译 Android 产品代码：本 Feature 不修改运行时文件。
2. 不运行设备测试：规范文档没有设备行为。
3. 不验证外部网页长期可用性；只核对当前采用的是官方 HTTPS URL。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
