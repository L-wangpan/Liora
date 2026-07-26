# Harness Parallel Scheduling v1 Independent Review

- Feature revision: 1
- Integration commit: `7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a`
- Diff scope: `7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a^..7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a`
- Reviewer independence: 本 Review Agent 未参与需求、设计、实现、集成或验证。
- Approved exception: `docs/harness/architecture/harness-parallel-scheduling-v1.arch.md`
- Verdict: `CHANGES_REQUIRED`

## Findings

### P1 — HPS-006：Approval Envelope 和 Role 权限没有可校验边界

- Location: `scripts/harness_scheduler.py:219`
- Related locations: `scripts/harness_scheduler.py:244`,
  `docs/harness/artifacts.md:67`, `docs/harness/specs/harness-parallel-scheduling-v1.spec.md:73`
- Impact: 校验器只确认 approval mode、revision 和继承布尔值，并只确认 Role ID 存在；
  Manifest 中没有获批读写 Scope/外部动作边界，调度器也没有 Role 到允许 Scope 的校验。
  因此一个 `approvalMode: INHERIT` 的 Task 可以把 `writeScopes` 扩大到任意合法仓库路径，
  仍进入 Ready Wave。针对性探测中，在没有任何批准 Scope 声明时，
  `writeScopes: ["app/**"]` 被输出为 `READY`。这使
  `Role Permission ∩ Task Scope ∩ Human Approval Envelope` 以及“扩大范围必须暂停”
  目前只能依赖人工自觉，不能满足 HPS-006/HPS-T018。
- Minimum fix: 为 Feature Approval Envelope 增加可机读的获批 read/write Scope（以及适用的
  外部动作/风险版本）或不可伪造的已批准 Task 集合，并在 validator 中验证每个继承 Task
  是 Envelope 与 Role 权限的子集；补充越界 read、write、Role 和 descendant 的拒绝测试。

### P1 — HPS-004：已成功的 Join 可以掩盖 Required 子分支失败并释放下游

- Location: `scripts/harness_scheduler.py:268`
- Related locations: `scripts/harness_scheduler.py:328`,
  `scripts/harness_scheduler.py:413`, `scripts/harness_scheduler.py:440`
- Impact: validator 对终态 Task 只检查 `output`，对 Join 只检查是否列出直接 child；
  它不拒绝 `join.status=SUCCEEDED` 且 Required child 为 `FAILED/BLOCKED` 的状态。调度时
  `SUCCEEDED` Join 被直接跳过，依赖该 Join 的普通 Task 又把它视为成功依赖。针对性探测
  已证明 Required child 重试耗尽后，下游 Task 仍被输出为 `READY`。这正是
  HPS-004 明确禁止的“把失败包装成通过”，会让失败分支越过 fan-in barrier。
- Minimum fix: validator 必须拒绝与依赖状态矛盾的 Join 持久状态；至少保证 Join 只能在全部
  依赖终止后进入终态，且任一 Required 依赖失败/阻塞时不得为 `SUCCEEDED`。增加
  “terminal succeeded Join + failed Required child + downstream”回归测试。

### P2 — Completion 忽略 `required=false` 语义

- Location: `scripts/harness_scheduler.py:470`
- Related location: `scripts/harness_scheduler.py:418`
- Impact: `complete` 要求所有 Task 都为 `SUCCEEDED/SKIPPED`，而失败耗尽逻辑也不区分
  Required 与 optional Task。结果是一个 `required=false` 的可选分支失败就会让整个 DAG
  永久 `BLOCKED`。这与 Completion Contract“所有 Required Task 已成功或被允许跳过”
  以及字段名表达的语义不一致。
- Minimum fix: 明确定义 optional Task 的完成/失败聚合语义，并让 completion、waiting 和
  Join 汇总一致地按 `required` 处理；补充 optional exhausted failure 的测试。

### P2 — 终态输出 Contract 在文档、实现和 dogfood Manifest 之间不一致

- Location: `scripts/harness_scheduler.py:268`
- Related locations: `docs/harness/artifacts.md:101`,
  `docs/harness/features/harness-parallel-scheduling-v1.json:42`
- Impact: Artifacts Contract 要求终态 output 至少包含 `summary`、`changedPaths`、
  `evidence` 和 `blockers`，但 validator 只要求任意非空对象，测试和本 Feature 的所有
  dogfood Task 也只写了 `summary`。因此 protocol 绿灯不能证明 fan-in 所需的变更范围、
  验证证据和阻塞信息已持久化，Schema/文档/代码并非同一契约。
- Minimum fix: 在 validator 中校验必需 output 字段及类型，并更新模板、dogfood Manifest
  与正反测试；若 v1 的最小 Contract 只打算要求 `summary`，则应同步收窄所有文档和
  Gate 规则，不能保留两个事实源。

### P3 — Verification Report 的 whitespace 证据没有绑定 Integration Commit

- Location: `docs/harness/runs/harness-parallel-scheduling-v1.20260725T-verified.run.md:15`
- Impact: Report 记录裸 `git diff --check` 为 0；该命令只检查当时工作树差异，不检查已经
  提交的 Integration Commit。实际执行
  `git diff 7ea33e7^ 7ea33e7 --check` 会报告 6 个 `new blank line at EOF`，所以该行不能
  支撑“No whitespace errors”或 Commit-bound verification。
- Minimum fix: Run Report 使用并记录显式 Commit 范围的命令，例如
  `git diff --check <implementationCommit>^ <implementationCommit>`，修复报告出的差异后
  重新生成绑定同一修复 Commit 的验证证据。

## Checklist Coverage

- Android Scope And Architecture: `N/A`，实现提交不含 Android 产品代码。
- Resources And Localization: `N/A`，实现提交不含 Android Resource。
- Constants And Literal Values: `N/A`，实现提交不含 Android/Kotlin 产品常量。
- Kotlin: `N/A`，实现提交不含 Kotlin。
- MVI And UI State: `N/A`，实现提交不含 UI 状态实现。
- Flow And Coroutines: `N/A`，实现提交不含 Flow/Coroutine。
- Harness Governance: `FINDING`，见上述 HPS-004、HPS-006、Completion、output Contract
  与 Commit-bound evidence 问题。

## Evidence

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.tests.test_harness_scheduler`：
  22 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- 三个只读内存探测分别复现：Approval Scope 扩张仍 Ready、成功 Join 释放失败 Required
  child 的下游、optional exhausted failure 阻塞 Completion。
- `git diff 7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a^ 7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a --check`：
  failed，报告 6 个 EOF blank-line errors。
