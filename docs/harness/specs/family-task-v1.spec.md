# FamilyTask v1 Feature Spec

## Source

Request：

```text
docs/harness/requests/family-task-v1.md
```

## Domain Model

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

## Rules

1. `FT-VALID-01`：空白标题无效。
2. `FT-DUE-01`：`dueDate` 早于 `today` 且任务未完成时，任务为逾期。
3. `FT-DUE-02`：已完成任务不视为逾期。
4. `FT-SORT-01`：首页排序先展示未完成任务，已完成任务排在最后。
5. `FT-SORT-02`：未完成任务中，逾期任务优先于非逾期任务。
6. `FT-SORT-03`：逾期状态相同时，高优先级排在普通和低优先级之前。
7. `FT-SORT-04`：状态、逾期和优先级相同时，有截止日期的任务排在没有截止日期的任务前。
8. `FT-SORT-05`：都有截止日期时，较早的日期优先。
9. `FT-SORT-06`：以上排序键全部相同时，按 `id` 升序，保证结果稳定。

## Boundary Cases

1. 标题全是空格
2. 今天截止不算逾期
3. 已完成但截止日期已过，不算逾期
4. 没有截止日期的未完成任务仍然有效

## Android Integration

v1 暂不接 UI。后续首页可以直接消费排序后的 `List<FamilyTask>`。

项目 `minSdk` 为 23。由于 domain 使用 `java.time.LocalDate`，接入 Android runtime
前必须启用 core library desugaring，详见：

```text
docs/harness/architecture/family-task-v1.arch.md
```

## Out Of Scope

1. Room
2. Compose 或复杂 XML 页面
3. Notification
4. Account sync
5. Recurring task

## Open Questions

1. 未来是否需要家庭成员 owner 字段
2. 未来是否需要孩子维度绑定到具体 child profile

这些问题不阻塞 v1。
