# Workflow

Liora Harness v3 把 Feature Gate 状态机与可选的 Task Execution DAG 分层。角色可以由
不同 AI 编码 Agent、人类或脚本承担；Gate、授权和交接规则不依赖具体 Runtime。

## Human Approval Gate

任何 Profile 在读取工程、运行命令或修改文件前，都必须先向用户说明目标、范围、主要
动作、风险和验证方式，并等待明确确认。确认形成 Feature Approval Envelope：

- 目标、Profile 和风险级别；
- 允许的仓库读写 Scope；
- 允许接触的外部系统和动作；
- 是否允许破坏性动作；
- 当前 Feature `revision`。

后代 Task 可以继承该批准，但不能扩大 Envelope。目标、Profile、文件范围、外部系统、
破坏性动作或风险扩大时，必须暂停并重新取得明确批准。
调度器机械检查 Task Scope/Action 是 Envelope 子集，并检查写 Scope 没有超过 Role 的
最大写权限，也检查 Task 风险没有高于 Envelope。产物型 Role 绑定当前 Feature，
Integration 写入绑定依赖 Worker Scope 并集。

## Workflow Profiles

### FULL

用于产品行为、架构、Harness 治理、安全、权限、依赖、持久数据和高风险变化。

```text
INTENT
  -> REQUEST_READY
  -> SPEC_READY
  -> TEST_READY
  -> RED_CONFIRMED
  -> IMPLEMENTED
  -> VERIFIED
  -> APPROVED
  -> DONE
```

保留 Product Request、Feature Spec、必要的 Architecture Note、Test Plan、RED Run
Report、Verification Run Report 和独立 Review Report。

### LIGHTWEIGHT

用于范围清晰、中低风险、仍需实现和独立审查，但完整 Request/Spec/Test Plan 拆分没有
额外价值的变化。

```text
INTENT
  -> CHANGE_READY
  -> IMPLEMENTED
  -> VERIFIED
  -> APPROVED
  -> DONE
```

一份 Change Spec 合并意图、范围、设计决策、验收规则、测试计划和批准范围。若实施中
出现架构、安全、权限、依赖、持久数据或重大行为决策，升级为 `FULL` 并增加 `revision`。

### FAST

只用于无产品或架构行为变化、低风险、可逆并且可机械验证的操作，例如范围明确的格式化、
生成物刷新或无语义重命名。

```text
INTENT
  -> CHANGE_READY
  -> IMPLEMENTED
  -> VERIFIED
  -> DONE
```

一份 Change Record 记录意图、精确范围、回滚方式、验证命令和 Review 风险判定。涉及
源码行为、依赖或版本、权限或安全、持久数据、协议或治理规则时必须升级为
`LIGHTWEIGHT` 或 `FULL`。Review 判定为 required 时走 `APPROVED` 后再 `DONE`。

## Failure And Rework

```text
RED_CONFIRMED -- 测试意外通过 ------> TEST_READY
IMPLEMENTED   -- 验证失败 ----------> IMPLEMENTED
VERIFIED      -- 审查发现问题 ------> CHANGES_REQUIRED
CHANGES_REQUIRED -- 修复实现 -------> IMPLEMENTED
CHANGES_REQUIRED -- 上游定义有误 ---> 当前 Profile 的规划状态
任意状态      -- 外部阻塞 ----------> BLOCKED
BLOCKED       -- 阻塞解除 ----------> previousStatus
```

规划状态在 `FULL` 为 `SPEC_READY` 或 `TEST_READY`，在 `LIGHTWEIGHT/FAST` 为
`CHANGE_READY`。Profile 升级会使下游证据失效，必须增加 `revision`。

## Transition Rules

1. `docs/harness/features/<feature>.json` 是唯一控制面状态源。
2. 只有 Root Workflow Coordinator 可以修改 Feature `status`、`previousStatus`、
   `currentRole`、`revision`、产物引用与 Task 状态。
