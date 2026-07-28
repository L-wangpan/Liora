# Workflow

Liora Harness v4 把 Feature Gate 状态机与可选的 Task Execution DAG 分层。角色可以由
不同 AI 编码 Agent、人类或脚本承担；Gate、授权和交接规则不依赖具体 Runtime。

## Direct Execution

Harness 不要求开始任务或扩大 Task Scope 时等待人工确认。Agent 依据用户请求、
Feature Contract、Role 与 Task Scope 直接执行。`riskLevel`、`externalActions` 和
`destructive` 是 Review 元数据；危险操作仍受运行环境自身的安全策略约束。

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

唯一 Feature Plan 在不同章节中承载 Intent、规则、架构设计和测试映射；RED、Verification
和独立 Review 仍保存为独立、不可覆盖的 Evidence。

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

一份精简 Feature Plan 合并意图、范围、设计决策、验收规则和测试计划。若实施中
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

一份最小 Feature Plan 记录意图、精确范围、回滚方式、验证命令和 Review 风险判定。涉及
源码行为、依赖或版本、权限或安全、持久数据、协议或治理规则时必须升级为
`LIGHTWEIGHT` 或 `FULL`。Review 判定为 required 时走 `APPROVED` 后再 `DONE`。

## Failure And Rework

```text
RED_CONFIRMED -- 测试意外通过 ------> TEST_READY
IMPLEMENTED   -- 验证失败并修复 ----> IMPLEMENTED（原子绑定新的 implementationCommit）
VERIFIED      -- 审查发现问题 ------> CHANGES_REQUIRED
CHANGES_REQUIRED -- 修复实现 -------> IMPLEMENTED
CHANGES_REQUIRED -- 上游定义有误 ---> 当前 Profile 的规划状态
任意状态      -- 外部阻塞 ----------> BLOCKED
BLOCKED       -- 阻塞解除 ----------> previousStatus
```

规划状态在 `FULL` 为 `SPEC_READY` 或 `TEST_READY`，在 `LIGHTWEIGHT/FAST` 为
`CHANGE_READY`。Profile 升级会使下游证据失效，必须增加 `revision`。

## Transition Rules

1. 每个 Feature 只有一个 Manifest；schema v3 位于
   `docs/harness/features/<feature>/manifest.json`，schema v1/v2 可继续使用平铺路径。
2. 只有 Root Workflow Coordinator 可以修改 Feature `status`、`previousStatus`、
   `currentRole`、`revision`、产物引用、`control` 与 Task 状态。Root 表示 Agent 编排树的
   控制面根节点；被编排的 Worker 仍严格受自身 Role 与 Task Scope 约束。
3. Coordinator 只能在当前 Profile 的退出 Gate 满足后推进状态。
4. 内容作者不得把自己的工作标记为通过，也不得裁决最终 Review。
5. 上游语义变化会使下游产物失效；必须回退状态并增加 `revision`。
6. RED、验证和审查必须绑定 Feature Revision 与 Git Commit。
7. 历史 Manifest v1 保持 `FULL + legacy sequential`；v2/v3 可以声明 Profile 或
   Execution DAG。

strict Feature 使用下列稳定入口。`validate-feature` 只校验；`transition` 和 `complete` 先在
内存中验证 source→target，再原子替换 Manifest；期望源状态和 Revision 防止陈旧写入。

```bash
scripts/harness.sh validate-feature <feature> [--phase protocol|verify|review|complete]
scripts/harness.sh transition <feature> <target> --expected-status <status> --expected-revision <revision> --role <role> [--evidence <sidecar>] [--implementation-commit <40hex>] [--dry-run]
scripts/harness.sh complete <feature> --expected-status <status> --expected-revision <revision> [--dry-run]
scripts/harness.sh doctor
```

`doctor` 是只读诊断。`scripts/harness.sh ci-validate <base-commit> <head-commit>` 对 Git 快照
执行 Base→Head 转换和治理绑定校验；历史 active schema-v3 缺 `control` 只允许保守地保持原
状态或进入带显式 blocker 的 `BLOCKED`，并清空旧 Evidence。所有 Shell 入口都从脚本物理
路径定位仓库根，不依赖调用者 CWD。

