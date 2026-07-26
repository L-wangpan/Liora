# Contracts

门禁契约定义输入、允许写入、证据和退出条件。所有 Agent 都必须先阅读
`HARNESS.md`、目标 Feature Manifest 和其引用的规划产物。

## Universal Contract

1. 不依赖聊天上下文作为唯一交接方式。
2. 实际写入权限是 Role 与 Task Scope 的交集。
3. 假设、失败和未解决问题进入当前 Gate 的聚合产物。
4. Run/Review Report 不覆盖；每次执行使用新 ID。
5. 不修改上游产物来掩盖下游失败。
6. 内容作者不能审批自己的产物；实现参与者不能裁决最终 Review。
7. Android 实现遵守 `docs/harness/architecture/android-architecture.md`。
8. 一个 Gate 保留一份聚合证据，不要求每个中间 Agent 创建文件。

## Execution Boundary Contract

Harness 不设置人工确认或 Approval Envelope。Agent 可直接执行 Task。Validator 机械检查
Task 写 Scope 是 Role 最大写权限的子集；Feature Manifest 路径只允许 Workflow
Coordinator 写入。`riskLevel`、`externalActions` 和 `destructive` 必须记录并接受类型
校验，但不产生确认等待。

## Profile Contract

schema v3 的三个 Profile 都只要求 `artifacts.plan`。Plan 必须包含 Intent、Scope、Execution
Boundaries、Rules、Architecture And Design、Risks And Compatibility、Test And Verification、
Rollback 和 Result；不适用内容写明 N/A。Profile 只改变内容深度和 Gate：

### FULL

Plan 必须完整覆盖产品、规则、架构和测试决策。默认要求 RED、Verification 和独立 Review。

### LIGHTWEIGHT

Plan 可精简，但必须保留所有必填章节。必须 Verification 和独立 Review。出现 FULL 触发条件时停止，
升级 Profile、增加 `revision`，并使旧的下游证据失效。

### FAST

Plan 可为最小记录。只允许无产品或架构行为变化、低风险、可逆且可机械验证的操作。
Plan 必须给出 `reviewRequired` 判定及理由；风险不确定时取 `true`。

上述单 Plan Contract 适用于 schema v3。历史 `schemaVersion: 1/2` 保留原 Request/Spec/
Test Plan、Change Spec 或 Change Record Contract；v1 按 FULL 串行执行，v2 缺少
`workflowProfile` 时默认 FULL。

## Legacy v1/v2 FULL Planning Gates

以下拆分 Gate 仅描述历史 schema v1/v2。schema v3 的专业角色结论由 Plan Integrator 合并到
一个 Feature Plan，但仍按相同退出条件检查章节内容。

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
4. 触达 UI 的 Feature 具有 Screenshot Plan，覆盖 `compact` 与 `large-font` Profile，
   每个场景声明截图、UI hierarchy 和几何断言。

## Consolidated Planning Gate

schema v3 的 Feature Plan 退出前必须包含全部必填章节、执行边界和可机械验证标准；历史
schema v2 的 `LIGHTWEIGHT` Change Spec 或 `FAST` Change Record 保持同等要求。缺失设计或
风险信息不能以下游聊天补充。

## Red Gate

输入：适用的规划产物和测试代码。

证据：定向测试失败，且原因是缺少预期行为，不是编译、环境或依赖错误。

`FULL` 默认必须满足；其他 Profile 只在规划产物声明新增行为测试时适用。失败证据合并为
一份不可覆盖的 RED Run Report。

## Task Execution Contract

Manifest v2/v3 的每个 Task 至少包含：

- `id`、`kind: task|join`、`role`
- `parentTask`、`dependsOn`
- `readScopes`、`writeScopes`
- `status`、`attempt`、`maxAttempts`
- `required`、`riskLevel`、`externalActions`、`destructive`、`output`