3. Coordinator 只能在当前 Profile 的退出 Gate 满足后推进状态。
4. 内容作者不得把自己的工作标记为通过，也不得裁决最终 Review。
5. 上游语义或 Approval Envelope 变化会使下游产物失效；必须回退状态并增加
   `revision`。
6. RED、验证和审查必须绑定 Feature Revision 与 Git Commit。
7. 历史 Manifest v1 保持 `FULL + legacy sequential`；只有 v2 可以声明 Profile 或
   Execution DAG。

## Task Execution DAG

Manifest v2 可选声明 `execution`。缺少该字段时仍按所选 Profile 串行执行。

### Fan-out

只有同时满足下列条件才拆 Task：

1. 存在至少两个无依赖、Scope 可证明不冲突的分支；
2. 并行能够缩短关键路径；
3. 每个分支有明确局部 Role、输入、Scope 和结构化输出；
4. 全树不超过 `maxWorkers`，委派深度不超过 `maxDepth`。

`parentTask` 只表示委派层级，不产生执行依赖；执行顺序只由 `dependsOn` 决定。禁止将
本来串行的 A→B→C 逐层转交以制造假并行。若一个子 Agent 内仍有多个独立分支，应在
剩余 Worker 和深度允许时继续 fan-out。

### Scheduling

`scripts/harness.sh schedule <feature>` 复用 `protocol` 的校验逻辑，并只输出 JSON：

- `READY`：当前有无冲突 Task Wave；
- `RUNNING`：槽位已占用或仍有工作进行；
- `BLOCKED`：审批、依赖或失败阻塞；
- `COMPLETE`：所有必要 Task 已成功或允许跳过；
- `NO_EXECUTION_PLAN`：按 Profile 的串行 Gate 工作流执行。

Candidate 按下游最长关键路径降序、Task ID 升序排列。`serial` 策略最多返回一个 Task；
`parallel` 受全树共享 `maxWorkers` 限制。Wave 不得与 `RUNNING` Task 或同一 Wave 中已选
Task 发生 write/write 或 write/read 冲突。

### Fan-in And Retry

Join 必须显式依赖其所有直接子 Task，只在依赖全部终止后 Ready。Required 分支失败或
阻塞时，Join 只能汇总为阻塞，不能包装成成功或释放下游。Optional 分支终态失败保留
证据但不阻塞 Join 或最终 Completion。

`FAILED` 且 `attempt < maxAttempts` 的分支以 `RETRY` 局部重跑；已成功的独立分支不重跑。
重试耗尽会阻塞依赖链，但不阻塞其他独立 Ready 分支。叶子结果由父级或 Coordinator
合并，每个 Gate 只保留一份持久证据。

## Profile Stages

### Planning

- `FULL`：Product Planner、Architecture、Test Designer 分别完成 Request、Spec/Architecture
  和 Test Plan。
- `LIGHTWEIGHT`：Change Planner 完成 Change Spec。
- `FAST`：Change Executor 先完成 Change Record，并证明符合 FAST 资格。

### Test First

`FULL` 默认要求 Red Gate。其他 Profile 只有在 Change Spec/Record 明确要求新增行为测试时
才使用 Red Gate；不能通过降级 Profile 绕过本应存在的 RED 证据。

### Implementation And Integration

Worker 只能修改自身 Task Scope。所有 Worker 输出先汇入唯一 Integration Commit，Verify
和 Review 只绑定该 Commit。

### Verification

Harness Runner 执行：

```bash
scripts/harness.sh verify <feature>
```

Verify 按 Profile 检查必要规划产物，并执行 Manifest 声明的 Harness Task 和测试类。

### Review And Completion

`FULL`、`LIGHTWEIGHT` 必须由未参与实现的 Review Agent 独立审查。`FAST` 按 Change
Record 的 Review 判定执行；任一风险不确定时默认需要 Review。多个 Reviewer 结果可机械
汇总，但 P1/P2 不能由 Coordinator 静默降级。

只有验证和适用的 Review 都仍绑定当前 Integration Commit，且没有阻塞项时，Coordinator
才能推进到 `DONE`。