Validator 能机械检查已声明的 Profile 转换是否合法、Revision 是否增加、旧 Evidence 是否
清空；它不能从 Diff 语义自动证明“本次变化是否本应升级 Profile”。触发条件判断必须由
规划者声明，并由独立 Review 复核。

## Task Execution DAG

Manifest v2/v3 可选声明 `execution`。缺少该字段时仍按所选 Profile 串行执行。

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
- `BLOCKED`：依赖、失败或外部条件阻塞；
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

- schema v3：Product、Architecture、Test Worker 返回结构化结论，由 `plan-integrator`
  fan-in 到唯一 `plan.md`；串行时也只更新这一个 Plan。
- schema v1/v2：继续使用各自历史 Profile 规划产物，不要求迁移。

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
UI Feature 还执行 `screenshot-test`：机器检查 PNG 与 hierarchy 的尺寸、边界、对齐和重叠，
Harness Runner 将 Scenario 证据索引汇入 Verification Run Report。
Verify 在命令执行前将声明 Scope 内的当前内容与 `implementationCommit` 对账，并把 Commit
Tree 与检查 Scope 写入 schema v2 Run Sidecar；所有 Gate 命令在该 Commit 的隔离 detached
snapshot 中运行，只 overlay 已机械验证的目标 Manifest 控制转换。snapshot 仅桥接安全、
唯一且绝对的 Android `sdk.dir`；不会复制 `local.properties` 的其他属性或 secrets。Secrets
必须使用显式环境变量或 Gradle 安全配置。Review 返工必须先创建新的 Integration Commit，
再用同一次 `CHANGES_REQUIRED -> IMPLEMENTED` 原子转换绑定它并清空旧下游证据。首次实现也
必须在 `RED_CONFIRMED -> IMPLEMENTED` 时原子绑定当前 HEAD，不能先手工写入 Manifest。
若 Verify 失败，Feature 保持 `IMPLEMENTED`；修复必须形成新的 Integration Commit，再通过
`IMPLEMENTED -> IMPLEMENTED` 重试转换原子替换 `implementationCommit`。该自转换只用于
失败后的实现重试，不生成成功 Verify Evidence，也不跳过后续 Verify 与 Review。

活动 schema v1/v2 保持 Legacy Artifact/Verify 路径，不进入 strict 状态不变量。CI 中新建
schema v3 Bundle 必须从 canonical revision 1 `INTENT` 开始；唯一例外是所有当前 Gate、Git
ancestry、Feature/Task Diff 都可验证的 `DONE` completed import。Plan 与 Screenshot Plan 的
改动必须伴随同 Bundle 的 revisioned planning/rework Manifest 转换。

### Review And Completion

`FULL`、`LIGHTWEIGHT` 必须由未参与实现 Context 的 Review Agent 独立审查。仓库为 `SOLO`
时允许同一开发者使用独立 Review Context；`TEAM` 还要求 Reviewer Git 作者未参与实现。`FAST` 按 Change
Record 的 Review 判定执行；任一风险不确定时默认需要 Review。多个 Reviewer 结果可机械
汇总，但 P1/P2 不能由 Coordinator 静默降级。

UI Feature 的独立 Review 必须打开所有 Screenshot Scenario，检查截断、错位、重叠、
裁切与系统栏；不能只引用 `screenshot-test` 的退出码。

只有验证和适用的 Review 都仍绑定当前 Integration Commit，且没有阻塞项时，Coordinator
才能推进到 `DONE`。

## CI And Merge Policy

CI 是控制面强制点:`ci-validate` 逐 commit 链式校验相邻状态转换,一次 PR 可含多个合法边;
`verify-changed` 对变更且已实现的严格 Feature 在其 `implementationCommit` 快照中真跑 `verify`。
链式校验依赖线性历史,**禁止 squash 合并**(用 merge commit 或 rebase 保留逐 commit 历史)。
`contractVersion 2` 的 Feature 额外绑定 `docs/harness/policy.json` 的 `SOLO | TEAM` 模式：
implementers 覆盖 Git 实现作者，Review Context 必须独立，TEAM 还要求 Reviewer Git 作者独立。
