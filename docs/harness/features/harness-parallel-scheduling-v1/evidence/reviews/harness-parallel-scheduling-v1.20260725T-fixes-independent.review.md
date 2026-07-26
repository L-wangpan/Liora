# Harness Parallel Scheduling v1 Fixes Independent Review

- Feature revision: 1
- Integration commit: `e06c2895bbe2c753fa424920dab50c057d6c0941`
- Full Feature diff:
  `1ad9fa9b2959290e26c8278415c7c5413acf3d48..e06c2895bbe2c753fa424920dab50c057d6c0941`
- Previous Review:
  `docs/harness/reviews/harness-parallel-scheduling-v1.20260725T-independent.review.md`
- Reviewer independence: 本 Review Agent 未参与实现、修复、集成或 Fix Verification。
- Verdict: `CHANGES_REQUIRED`

## Findings

### P1 — HPS-006：Role 最大写权限仍可跨 Feature，部分 Role 完全绕过校验

- Location: `scripts/harness_scheduler.py:51`
- Related locations: `scripts/harness_scheduler.py:326`, `docs/harness/roles.md:26`,
  `docs/harness/roles.md:159`
- Status: 上轮 Authorization Finding 仅部分关闭。
- Impact: 新增的 Approval Envelope 已能拒绝超出获批目录的 Scope，但
  `ROLE_WRITE_SCOPES` 把 Coordinator、Planner、Architecture、Runner 和 Reviewer 的权限
  定义为整个产物目录，而 Role Contract 明确限定为当前 `<feature>`；`architecture` 还可
  写整个 `docs/harness/architecture/**`，包含由 Standards Curator 独占的 Android
  Baseline。`change-executor` 和 `integration` 使用 `None`，代码会完全跳过 Role 检查，
  也没有验证 Integration Scope 是 Worker Scope 并集。

  只读探测已确认：在 Feature Approval Envelope 允许 `docs/**` 时，一个
  `role=review`、写入
  `docs/harness/reviews/other-feature.review.md` 的 Task 被输出为 `READY`。因此修改其他
  Feature 产物这一目标扩张仍能同时通过 Role 和 Approval 校验，三重权限交集尚未真正
  落地。
- Minimum fix: Role 校验需要接收当前 `featureId` 并生成 Feature-bound 精确路径；
  Architecture Role 必须排除项目 Baseline。对动态 Role，不应以 `None` 跳过：Integration
  应限制为已批准 Worker writeScopes 的并集，Change Executor 应限制为当前 Change Record
  与 Task 明确批准的实现 Scope。增加跨 Feature Review/Run/Manifest、Architecture
  Baseline 和 Integration 超出 Worker 并集的拒绝测试。

### P2 — HPS-006：Task 风险扩大没有声明字段或机械比较

- Location: `scripts/harness_scheduler.py:275`
- Related locations: `scripts/harness_scheduler.py:284`,
  `docs/harness/specs/harness-parallel-scheduling-v1.spec.md:80`
- Status: 上轮 Authorization Finding 的 risk 边界未关闭。
- Impact: `approval.riskLevel` 现在会校验枚举，但 Task Schema 没有 `riskLevel`，调度器也
  没有将 Task 风险与 Envelope 比较。针对性探测给 Task 增加 `riskLevel: HIGH`、Envelope
  保持 `MEDIUM`，该字段被静默忽略且 Task 仍为 `READY`。协议宣称风险扩大必须切换
  `EXPLICIT_REQUIRED`，目前无法表达或检测这一条件。
- Minimum fix: 为 Task 定义风险级别并规定等级关系，拒绝或暂停高于 Envelope 的 Task；
  或删除“机械校验风险扩张”的承诺并明确由哪个 Gate 以何种持久证据人工裁决。补充风险
  升级与未知安全关键字段测试，避免授权字段拼写错误被静默忽略。

## Previous Finding Closure

| Previous Finding | Result | Evidence |
| --- | --- | --- |
| P1 Approval Envelope / Role Scope | `PARTIAL` | Task read/write Scope、external action 和 destructive flag 已受 Envelope 限制；Role/target/risk 仍见上述 Finding |
| P1 Succeeded Join hides Required failure | `CLOSED` | 矛盾终态 Join 被 validator 拒绝，原 probe 返回 `failed required dependency` |
| P2 Optional failure blocks Completion | `CLOSED` | `required=false` 且重试耗尽的终态失败返回 `COMPLETE` |
| P2 Terminal output Contract drift | `CLOSED` | validator 强制 `summary/changedPaths/evidence/blockers`，Manifest 与测试已同步 |
| P3 Commit-bound whitespace evidence | `CLOSED` | 全量 Feature diff 的显式 Commit 范围 `git diff --check` 返回 0 |

## Regression Evidence

- `bash scripts/harness.sh scheduler-test`：25 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `bash scripts/harness.sh schedule harness-parallel-scheduling-v1`：`COMPLETE`。
- `git diff --check 1ad9fa9b2959290e26c8278415c7c5413acf3d48
  e06c2895bbe2c753fa424920dab50c057d6c0941`：passed。
- 原三项只读 probe：越出 Approval Scope 被拒绝；矛盾 Join 被拒绝；optional exhausted
  failure 可完成。
- 新增只读 probe：跨 Feature Review 写入仍为 `READY`；Task `riskLevel: HIGH` 在
  MEDIUM Envelope 下仍为 `READY`。

## Checklist Coverage

- Android 六类检查：`N/A`，全量 Feature Diff 不含 Android 产品实现。
- Harness Governance：`FINDING`，Authorization 的 Role、target 和 risk 交集仍未完整实施。
- Fix Verification 与 Commit 绑定：`PASS`。
- Join、Retry、Optional Completion、output Contract、scope conflict、全树容量：
  `PASS`（本次修复范围内未发现新回归）。
