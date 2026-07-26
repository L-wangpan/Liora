# Harness Feature Bundles v1 Plan

## Intent

审计 `docs/harness` 后降低新 Feature 的文件数量。人类或 Agent 应只需定位一个 Feature
目录和一份完整 Plan，不必在 Request、Spec、Architecture、Test Plan 之间跳转，同时不
牺牲机器状态、Commit 绑定、独立 Review 或 UI 截图证据。

成功标准：schema v3 用一个 Plan 表达全部规划；旧 v1/v2 继续通过；路径、章节、Role
Scope、Verify 与截图声明有自动测试；协议明确“一份规划文件，不是一份总文件”。

## Scope

In Scope：schema v3 Bundle、单 Plan Contract、Manifest Locator、Role Scope、截图路径、
模板和协议文档。本 Feature 自身作为首个 Bundle 示例。

Out Of Scope：Android 产品行为；批量迁移或删除历史 Feature、Run、Review、截图和 Diagram；
把二进制证据嵌入 Markdown；降低任何 Profile Gate。

## Execution Boundaries

Workflow Profile 为 `FULL`。Harness Maintainer 修改协议、模板、Validator 和测试；Workflow
Coordinator 单写 Manifest；Harness Runner 只写 Evidence；最终 Review Agent 不参与实现。
并行规划结果必须以结构化 Task Output 返回，由 `plan-integrator` fan-in，多个无依赖 Worker
不得同时写 Plan。

## Rules

- `HFB-001`：schema v3 Manifest/Plan 位于 `features/<id>/`，证据位于其 `evidence/`。
- `HFB-002`：所有 Profile 只声明 `artifacts.plan`；Plan 必须具有本文件的九个二级章节。
- `HFB-003`：Manifest、Run、Review、Screenshot Plan/PNG/XML/Metadata 不得嵌入 Plan；
  Evidence 使用唯一 ID、绑定 Revision/Commit 且不可覆盖。
- `HFB-004`：v1/v2 完全兼容；命令同时发现平铺与 Bundle Manifest，相同 ID 重复时失败。
- `HFB-005`：`plan-integrator` 只能写当前 Feature 的 Plan。
- `HFB-006`：FULL 保持 RED/独立 Review，LIGHTWEIGHT 保持独立 Review，FAST 由 Plan 判断。
- `HFB-007`：模板使用通用 Planning Artifact/Profile，Decision Log 明确取代旧多文件结论。
- `HFB-008`：审计可以报告历史状态问题，但不得伪造 Commit、Review 或完成状态。

## Architecture And Design

```text
docs/harness/features/<feature-id>/
  manifest.json
  plan.md
  screenshot-plan.json                 # UI only
  evidence/
    runs/<run-id>.md
    reviews/<review-id>.md
    screenshots/<run-id>/{evidence.json,*.png,*.xml}
```

Manifest 保持独立，避免控制面状态变化污染 Plan；Run/Review/截图保持 append-only，保留失败
事实和独立来源。Locator 检查旧 `<id>.json` 与新 `<id>/manifest.json`，双份即失败。

拒绝方案：把 Manifest 或 Evidence 合入 Markdown会引入写冲突并破坏机器校验/历史；批量
迁移历史对降低未来增长没有必要且风险更高。

## Risks And Compatibility

schema v1/v2 的路径、Artifact Contract 和命令行为保持不变。主要风险是 Shell 与两个
Validator 的发现逻辑漂移，因此共享 Locator 语义并用兼容测试约束。历史审计发现：
`codelocator-debug-v1`、`family-task-v1`、`nanobanana-image-v1` 存在可能过期的控制状态，
`family-hub-ui-v1` 有较多历史 Run；这些只作为后续治理输入，不在本 Feature 伪造修复或删除。

## Test And Verification

| Test ID | Rules | Verification |
| --- | --- | --- |
| `HFB-T001` | HFB-001/004 | v1/v2 平铺与 v3 Bundle 均可发现。 |
| `HFB-T002` | HFB-002 | Plan 路径、章节完整性通过，缺失/越界失败。 |
| `HFB-T003` | HFB-003 | v3 UI Plan/Evidence 仅允许 Bundle 路径。 |
| `HFB-T004` | HFB-004 | 重复 ID、目录名不匹配、未知 schema 失败。 |
| `HFB-T005` | HFB-005 | Plan Integrator 只能写当前 Plan。 |
| `HFB-T006` | HFB-006 | v3 三 Profile 只要求 Plan，旧 Contract 不变。 |
| `HFB-T007` | HFB-007 | 模板和 Decision Log 不再要求四份规划文件。 |
| `HFB-T008` | HFB-001/004 | Shell schedule/verify/screenshot-test 定位 Bundle。 |

RED 已确认：Scheduler 33 项中 4 项因缺少 Locator/schema v3/Plan Integrator 而失败；Screenshot
Validator 18 项中 1 项因只接受旧 Plan 路径而失败；旧测试全部保持通过。

验证命令：`scripts/harness.sh scheduler-test`、`screenshot-validator-test`、`protocol`、`unit`、
`build`。UI Change 为 false，无 Screenshot Plan。

## Rollback

回退 schema v3 代码、文档与模板并恢复本 Feature 的 schema v2 平铺产物即可；不需要修改
任何历史 Feature 或 Android 数据。

## Result

首个 Integration Commit `80dd3e35208e8cec0805886409876f0c21d91dfb` 通过 Verification，
独立 Review 随后发现 Evidence Scope、symlink 防护和文档一致性问题。修复已增加两组回归
测试。修复后的 Integration Commit 为 `0a3ccdf3d6eb34f673d1851778655b77bafe231c`；36 项
Scheduler、18 项 Screenshot Validator、Protocol、Unit、Build 与 Verify 全部通过。最终独立
Review 为 `APPROVED`，无残留 Finding。