持久状态只允许 `PENDING | RUNNING | SUCCEEDED | FAILED | BLOCKED | SKIPPED`；`READY`
由调度器推导。终态 `output` 必须包含 `summary`、`changedPaths`、`evidence` 和
`blockers`；`SKIPPED` 还必须记录原因。
Execution 和 Task 的未知字段必须被拒绝。历史 v2 的 `execution.approval` 与
Task `approvalMode` 作为 deprecated 字段接受并忽略，不再具有授权或阻塞语义。

### Dependency And Delegation

1. ID 唯一；依赖和 parent 必须存在，且两个图都无环。
2. `parentTask` 只表示递归委派层级，不产生执行依赖。
3. 深度不能超过 `execution.maxDepth`；子 Scope 必须是父 Scope 的子集。
4. Join 必须依赖所有直接子 Task，并等待全部依赖终止。
5. Required 分支失败或阻塞时，Join 不得持久化为成功，也不得释放下游。
6. Integration 写 Scope 不能超过依赖 Worker 写 Scope 的并集。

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
2. Manifest 声明的必要规划产物存在；schema v3 Plan 的必填章节完整。
3. 必要 Harness Task 与测试类全部执行并通过。
4. 一份 Run Report 绑定 Commit、Feature Revision、唯一 Run ID 和聚合证据。
5. `uiChange: true` 时，`screenshot-test` 校验全部 Screenshot Scenario；Run Report 建立
   Scenario 到 PNG、hierarchy 与命令结果的证据索引。

### Screenshot Evidence Contract

1. Schema v2/v3 UI Feature 在 `verification` 中声明 `uiChange: true`、Screenshot Plan 路径、
   `screenshotRunId`，并把 `screenshot-test` 加入 `requiredHarnessTasks`；Verify 在信任 Task
   列表前无条件校验这些声明，缺省 `uiChange: false` 兼容历史清单。
2. Plan 必须覆盖紧凑屏和大字体。schema v3 证据位于
   `docs/harness/features/<feature>/evidence/screenshots/<run-id>/`；schema v2 保持旧
   `docs/harness/screenshots/<feature>/<run-id>/` 路径。
3. 自动 Gate 检查 PNG 尺寸、hierarchy 视口边界、必需元素、对齐和禁止重叠。
4. 自动 Gate 通过后，独立 Review 仍须查看实际图片并判断文本/图标截断、视觉对齐、
   非预期重叠、裁切和系统栏遮挡。
5. 非 UI 变更使用 `uiChange: false` 与 `screenshotPlan: null`，不生成占位截图。
6. 每个 Scenario 使用唯一 PNG/XML 文件名；证据目录包含 `evidence.json`，其 Feature、Run ID
   和 Source Commit 必须与 Manifest 一致。Plan 与证据路径不得包含或经过符号链接。

## Review Gate

输入：Manifest、当前 Profile 规划产物、Run Report、Integration Commit Diff。

退出条件：

1. Review Agent 未参与被审查实现。
2. Report 绑定 Feature Revision 与 Integration Commit，覆盖所有适用检查类别。
3. Finding 指向文件、规则或测试 ID，并按严重程度排序。
4. Verdict 为 `APPROVED` 或 `CHANGES_REQUIRED`。
5. 多 Reviewer 汇总不遗漏或降级 P1/P2。
6. UI Feature 的 Report 包含 Visual Layout & Screenshot 结论；缺场景或无法查看的图片视为
   `CHANGES_REQUIRED`。

`FULL` 和 `LIGHTWEIGHT` 强制 Review。schema v3 `FAST` 依据 Feature Plan 的
`reviewRequired`，历史 schema v2 依据 Change Record；风险不确定或实际 Diff 超过规划记录
时强制 Review。

## Completion Gate

只有验证证据和适用的 Review 仍对应当前 Integration Commit，所有 Required Task 已成功或
被明确允许跳过，且没有未解决阻塞项时，Coordinator 才能推进到 `DONE`。
