# Artifacts

Feature Manifest 是控制面；Markdown 是人类可读内容面；Harness 命令和 Run/Review
Report 是 Gate 证据。Harness v4 将每个新 Feature 的规划聚合为一份 Plan，并按 Gate 聚合
不可变证据，不按 Agent 数量生成文件。

## Directory Layout

```text
HARNESS.md
docs/harness/
  architecture/android-architecture.md
  features/<feature>/
    manifest.json
    plan.md
    screenshot-plan.json                 # UI only
    evidence/
      runs/<run-id>.md
      runs/<run-id>.meta.json
      reviews/<review-id>.md
      reviews/<review-id>.meta.json
      screenshots/<run-id>/
        evidence.json
        <scenario>.png
        <scenario>.xml
  templates/
  decision-log.md
```

schema v1/v2 的 `features/*.json`、`requests/`、`specs/`、`changes/`、`test-plans/`、
`screenshot-plans/`、`screenshots/`、`runs/` 和 `reviews/` 保持兼容；历史目录和报告不
批量迁移、不删除。

## Feature Manifest Versions

### Schema v1

历史格式。不得声明 `workflowProfile` 或 `execution`，按 `FULL + legacy sequential`
解释。模板升级不批量改写历史 Manifest。

### Schema v2

支持：

- `workflowProfile: FULL | LIGHTWEIGHT | FAST`，缺省为 `FULL`；
- Profile 对应的 Artifact 引用；
- 可选的 `execution` DAG，缺省表示 Profile 串行 Gate 工作流。

所有 Manifest 都必须保留身份、Revision、Feature 状态、当前 Role、产物引用、
`baseCommit`、`implementationCommit`、验证选择器和 blockers。

### Schema v3

Manifest 必须位于 `features/<feature>/manifest.json`，且 `artifacts` 只允许 `plan`、
`latestRun` 和 `latestReview`。Plan 必须位于同一 Bundle。UI Screenshot Plan 与全部新证据
也位于 Bundle 内。若平铺和 Bundle Manifest 使用相同 Feature ID，协议拒绝歧义。

新建和活动 Manifest 必须包含以下精确 `control` 结构；具体 Scope 和参与者 ID 由 Feature
规划填写。历史 `DONE` 缺少该对象时只按 `LEGACY_FROZEN` 读取。

```json
{
  "control": {
    "contractVersion": 2,
    "writeScopes": ["scripts/**"],
    "reviewRequired": true,
    "implementers": ["developer@example.com"],
    "collaborationMode": "SOLO",
    "implementationContexts": ["implementation-context-id"],
    "evidence": {
      "red": null,
      "verify": null,
      "review": null
    }
  }
}
```

contractVersion 1 保留上述结构中不含 `collaborationMode` 和 Context 字段的历史契约。
contractVersion 2 的模式必须与 `docs/harness/policy.json` 一致；Review 使用 schema v2 Sidecar。

`control.evidence` 只引用 `.meta.json`；`artifacts.latestRun/latestReview` 只引用对应的人类可读
Markdown。Validator 从 Sidecar 的 `reportPath` 双向核对两类引用。

## Schema v3 Profile Artifacts

| Profile | 规划产物 | 执行证据 | Review |
| --- | --- | --- | --- |
| `FULL` | 完整 Feature Plan | 适用的 RED、Verification Run Report | 必须 |
| `LIGHTWEIGHT` | 精简 Feature Plan | Verification Run Report；适用时 RED | 必须 |
| `FAST` | 最小 Feature Plan | Verification Run Report | 按 `reviewRequired` |

Profile 不通过新增文件表达差异：FULL 填写全部设计细节；LIGHTWEIGHT/FAST 可以将不适用
章节标为 N/A，但不能省略意图、范围、规则、风险、验证与回滚。FAST 还必须证明资格并
记录 `reviewRequired`。

## Execution DAG

v2/v3 `execution` 包含：

```json
{
  "strategy": "parallel",
  "maxWorkers": 3,
  "maxDepth": 2,
  "tasks": []
}
```

每个 Task 的最小结构：

```json
{
  "id": "inspect-module-a",
  "kind": "task",
  "role": "implementation",
  "parentTask": null,
  "dependsOn": [],
  "readScopes": ["feature/module-a/**"],
  "writeScopes": ["feature/module-a/**"],
  "status": "PENDING",
  "attempt": 0,
  "maxAttempts": 2,
  "required": true,
  "riskLevel": "LOW",
  "externalActions": [],
  "destructive": false,
  "output": null
}
```

终态 `output` 是结构化对象，至少应包含 `summary`、`changedPaths`、`evidence` 和
`blockers`；`SKIPPED` 还包含 `reason`。中间 Agent 输出由父级 fan-in，不另建 Markdown。
Validator 检查写入 Scope 是否位于 Role 的最大写权限内。Product/Architecture/Test/Run/
Review 等产物型 Role 绑定当前 Feature 路径；Integration Role 绑定依赖 Worker 写 Scope
的并集。`riskLevel`、`externalActions` 和 `destructive` 用于 Review，不产生确认等待。
历史 v2 的 `approval` 与 `approvalMode` 可以保留，但被忽略。

