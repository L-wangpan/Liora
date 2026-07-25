# Harness No Confirmation v1 Independent Review

- Feature revision: 1
- Integration commit: `b32e75c8309b9eacf85e80973f24893270780d3e`
- Full Feature diff:
  `d282035e90c25c289139ed91615fd906998e043c..b32e75c8309b9eacf85e80973f24893270780d3e`
- Verification:
  `docs/harness/runs/harness-no-confirmation-v1.20260725T-verified.run.md`
- Reviewer independence: 本 Review Agent 未参与实现、集成或验证。
- Approved exception: `docs/harness/architecture/harness-no-confirmation-v1.arch.md`
- Verdict: `CHANGES_REQUIRED`

## Finding

### P1 — HNC-003：FAST Change Executor 可修改根 Codex Adapter

- Location: `scripts/harness_scheduler.py:209`
- Related locations: `scripts/harness_scheduler.py:72`, `AGENTS.md:3`,
  `docs/harness/review-checklist.md:94`
- Impact: 本 Feature 将 `AGENTS.md` 纳入活动 Harness 启动入口，并把它加入
  `harness-maintainer` 最大写 Scope，但 FAST Change Executor 的 governance 保护集合只包含
  `HARNESS.md` 和 Harness scripts，没有包含 `AGENTS.md`。定向内存探测中：

  ```text
  role=change-executor
  writeScopes=["AGENTS.md"]
  ```

  validator 接受且 scheduler 输出 `READY`。这违反“FAST 不承载协议或治理变化”以及
  HNC-003 保留 Role/Task 治理保护的要求。该 Adapter 决定 Agent 是否读取唯一协议入口；
  FAST 修改可绕过 FULL 的 Spec、Test、RED 和独立 Review，甚至可把入口改指向其他协议。
- Minimum fix: 将 `AGENTS.md` 加入 Change Executor 的 protected Harness path 集合并增加
  拒绝测试。若 `AGENTS.md` 是 Harness Maintainer 的永久权限，还应同步写入
  `docs/harness/roles.md` 的允许路径；否则只保留本 Feature Architecture Note 的一次性
  bootstrap 例外，不应永久扩大机械 Role Scope。

## Requested Behavior

| Check | Result |
| --- | --- |
| Root `AGENTS.md` no longer requires confirmation | `PASS` |
| Root `HARNESS.md` no longer requires confirmation | `PASS` |
| v2 DAG without `approval` reaches Ready | `PASS` |
| Legacy `approval` is accepted and ignored | `PASS` |
| Legacy `approvalMode=EXPLICIT_REQUIRED` does not block | `PASS` |
| Role write boundary | `PASS` |
| Feature-bound Review/Manifest path | `PASS` |
| Feature Manifest single writer | `PASS` |
| Integration dependency Scope union | `PASS` |
| Existing FAST protection for `HARNESS.md` | `PASS` |
| FAST protection for active adapter `AGENTS.md` | `FAIL` |
| `riskLevel` type validation | `PASS` |
| `externalActions` type validation | `PASS` |
| `destructive` type validation | `PASS` |
| Valid risk/action/destructive metadata without approval | `PASS` |

## Historical Evidence

全量 Diff 没有修改既有 Feature Manifest、Run 或 Review。证据目录仅新增：

- `docs/harness/features/harness-no-confirmation-v1.json`
- `docs/harness/runs/harness-no-confirmation-v1.20260725T-red.run.md`

旧 Harness Parallel Scheduling 等历史证据未被改写。

## Verification Evidence

- `bash scripts/harness.sh scheduler-test`：28 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `bash scripts/harness.sh schedule harness-no-confirmation-v1`：`COMPLETE`。
- `git diff --check d282035e90c25c289139ed91615fd906998e043c
  b32e75c8309b9eacf85e80973f24893270780d3e`：passed。
- Required-child Join failure 仍被拒绝；scope conflict、retry、optional completion 和
  terminal output 未发现回归。

## Checklist Coverage

- Android Scope And Architecture：`N/A`，Diff 不含 Android 产品实现。
- Resources And Localization：`N/A`。
- Constants And Literal Values：`N/A`。
- Kotlin：`N/A`。
- MVI And UI State：`N/A`。
- Flow And Coroutines：`N/A`。
- Harness Governance：`FINDING`，FAST 可修改活动根 Adapter。
- Review independence：`PASS`。
