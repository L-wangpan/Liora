# Harness Parallel Scheduling v1 Feature Spec

## Source

`docs/harness/requests/harness-parallel-scheduling-v1.md`

## Goal

在不绑定具体 AI Runtime 的前提下，让 Harness 能描述、校验并输出可并行执行的
Agent Task Wave，同时减少非 Gate 中间文件，并保持现有 v1 Feature Manifest 可用。

## Rules

### HPS-001 — Manifest Compatibility

1. 现有 `schemaVersion: 1` Manifest 必须继续按 `FULL + legacy sequential` 解释。
2. v1 Manifest 不允许声明 `workflowProfile` 或 `execution`；需要新能力时升级为 v2。
3. v2 Manifest 缺少 `workflowProfile` 时默认 `FULL`，缺少 `execution` 时按串行工作流处理。
4. 模板升级不能批量改写历史 Manifest。

### HPS-002 — Workflow Profiles

1. `FULL` 保持 v2 现有完整 Gate 和产物。
2. `LIGHTWEIGHT` 用一个 Change Spec 合并 Request、Spec、Architecture 和 Test Plan，
   但仍要求验证与独立 Review。
3. `FAST` 仅用于无产品或架构行为变化、低风险、可逆且可机械验证的操作；它使用一个
   Change Record。源码行为、依赖或版本、权限或安全、持久数据、协议或治理规则变化
   必须升级为 `LIGHTWEIGHT` 或 `FULL`。
4. 本 Feature 修改 Harness 治理，必须使用 `FULL`。

### HPS-003 — Execution DAG

v2 Manifest 可声明 `execution`：

- `strategy`: `serial | parallel`
- `maxWorkers`: `1..3`，表示 Root Coordinator 之外全树共享的 Worker 数
- `maxDepth`: `0..2`
- `approval`: 包含 `mode=INHERIT_FEATURE_PLAN`、`scopeRevision`、
  `inheritToDescendants`、获批 `readScopes/writeScopes`、`externalActions`、
  `riskLevel` 和 `destructiveActionsAllowed`
- `tasks`: Task 数组

每个 Task 至少包含：

- `id`、`kind=task|join`、`role`
- `parentTask`、`dependsOn`
- `readScopes`、`writeScopes`
- `status`
- `attempt`、`maxAttempts`
- `required`
- `approvalMode=INHERIT|EXPLICIT_REQUIRED`
- `riskLevel=LOW|MEDIUM|HIGH`
- `externalActions`、`destructive`
- `output`

`parentTask` 只表示递归委派层级，不产生隐式执行依赖；执行顺序只由 `dependsOn` 决定。

### HPS-004 — Status And Join

1. 持久状态为 `PENDING | RUNNING | SUCCEEDED | FAILED | BLOCKED | SKIPPED`；
   `READY` 只由调度器推导。
2. `join` 必须依赖其所有直接子 Task。
3. Join 只有在依赖全部终止后才 Ready；Required 分支失败或阻塞时只能汇总为阻塞，
   不能把失败包装成通过。
4. `SUCCEEDED | FAILED | BLOCKED | SKIPPED` 必须有结构化 `output`；
   `SKIPPED` 必须记录原因。

### HPS-005 — Recursive Delegation

1. 只有存在至少两个真正独立分支，且能缩短关键路径时才拆分。
2. 子 Task 的读写 Scope 必须是父 Task Scope 的子集，深度不得超过 `maxDepth`。
3. 禁止把同一串行工作按 A→B→C 逐级转交制造假并行。
4. `maxWorkers` 在整棵 Agent 树共享，不按每层重新计算。
5. 叶子 Agent 返回结构化结果，由父级 fan-in；每个 Gate 只保留一份持久证据。

### HPS-006 — Authorization

1. Workflow Coordinator 是 Feature Gate owner；Task 的 `role` 是 Worker 的局部授权。
2. Worker 实际权限是 Role 权限、Task Scope、Human Approval Envelope 三者的交集。
3. Human Approval 可继承到既有 Task 和范围内子 Task。
4. 扩大文件范围、外部系统、破坏性动作、目标、风险或 Profile 时，Task 必须变为
   `EXPLICIT_REQUIRED` 并暂停。
5. `approval.scopeRevision` 必须匹配 Feature `revision`，否则不能调度。
6. Validator 必须机械校验每个 Task 的 Scope/Action 位于 Approval Envelope 内，写入
   Scope 还必须位于 Role 的最大写权限内。
7. Task 风险不能高于 Approval Envelope；Feature 产物型 Role 只能写当前 Feature 的路径，
   Integration Role 只能写依赖 Worker 写 Scope 的并集。
8. Workflow Coordinator 是 Feature Manifest 唯一写者。FAST Change Executor 可写
   Approval Envelope 内的精确安全文件，但目录级 Scope、Harness 治理、Gradle/版本、
   Build Logic 和 Android Manifest 必须升级 Profile。

### HPS-007 — Scope Safety

1. Scope 只允许仓库相对 POSIX 文件路径或末尾带 `/**` 的目录路径。
2. 禁止绝对路径、`..`、空路径及其他 Glob。
3. 没有依赖可达关系的 Task 若存在 write/write 或 write/read Scope 重叠，协议校验失败。
4. 有明确传递依赖的 Task 可使用重叠 Scope，因为它们不会并行。

### HPS-008 — Deterministic Scheduling

1. 调度器是 Python 标准库脚本；`protocol` 与 `schedule` 复用同一个校验器。
2. `scripts/harness.sh schedule <feature>` 只校验并输出 JSON Wave，不修改 Manifest、
   不启动 Agent。
3. 可用槽位为 effective workers 减去 `RUNNING` Task 数；`serial` 策略最多输出一个。
4. Candidate 按下游最长关键路径降序、Task ID 升序排列。
5. Wave 不得和 RUNNING 或本 Wave 已选 Task 产生 Scope 冲突。
6. 输出必须区分 `READY | RUNNING | BLOCKED | COMPLETE | NO_EXECUTION_PLAN`。

### HPS-009 — Local Retry

1. `FAILED` 且 `attempt < maxAttempts` 时输出 `RETRY`，只重跑失败分支。
2. 已成功且独立的分支不得重跑。
3. 失败耗尽后，依赖它的 Task 不得执行；其他独立 Ready Task 仍可执行。

### HPS-010 — Review Independence

1. 所有 Worker 输出先汇入唯一 Integration Commit，Verify 和 Review 只绑定该 Commit。
2. 实现参与者不能裁决最终 Review Verdict。
3. 多 Reviewer 结果可机械汇总，但 P1/P2 不能由 Coordinator 静默降级。

## Acceptance Criteria

1. 新调度器通过合法性、兼容性、并发、冲突、Join、重试与确定性测试。
2. `scripts/harness.sh protocol` 同时接受历史 v1 Manifest 和合法 v2 Manifest。
3. `scripts/harness.sh schedule harness-parallel-scheduling-v1` 输出 JSON Ready Wave。
4. `verify` 能按 Profile 选择必要产物并支持 scheduler test task。
5. 文档明确 Profile、授权继承、递归拆分、Gate Evidence 和独立 Review 规则。
