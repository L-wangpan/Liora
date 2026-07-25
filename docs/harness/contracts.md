# Contracts

门禁契约定义输入、允许写入、证据和退出条件。所有 Agent 都必须先阅读
`HARNESS.md`、目标 Feature Manifest 和当前 Profile 的规划产物。

## Universal Contract

1. 不依赖聊天上下文作为唯一交接方式。
2. 实际写入权限是 Role、Task Scope 与 Human Approval Envelope 的交集。
3. 假设、失败和未解决问题进入当前 Gate 的聚合产物。
4. Run/Review Report 不覆盖；每次执行使用新 ID。
5. 不修改上游产物来掩盖下游失败。
6. 内容作者不能审批自己的产物；实现参与者不能裁决最终 Review。
7. Android 实现遵守 `docs/harness/architecture/android-architecture.md`。
8. 一个 Gate 保留一份聚合证据，不要求每个中间 Agent 创建文件。

## Approval Contract

执行前必须获得覆盖目标、Profile、风险、读写 Scope、外部系统和动作的明确人类批准。
Manifest v2 的 `execution.approval` 使用：

- `mode: INHERIT_FEATURE_PLAN`
- `scopeRevision`: 必须等于 Feature `revision`
- `inheritToDescendants: true|false`
- `readScopes`、`writeScopes`
- `externalActions`、`riskLevel`、`destructiveActionsAllowed`

Worker 可继承范围内批准。目标、Profile、读写 Scope、外部系统、破坏性动作或风险扩大时，
Task 必须为 `EXPLICIT_REQUIRED`，且在新批准前不得进入 Ready Wave。
Validator 必须机械检查 Task Scope/Action 是 Envelope 子集，Task 写入 Scope 还是 Role
最大写权限的子集；只声明合法路径但没有获批不能进入 Ready Wave。
Feature Manifest 路径只允许 Workflow Coordinator 写入；Harness Maintainer 不能因
`docs/harness/**` 的治理权限绕过控制面单写者。

## Profile Contract

### FULL

必需规划产物：Product Request、Feature Spec、Test Plan；重要取舍还需 Architecture Note。
默认要求 RED、Verification 和独立 Review。

### LIGHTWEIGHT

必需规划产物：Change Spec。必须 Verification 和独立 Review。出现 FULL 触发条件时停止，
升级 Profile、增加 `revision`，并使旧的下游证据失效。

### FAST

必需规划产物：Change Record。只允许无产品或架构行为变化、低风险、可逆且可机械验证的
操作。Change Record 必须给出 `reviewRequired` 判定及理由；风险不确定时取 `true`。

历史 `schemaVersion: 1` 只接受旧字段并按 FULL 串行执行。v2 缺少 `workflowProfile` 时默认
FULL，缺少 `execution` 时按 Profile 串行执行。

## FULL Planning Gates

### Request Gate

输入：Human Intent、产品定位。输出：Product Request。

退出条件：用户场景、MVP、非目标、假设和可验证成功标准完整。

### Specification Gate

输入：Product Request。输出：Feature Spec；必要时 Architecture Note。

退出条件：

1. 每条规则有稳定 ID，边界条件和接入点明确。
2. Module、平台、生命周期和跨模块 Contract 约束已检查。
3. 未决问题不会阻塞下一阶段。

### Test Design Gate

输入：Feature Spec。输出：Test Plan。

退出条件：

1. 每条核心规则至少映射一个测试 ID。
2. 包含组合、边界、失败路径和明确的执行选择器。
3. 无法自动化的验证具有理由和可复核证据。

## Consolidated Planning Gate

`LIGHTWEIGHT` 的 Change Spec 或 `FAST` 的 Change Record 退出前必须包含当前 Profile 模板
要求的全部字段、Approval Envelope 和可机械验证标准。缺失设计或风险信息不能以下游
聊天补充。

## Red Gate

输入：适用的规划产物和测试代码。

证据：定向测试失败，且原因是缺少预期行为，不是编译、环境或依赖错误。

`FULL` 默认必须满足；其他 Profile 只在规划产物声明新增行为测试时适用。失败证据合并为
一份不可覆盖的 RED Run Report。

