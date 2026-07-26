# Harness Parallel Scheduling v1 Final Directed Review

- Feature revision: 1
- Integration commit: `90c227f3f2113d65c8d7530ce99d87f6a52e4260`
- Full Feature diff:
  `1ad9fa9b2959290e26c8278415c7c5413acf3d48..90c227f3f2113d65c8d7530ce99d87f6a52e4260`
- Verification:
  `docs/harness/runs/harness-parallel-scheduling-v1.20260725T-control-plane-verified.run.md`
- Reviewer independence: 本 Review Agent 未参与实现、修复、集成或验证。
- Verdict: `CHANGES_REQUIRED`

## Finding

### P1 — HPS-002/HPS-006：FAST 仍可修改仓库根协议和 Harness 调度脚本

- Location: `scripts/harness_scheduler.py:228`
- Related locations: `docs/harness/roles.md:87`,
  `docs/harness/specs/harness-parallel-scheduling-v1.spec.md:88`
- Impact: Change Executor 的保护逻辑只排除了 `docs/harness/` 前缀、Gradle/Build Logic 和
  若干文件名，没有排除 Harness 的根入口与调度实现。只要 Approval Envelope 包含对应精确
  文件，下列两个 FAST Task 均通过 validator 并被输出为 `READY`：

  ```text
  role=change-executor, writeScopes=["HARNESS.md"]
  role=change-executor, writeScopes=["scripts/harness.sh"]
  ```

  `HARNESS.md` 是唯一 Harness 协议入口，`scripts/harness.sh` 是协议、verify 和调度执行
  入口；两者显然属于文档所称的 Harness governance。允许 FAST 修改它们会绕过
  Harness 治理必须使用 FULL、Architecture/Test/RED/Independent Review 的升级规则。
- Minimum fix: 将 Harness governance 保护范围定义成单一可复用的机器清单，而不是只检查
  `docs/harness/`。至少拒绝 `HARNESS.md`、`docs/harness/**`、
  `scripts/harness.sh`、`scripts/harness_scheduler.py` 和 `scripts/tests/**`；如存在其他
  Harness adapter/入口也应纳入。增加根协议和 Harness 脚本的 FAST 拒绝测试。

## Directed Probe Results

| Probe | Result |
| --- | --- |
| Harness Maintainer writes current Feature Manifest | `PASS`，被拒绝 |
| Change Executor writes approved exact `docs/README.md` | `PASS`，返回 `READY` |
| Change Executor writes `docs/harness/workflow.md` | `PASS`，被拒绝 |
| Change Executor writes `app/build.gradle.kts` | `PASS`，被拒绝 |
| Change Executor uses directory Scope `docs/**` | `PASS`，被拒绝 |
| Change Executor writes root `HARNESS.md` | `FAIL`，返回 `READY` |
| Change Executor writes `scripts/harness.sh` | `FAIL`，返回 `READY` |

## Regression Results

- Cross-Feature Review/Run/Manifest：`PASS`，均被拒绝。
- Architecture Baseline：`PASS`，Architecture Role 被拒绝。
- Integration 超出 dependency Scope union：`PASS`，被拒绝。
- HIGH Task vs MEDIUM Envelope：`PASS`，被拒绝。
- Unknown authorization field：`PASS`，被拒绝。
- Succeeded Join over failed Required child：`PASS`，被拒绝。
- Optional exhausted failure：`PASS`，DAG 返回 `COMPLETE`。
- Terminal output、Approval Scope、scope conflict、全树容量：未发现回归。

## Verification Evidence

- `bash scripts/harness.sh scheduler-test`：27 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `bash scripts/harness.sh schedule harness-parallel-scheduling-v1`：`COMPLETE`。
- `git diff --check 1ad9fa9b2959290e26c8278415c7c5413acf3d48
  90c227f3f2113d65c8d7530ce99d87f6a52e4260`：passed。
- 最新 Run Report 与 Integration Commit、Feature revision 一致。

## Checklist Coverage

- Android 六类检查：`N/A`，Feature Diff 不包含 Android 产品实现。
- Harness Governance：`FINDING`，FAST Profile 仍可承载 Harness 协议和调度入口变化。
- Control-plane single writer、Role/target/risk、Join/Retry/Completion：`PASS`。
- Review independence：`PASS`。