## Gate Evidence

必须持久化：

1. 当前 Manifest 的规划产物；schema v3 固定为一份 Plan。
2. 适用的 RED Run Report。
3. 绑定 Integration Commit 的 Verification Run Report。
4. 适用的独立 Review Report。
5. 跨 Feature 仍有价值的 Architecture Note 或 Decision Log。

默认不持久化：

1. 每个 Agent 的调用提示、状态心跳或重复摘要。
2. 已合并进 Gate 产物的中间研究笔记。
3. 可由 Manifest、Git Diff 或 Run Report 重建的临时清单。

UI Feature 只持久化 Screenshot Plan 指定的 Gate 截图和 hierarchy；调试过程的重复截图、
缩略图和 Agent 中间文件不进入仓库。Run Report 是截图证据索引，图片文件本身不得嵌入
Manifest。`evidence.json` 绑定 `featureId`、`runId` 与 `sourceCommit`，Manifest 只通过
`screenshotRunId` 选择证据包；不同 Scenario 的 PNG/XML 文件名必须唯一。

中间结果若包含未解决假设、失败或安全风险，必须合并进当前 Gate 产物，不能随聊天消失。

### Run Sidecar

Run Markdown 与同 Stem Sidecar 由 Harness Runner 一起写入。历史/RED schema v1 Sidecar 的
精确字段为 `schemaVersion`、`kind: run`、`featureId`、`revision`、`gate`、`runId`、`status`、
`sourceCommit`、`reportPath`、`commands`、`requiredTestClasses`。新 Verify 使用 schema v2，
并增加精确 `executionTree` 对象：`sourceCommit`、`sourceTree`、`checkedScopes`。

VERIFY 的每个 `commands` 条目精确包含 `argv`（非空字符串数组）、带时区的 `startedAt` /
`finishedAt`、整数 `exitCode`、字符串 `stdout` / `stderr`，不允许缺失或未知字段。顶层
`PASSED` 时条目非空且所有退出码为零。RED schema v1 可继续记录历史命令字符串。
每个命令的 `finishedAt` 必须不早于 `startedAt`。Review、CHANGES_REQUIRED、APPROVED 与
Completion 消费 schema v2 Verify 时都会从真实 Git object repository 重算 Commit Tree 与 Scope。

### Review Sidecar

Review Markdown 与同 Stem Sidecar 由 Review Agent 一起写入。schema v1 Sidecar 的精确字段为
`schemaVersion`、`kind: review`、`featureId`、`revision`、`reviewId`、`verdict`、
`reviewerId`、`reviewedCommit`、`implementationParticipants`、`reportPath`。
contractVersion 2 必须使用 Review schema v2，并增加 `collaborationMode`、`reviewContextId`、
`implementationContexts`。

两类 Sidecar 都必须位于当前 Bundle、不得经过 symlink、不得覆盖，并绑定当前 Revision 与
适用 Commit；`kind: run` 只能位于 `evidence/runs/`，`kind: review` 只能位于
`evidence/reviews/`。RED `sourceCommit` 必须存在且从 Feature Base 可达；绑定 Implementation
后还必须是该 Commit 的祖先。Reviewer/Implementer 声明的一致性可以机械校验，但不证明外部
身份真实性。
进入新的 `VERIFIED`、`APPROVED` 或 `DONE` 必须引用 schema v2 Verify；历史
`CHANGES_REQUIRED` 可读取其被拒绝的 v1 Verify，仅用于完成返工失效转换。

## Identity And Versioning

Feature ID 使用 `<domain>-<feature>-v<n>`。需求语义变化时增加 Feature 版本；当前版本的
Profile 或上游语义变化时增加 `revision`。Run 和 Review 使用不可复用
ID，例如：

```text
family-task-v1.20260725T103000Z.run.md
family-task-v1.20260725T110000Z.review.md
```

## Artifact Rules

1. Plan 路径保持稳定；语义变化增加 Manifest Revision。
2. Run/Review Report 只新增、不覆盖，失败结果也归档。
3. RED、Verify 和 Review 绑定 Feature Revision 与 Git Commit。
4. Worker 输出先汇入唯一 Integration Commit。
5. 只有跨 Feature 的重要选择进入 Decision Log。
6. Agent 入口文件只能指向 `HARNESS.md`，不得复制协议。
7. Android Feature 和 Module 遵守 Architecture Baseline。
8. Screenshot Plan 只声明场景、设备与自动断言；视觉审批结论只进入独立 Review Report。
9. Screenshot Plan 和证据路径不得使用符号链接；证据元数据必须绑定当前 Integration Commit。
10. “一份完整文件”只适用于规划内容；Manifest 与 Run/Review/Screenshot Evidence 不得合并
    进 Plan。
