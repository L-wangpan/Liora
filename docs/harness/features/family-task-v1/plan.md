# FamilyTask v1 Plan

## Intent

此 Plan 由 schema 1 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

Liora 需要先支持家庭任务模块。第一版不做完整任务 App，只建立可测试的任务领域模型
和排序规则，为后续 UI、存储、提醒和协作打基础。

#### Family Scenario

家庭成员每天会面对家务、孩子相关事项、工作生活协作和临时提醒。用户需要先看到
“最应该处理”的任务。

#### MVP Scope

第一版包含：

1. 定义家庭任务领域模型。
2. 支持任务标题、优先级、状态、分类和截止日期。
3. 支持判断任务是否已逾期。
4. 支持首页任务排序策略。
5. 使用 JVM 单元测试验证核心规则。

#### Non-Goals

第一版不包含：

1. 数据库。
2. UI 页面。
3. 通知提醒。
4. 账号和多人同步。
5. 复杂重复任务。

#### Success Criteria

1. 任务排序规则有单元测试保护。
2. 逾期判断有单元测试保护。
3. `scripts/harness.sh unit` 通过。
4. `scripts/harness.sh build` 通过。

#### Assumptions

1. 日期先使用 `java.time.LocalDate`。
2. v1 只考虑日期，不考虑具体时间点。
3. 排序策略先服务家庭任务首页。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `TEST_READY`，当前 Role 为 `implementation`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Source

Request：

```text
docs/harness/features/family-task-v1/plan.md
```

#### Domain Model

Package：

```text
com.lwangpan.liora.familytask
```

`FamilyTask`

Fields：

1. `id: String`
2. `title: String`
3. `category: TaskCategory`
4. `priority: TaskPriority`
5. `status: TaskStatus`
6. `dueDate: LocalDate?`

`TaskCategory`

1. `Home`
2. `Child`
3. `Work`
4. `Knowledge`
5. `Tool`

`TaskPriority`

1. `High`
2. `Normal`
3. `Low`

`TaskStatus`

1. `Todo`
2. `Done`

#### Rules

1. `FT-VALID-01`：空白标题无效。
2. `FT-DUE-01`：`dueDate` 早于 `today` 且任务未完成时，任务为逾期。
3. `FT-DUE-02`：已完成任务不视为逾期。
4. `FT-SORT-01`：首页排序先展示未完成任务，已完成任务排在最后。
5. `FT-SORT-02`：未完成任务中，逾期任务优先于非逾期任务。
6. `FT-SORT-03`：逾期状态相同时，高优先级排在普通和低优先级之前。
7. `FT-SORT-04`：状态、逾期和优先级相同时，有截止日期的任务排在没有截止日期的任务前。
8. `FT-SORT-05`：都有截止日期时，较早的日期优先。
9. `FT-SORT-06`：以上排序键全部相同时，按 `id` 升序，保证结果稳定。

#### Boundary Cases

1. 标题全是空格
2. 今天截止不算逾期
3. 已完成但截止日期已过，不算逾期
4. 没有截止日期的未完成任务仍然有效

#### Android Integration

v1 暂不接 UI。后续首页可以直接消费排序后的 `List<FamilyTask>`。

项目 `minSdk` 为 23。由于 domain 使用 `java.time.LocalDate`，接入 Android runtime
前必须启用 core library desugaring，详见：

```text
docs/harness/features/family-task-v1/plan.md
```

#### Out Of Scope

1. Room
2. Compose 或复杂 XML 页面
3. Notification
4. Account sync
5. Recurring task

#### Open Questions

1. 未来是否需要家庭成员 owner 字段
2. 未来是否需要孩子维度绑定到具体 child profile

这些问题不阻塞 v1。

## Architecture And Design

### Migrated Architecture Note

#### Context

FamilyTask v1 只实现纯 Kotlin domain 规则和 JVM 测试。Android UI、Room、同步和
通知不在当前范围。本 Feature 遵守项目级
[`android-architecture.md`](android-architecture.md)；当前范围尚未达到创建独立
Gradle Module 的时机。

#### Decision

1. 代码放在 `com.lwangpan.liora.familytask` 包。
2. Domain 不依赖 Android framework class。
3. 日期使用 `java.time.LocalDate`。
4. 因项目支持 API 23，接入 Android runtime 前必须启用 core library desugaring。
5. 排序实现必须显式表达：状态、逾期、优先级、截止日期存在性及最终稳定顺序。
6. 当前代码暂留在 `:app`，完整 FamilyTask UI 或持久化启动时迁移到
   `:feature:family-task`。
7. 后续 UI 使用 MVI 和 `StateFlow`；当前纯 Domain 不提前引入 ViewModel、Flow 或
   Coroutine 依赖。

#### Consequences

JVM 测试可以快速运行。后续接入 Android UI 时无需迁移 domain model，但 Gradle
必须先满足 `LocalDate` 在 API 23-25 的兼容要求。

#### Rejected For v1

1. Room entity 与 domain model 合并。
2. 在 domain 中读取系统当前时间。
3. 引入 ViewModel、Repository 或依赖注入框架。

#### Baseline Exceptions

无。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

Spec：

```text
docs/harness/features/family-task-v1/plan.md
```

Required JVM Test Class：

```text
com.lwangpan.liora.familytask.FamilyTaskTest
```

#### Rule Matrix

| Test ID | Spec Rule | 场景 | Layer |
| --- | --- | --- | --- |
| `FT-T01` | `FT-VALID-01` | 空白标题创建或校验失败 | JVM |
| `FT-T02` | `FT-DUE-01` | 昨天截止且未完成时逾期 | JVM |
| `FT-T03` | `FT-DUE-01` | 今天截止不逾期 | JVM |
| `FT-T04` | `FT-DUE-02` | 已完成且日期已过仍不逾期 | JVM |
| `FT-T05` | `FT-SORT-01` | 未完成任务排在已完成任务前 | JVM |
| `FT-T06` | `FT-SORT-02` | 低优先级逾期任务排在高优先级未逾期任务前 | JVM |
| `FT-T07` | `FT-SORT-03` | 逾期状态相同时高优先级在前 | JVM |
| `FT-T08` | `FT-SORT-04` | 其他排序键相同时有截止日期的任务在前 | JVM |
| `FT-T09` | `FT-SORT-05` | 其他排序键相同时较早截止日期在前 | JVM |
| `FT-T10` | `FT-SORT-06` | 所有业务排序键相同时按 ID 稳定排序 | JVM |

#### Android Instrumentation Tests

v1 暂不要求。FamilyTask 接入首页 UI 后再补。

#### Not Tested In This Version

1. 数据库读写
2. 通知触发
3. 多用户协作
4. 时区和具体时间点

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `TEST_READY`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
