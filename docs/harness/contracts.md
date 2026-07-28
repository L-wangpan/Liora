# Contracts

门禁契约定义输入、允许写入、证据和退出条件。所有 Agent 都必须先阅读
`HARNESS.md`、目标 Feature Manifest 和其引用的规划产物。

## Universal Contract

1. 不依赖聊天上下文作为唯一交接方式。
2. 实际写入权限是 Role 与 Task Scope 的交集。
3. 假设、失败和未解决问题进入当前 Gate 的聚合产物。
4. Run/Review Report 不覆盖；每次执行使用新 ID。
5. 不修改上游产物来掩盖下游失败。
6. 实现 Context 不能裁决最终 Review；`SOLO` 可由同一开发者在独立 Review Context 中审查，
   `TEAM` 还要求不同开发者。
7. Android 实现遵守 `docs/harness/architecture/android-architecture.md`。
8. 一个 Gate 保留一份聚合证据，不要求每个中间 Agent 创建文件。

## Execution Boundary Contract

Harness 不设置人工确认或 Approval Envelope。Agent 可直接执行 Task。Validator 机械检查
Task 写 Scope 是 Role 最大写权限的子集；Feature Manifest 路径只允许 Workflow
Coordinator 写入。`riskLevel`、`externalActions` 和 `destructive` 必须记录并接受类型
校验，但不产生确认等待。

## Strict Control Contract

新建和非 `DONE` schema v3 Feature 必须声明 `control.contractVersion: 1 | 2`、安全且不重复的
`writeScopes`、布尔 `reviewRequired`、非空 `implementers`，以及 `red|verify|review`
Evidence Sidecar 引用。缺少 `control` 的历史 `DONE` Feature 是 `LEGACY_FROZEN`，可以读取
但不能转换。Harness Maintainer 维护协议实现；只有 Workflow Coordinator 可以写 Manifest
控制字段，只有 Harness Runner / Review Agent 可以写对应 Gate Evidence。

```bash
scripts/harness.sh validate-feature <feature> [--phase protocol|verify|review|complete]
scripts/harness.sh transition <feature> <target> --expected-status <status> --expected-revision <revision> --role <role> [--evidence <sidecar>] [--implementation-commit <40hex>] [--dry-run]
scripts/harness.sh complete <feature> --expected-status <status> --expected-revision <revision> [--dry-run]
```

转换命令必须复用统一控制模块，在 per-Manifest 锁内重新读取并校验完整候选对象，再以
原子写替换 Manifest，并 fsync 文件和父目录。失败和 `--dry-run` 不得留下部分写入；两个
相同期望源状态/Revision 的竞争者只能一个成功。`RED_CONFIRMED -> IMPLEMENTED` 和
`CHANGES_REQUIRED -> IMPLEMENTED` 必须通过 `--implementation-commit` 在同一次转换中绑定
一个存在、从 Base 可达、等于当前 HEAD 且满足 Feature/Task Diff Scope 的 Commit；返工 Commit
还必须不同于被拒绝 Commit，并清空旧 Verify/Review。
锁持有期间，从 filesystem root 到 repository root、`docs/harness/features` 和 Feature Bundle
的每一级 canonical 目录项都必须持续指向最初打开的 inode；锁后、替换前、写入后和返回前
逐级通过 retained dirfd chain 复验。任意祖先的 rename、replacement、deletion 或 symlink
substitution 一律失败，写后发现漂移也不得报告成功。
CLI 显式 Manifest 参数必须位于调用者给定的 `--root` 内；绝对路径、`..` 或 symlink 不能把
`transition` / `complete` 重定向到其他仓库。

## Mechanical Guarantees And Attestations

Harness 机械保证声明格式、状态转换、Revision 失效、路径与 Scope、真实 Git Diff、Sidecar
绑定和 declared identity consistency。contractVersion 1 保留 Reviewer/Implementer ID 分离；
contractVersion 2 按 Feature 绑定的协作模式校验 Git 作者与 Review Context。这不证明外部
身份或 Context 的真实性。

Profile 转换校验只能证明声明的 source→target、Revision 与 Evidence 清理一致。某项实际
变化是否在语义上触发 FULL/LIGHTWEIGHT 升级仍是规划者 attestation，并由独立 Review
复核；不能把机械一致性描述为对该语义判断的证明。

活动 schema v1/v2 使用 `LEGACY_COMPATIBLE` 路径，保留原 Artifact、状态和 Verify Contract；
strict 状态不变量只适用于 schema v3。无 `control` 的历史 `DONE` 仍是只读
`LEGACY_FROZEN`，不能借兼容路径恢复转换。

CI 新增 schema v3 Bundle 只接受 revision 1 的 canonical `INTENT`（无 Implementation、Gate
Evidence、latest Run/Review 或 Screenshot Run 绑定），或窄化的 completed strict import。
completed import 必须是 `DONE`、Feature Base 等于 CI Base、Implementation 可达 CI Head，且
当前 RED/Verify/Review、Feature Diff 与 Task Diff 全部通过 strict 校验。Plan 或 Screenshot
Plan 属于 Revision-bound Bundle Artifact：单独改写失败，已有 Bundle 必须随合法的 revisioned
planning/rework Manifest 转换更新；Evidence-only 新增仍按 append-only 处理。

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