## Task Execution Contract

Manifest v2 的每个 Task 至少包含：

- `id`、`kind: task|join`、`role`
- `parentTask`、`dependsOn`
- `readScopes`、`writeScopes`
- `status`、`attempt`、`maxAttempts`
- `required`、`approvalMode`、`riskLevel`、`externalActions`、`destructive`、`output`

持久状态只允许 `PENDING | RUNNING | SUCCEEDED | FAILED | BLOCKED | SKIPPED`；`READY`
由调度器推导。终态 `output` 必须包含 `summary`、`changedPaths`、`evidence` 和
`blockers`；`SKIPPED` 还必须记录原因。
Execution、Approval 和 Task 的未知字段必须被拒绝，避免风险或授权字段拼写错误后被静默
忽略。

### Dependency And Delegation

1. ID 唯一；依赖和 parent 必须存在，且两个图都无环。
2. `parentTask` 只表示递归委派层级，不产生执行依赖。
3. 深度不能超过 `execution.maxDepth`；子 Scope 必须是父 Scope 的子集。
4. Join 必须依赖所有直接子 Task，并等待全部依赖终止。
5. Required 分支失败或阻塞时，Join 不得持久化为成功，也不得释放下游。
6. Task 风险不能高于 Approval Envelope；Integration 写 Scope 不能超过依赖 Worker 写
   Scope 的并集。

### Scope

Scope 只允许仓库相对 POSIX 文件路径或末尾带 `/**` 的目录路径。绝对路径、`..`、空路径和
其他 Glob 非法。没有依赖可达关系的 Task 若存在 write/write 或 write/read 重叠，协议校验
失败；有明确传递依赖的重叠 Scope 可串行执行。

### Capacity And Retry

`maxWorkers` 是 Root Coordinator 之外整棵 Agent 树共享的 Worker 数。Ready 槽位等于
effective workers 减去 `RUNNING` Task 数；`serial` 最多选择一个 Task。

`FAILED` 且 `attempt < maxAttempts` 只重试失败分支；耗尽后阻塞其下游，但不阻塞独立
分支。`required=false` 的失败分支进入终态后不阻塞 Join 或 DAG Completion，但其失败证据
必须保留。Coordinator 必须保持已成功结果，不得进行全树重跑。

## Implementation And Integration Gate

输入：当前 Profile 规划产物、适用的 RED 证据。

输出：Worker 结构化结果、源码/测试差异、唯一 Integration Commit。

退出条件：

1. 每个 Worker 只修改被授权 Scope，结果符合 Task `output` Contract。
2. Fan-in 后没有丢失 Required 分支失败或未解决冲突。
3. Manifest 记录非空 `implementationCommit`，当前 HEAD 与之相符。
4. 实现已对 Review Checklist 适用项自检。

## Verification Gate

执行：

```bash
scripts/harness.sh verify <feature>
```

退出条件：

1. Feature 状态为 `IMPLEMENTED`，Integration Commit 与 HEAD 一致。
2. 当前 Profile 的必要规划产物存在。
3. 必要 Harness Task 与测试类全部执行并通过。
4. 一份 Run Report 绑定 Commit、Feature Revision、唯一 Run ID 和聚合证据。

## Review Gate

输入：Manifest、当前 Profile 规划产物、Run Report、Integration Commit Diff。

退出条件：

1. Review Agent 未参与被审查实现。
2. Report 绑定 Feature Revision 与 Integration Commit，覆盖所有适用检查类别。
3. Finding 指向文件、规则或测试 ID，并按严重程度排序。
4. Verdict 为 `APPROVED` 或 `CHANGES_REQUIRED`。
5. 多 Reviewer 汇总不遗漏或降级 P1/P2。

`FULL` 和 `LIGHTWEIGHT` 强制 Review。`FAST` 依据 Change Record 的 `reviewRequired`；
风险不确定或实际 Diff 超过 Record 时强制 Review。

## Completion Gate

只有验证证据和适用的 Review 仍对应当前 Integration Commit，所有 Required Task 已成功或
被明确允许跳过，且没有未解决阻塞项时，Coordinator 才能推进到 `DONE`。
