# Harness Parallel Scheduling v1 Final Independent Review

- Feature revision: 1
- Integration commit: `92f43cb20911dfee2237edfdb83852c2cf9b09fe`
- Full Feature diff:
  `1ad9fa9b2959290e26c8278415c7c5413acf3d48..92f43cb20911dfee2237edfdb83852c2cf9b09fe`
- Verification:
  `docs/harness/runs/harness-parallel-scheduling-v1.20260725T-role-risk-verified.run.md`
- Reviewer independence: 本 Review Agent 未参与实现、修复、集成或验证。
- Verdict: `CHANGES_REQUIRED`

## Findings

### P1 — HPS-006：Harness Maintainer 仍可写 Feature Manifest 控制面

- Location: `scripts/harness_scheduler.py:73`
- Related locations: `scripts/harness_scheduler.py:191`, `docs/harness/roles.md:104`
- Impact: `harness-maintainer` 的机械 Role Scope 包含
  `docs/harness/**`，且 `_feature_role_scope_allowed` 没有排除
  `docs/harness/features/**`。当前 Approval Envelope 又确实批准 Coordinator 写当前
  Manifest，因此将同一精确 Scope 分配给 `harness-maintainer` 时，validator 和 scheduler
  均接受并输出 `READY`。

  这直接违反 Role Contract“不得修改 Feature Manifest 控制字段”和
  Coordinator 单写者规则，使实现 Worker 可以修改 Gate 状态、Task 状态、provenance 或
  Review 引用；三方权限交集仍能被同一 Feature 的宽 Harness Role 绕过。
- Minimum fix: 为 `harness-maintainer` 增加明确 deny 边界，至少禁止
  `docs/harness/features/**`；Feature Manifest 只能由当前
  `workflow-coordinator` 的 Feature-bound 精确路径通过。增加
  “Harness Maintainer + current Feature Manifest + approved envelope”拒绝测试。

### P2 — HPS-002：Change Executor 的 Role Scope 破坏通用 FAST 工作流

- Location: `scripts/harness_scheduler.py:56`
- Related locations: `scripts/harness_scheduler.py:216`, `docs/harness/roles.md:80`,
  `docs/harness/workflow.md:61`
- Impact: Role Contract 允许 Change Executor 写当前 Change Record 和 Approval Envelope
  内的精确实现 Scope；FAST 也明确覆盖低风险格式化、生成物刷新和无语义重命名。实现却把
  Change Executor 限制为 `app/** | core/** | feature/**` 加 Change Record。只读探测中，
  一个已获批准的 `docs/README.md` 机械变更被拒绝为 outside role permission；同类
  scripts、根目录文档或其他非 Android 低风险变更也无法使用 FAST。
- Minimum fix: 将 Change Executor 的动态 Role 权限与已验证的 FAST Change Record 和
  Approval 精确 Scope 绑定，而不是硬编码 Android Module；仍需显式排除 Manifest 控制面、
  Harness 治理及其他必须升级 Profile 的范围。增加至少一个非 Android、低风险、精确文件
  FAST Task 的通过测试，以及治理/控制面拒绝测试。

## Requested Probe Results

| Probe | Result |
| --- | --- |
| Cross-Feature Review | `PASS`，被拒绝 |
| Cross-Feature Run | `PASS`，被拒绝 |
| Cross-Feature Manifest | `PASS`，被拒绝 |
| Architecture Baseline | `PASS`，Architecture Role 被拒绝 |
| Integration outside dependency union | `PASS`，被拒绝 |
| HIGH Task vs MEDIUM Envelope | `PASS`，被拒绝 |
| Unknown authorization field | `PASS`，被拒绝 |
| Succeeded Join over failed Required child | `PASS`，被拒绝 |
| Optional exhausted failure | `PASS`，DAG 返回 `COMPLETE` |
| Harness Maintainer writes current Manifest | `FAIL`，被接受并返回 `READY` |
| FAST exact non-Android file | `FAIL`，合法候选被 Role 规则拒绝 |

## Previous Finding Closure

- Feature-bound Review/Run/Manifest、Architecture Baseline：`CLOSED`。
- Integration dependency Scope union：`CLOSED`。
- Task risk escalation：`CLOSED`。
- Unknown Execution/Approval/Task authorization fields：`CLOSED`。
- Approval Scope、Join、optional Completion、terminal output、Commit-bound whitespace：
  `CLOSED`。
- Role 最大权限：`PARTIAL`，仍见 Harness Maintainer 控制面 Finding。

## Verification Evidence

- `bash scripts/harness.sh scheduler-test`：26 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `bash scripts/harness.sh schedule harness-parallel-scheduling-v1`：`COMPLETE`。
- `git diff --check 1ad9fa9b2959290e26c8278415c7c5413acf3d48
  92f43cb20911dfee2237edfdb83852c2cf9b09fe`：passed。
- 最新 Run Report 与 Integration Commit、Feature revision 一致。

## Checklist Coverage

- Android 六类检查：`N/A`，Feature Diff 不包含 Android 产品实现。
- Harness Governance：`FINDING`，控制面单写者仍可绕过，FAST Role 出现范围回归。
- Schema、Join、Retry、Scope conflict、全树容量、risk、unknown field、output Contract：
  `PASS`。
- Review independence：`PASS`。