Run Report 与同 Stem `.meta.json` 只能由 Harness Runner 创建。Sidecar 必须包含准确的
Feature、Revision、Gate、Run ID、Status、Source Commit、Report 路径、命令与 Required
Test Classes；Manifest `control.evidence.red|verify` 引用 Sidecar，`artifacts.latestRun`
引用 Sidecar 对应 Markdown。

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
其他 Glob 非法。Scope 必须使用 canonical 拼写；重复 `/`、`.` 路径组件和尾随 `/` 会被
直接拒绝，Validator 不得先归一化再进行受保护路径或 Role 比较。没有依赖可达关系的 Task
若存在 write/write 或 write/read 重叠，协议校验失败；有明确传递依赖的重叠 Scope 可串行
执行。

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
5. 有 Execution DAG 时，Integration Diff 的覆盖只取 `SUCCEEDED` Task 已验证的真实 Diff
   路径并集；空 Diff、缺少 Commit provenance 或仅声明宽 Scope 的 Task 不能覆盖其他改动。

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
6. 执行首个 Gate 命令前，声明 Scope 内的 tracked、dirty、mode 和全部 untracked 内容（不受
   ignore/exclude 配置影响）必须与 `implementationCommit` 一致；只允许目标 Manifest 的合法
   控制转换、精确持久锁和目标 Bundle 新增 regular、无 symlink Evidence。所有 Gate 命令在
   该 Commit 的隔离 detached snapshot 中运行。新 Verify Sidecar 使用 schema v2 记录 Source
   Commit、Git Tree 与已检查 Scope。
   snapshot 只可从 regular、无 symlink 的 Coordinator `local.properties` 读取唯一、绝对且
   存在的 `sdk.dir`，并写入仅含该 locator 的临时配置；不得复制 API Key 或其他本机属性。
   没有该文件时，显式 `ANDROID_HOME` / `ANDROID_SDK_ROOT` 环境保持继承。
7. Verify 的每个命令条目必须精确包含 `argv`、`startedAt`、`finishedAt`、`exitCode`、
   `stdout`、`stderr`；顶层 `PASSED` 时所有 `exitCode` 必须为零。
   `finishedAt` 不得早于 `startedAt`。
8. Required Test Class 只有至少一个本次执行且未 skipped 的 testcase 才算满足；suite 的
   `tests`、`failures`、`errors` 以及出现时的 `skipped` 必须是合法数字。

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

Review Report 与同 Stem `.meta.json` 只能由独立 Review Agent 创建。Sidecar 必须包含
Feature、Revision、Review ID、Verdict、Reviewer ID、Reviewed Commit、Implementation
Participants 与 Report 路径；Manifest 的 Sidecar 和 Markdown 引用必须一致。

`FULL` 和 `LIGHTWEIGHT` 强制 Review。schema v3 `FAST` 依据 Feature Plan 的
`reviewRequired`，历史 schema v2 依据 Change Record；风险不确定或实际 Diff 超过规划记录
时强制 Review。

## Completion Gate

只有验证证据和适用的 Review 仍对应当前 Integration Commit，所有 Required Task 已成功或
被明确允许跳过，且没有未解决阻塞项时，Coordinator 才能推进到 `DONE`。

## CI Enforcement And Merge Policy

CI(`.github/workflows/harness.yml`)是控制面的强制点,依次执行 `protocol`、`control-test`、
`scheduler-test`、`screenshot-validator-test`、`ci-validate <base> <head>` 和
`verify-changed <base> <head>`。`verify-changed` 会对本次范围内变更且 `IMPLEMENTED` 及以后的
严格 Feature 在其 `implementationCommit` 快照中**真跑** `verify`,不信任已提交的证据文件。

`ci-validate` 逐 commit 校验每个变更 Manifest 的相邻状态转换,因此一次 PR 可以合法推进多个
状态边。该链式校验依赖线性、可逐 commit 追溯的历史:**合并必须保留线性历史(merge commit
或 rebase),禁止 squash**;squash 会把逐 commit 转换塌缩成一次跨多边的跳变而被拒。必须在
仓库 Branch Protection 中要求 `Validate Harness` check、Require linear history 并禁止直接 push,
否则以上强制仍是自愿的。

## Collaboration Policy And contractVersion 2

`docs/harness/policy.json` 以精确 schema 声明仓库当前 `collaborationMode: SOLO | TEAM`。
contractVersion 2 Feature 必须把该模式绑定到 `control.collaborationMode`，并声明非空、去重的
`control.implementationContexts`；同一 Revision 内不可修改。历史 DONE Feature 按自身绑定
模式验证，不因后续策略切换而重写 Evidence。

`control.contractVersion: 2` 的身份绑定规则（contractVersion 1 行为不变）：

1. `control.implementers` 必须覆盖 `baseCommit..implementationCommit` 的全部 git 作者(不可少报)。
2. Review Evidence 必须使用 schema v2，精确绑定 `collaborationMode`、`reviewContextId` 和
   `implementationContexts`；Review Context 不得参与实现。
3. `SOLO` 允许 Review commit 与实现 commit 使用同一 Git 作者，但 Review Context 必须独立。
4. `TEAM` 同时要求 Review Git 作者和 Review Context 都独立于实现。
5. `allowSelfReview: {reason: <非空>}` 仅为历史契约兼容字段；它不能绕过 Context 隔离，
   也不能绕过 TEAM 的 Git 作者隔离。
6. `SOLO -> TEAM` 必须通过 FULL Harness 治理 Feature；`TEAM -> SOLO` 属于门禁降级，还必须
   记录原因、风险、恢复条件，并在 TEAM 规则下完成 Review。
7. 该绑定是机械辅助，不宣称证明外部身份或 Context 真实性；真正独立性仍需 Reviewer
   attestation。
