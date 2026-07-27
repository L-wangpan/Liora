# Liora Agent-Neutral Harness v4

这个目录定义 Liora 的 AI Harness 协议。它不绑定任何具体 AI 编码 Agent，而是把
需求、角色、输入输出、验证和复盘沉淀为仓库内可迁移的工程产物。

## Core Idea

不要让工程适配某个 AI Agent；让所有 AI Agent 适配工程协议。

任何 Agent 或人类开发者进入项目后，都应先阅读根目录
[`HARNESS.md`](../../HARNESS.md)，再按功能清单指向的内容工作。

Android Module、MVI、Flow、Coroutines、组件化和服务化必须遵守
[`architecture/android-architecture.md`](architecture/android-architecture.md)。

Harness 不设置额外确认流程。Agent 收到任务后直接按 Feature、Role 和 Task Scope 工作。

## Control Plane

新功能采用 Feature Bundle，每个功能仍只有一个唯一状态源：

```text
docs/harness/features/<feature>/manifest.json
docs/harness/features/<feature>/plan.md
docs/harness/features/<feature>/evidence/...
```

功能清单保存 Feature Gate 状态、当前角色、产物引用、验证要求，以及可选的 Task
Execution DAG。Feature `status` 与 Task `status` 是两个层次：前者只能由 Workflow
Coordinator 推进，后者只表示局部工作的执行状态。

新建和活动 schema v3 Feature 还必须声明 strict `control`：Feature 写 Scope、是否需要
Review、实现参与者和 RED/Verify/Review Sidecar 引用。缺少 `control` 的历史 `DONE`
Feature 只作为 `LEGACY_FROZEN` 读取，重新工作前必须迁入 strict Contract。
活动 schema v1/v2 不会被 strict 控制面解引用；`validate-feature`、`doctor` 和 `verify` 保持
其原有 Artifact 与 Verify Contract。只有 schema v3 进入 strict Verify。

## Workflow Profiles

新建 Manifest 使用 `schemaVersion: 3`，并显式选择 Profile。三种 Profile 都只持久化一份
`plan.md`；Profile 决定计划深度和 Gate，不再决定规划文件数量：

| Profile | 适用场景 | 持久规划产物 | Verify | 独立 Review |
| --- | --- | --- | --- | --- |
| `FULL` | 产品行为、架构、治理、安全或高风险变化 | 完整 Feature Plan | 必须 | 必须 |
| `LIGHTWEIGHT` | 范围清晰、中低风险且不需要完整多阶段设计的变化 | 精简 Feature Plan | 必须 | 必须 |
| `FAST` | 无行为变化、低风险、可逆且可机械验证的操作 | 最小 Feature Plan | 必须 | 按 Plan 中的风险判定 |

依赖或版本、权限或安全、持久数据、源码行为、协议或治理规则变化不得使用 `FAST`。
历史 `schemaVersion: 1/2` Manifest 不要求迁移，原有路径与 Artifact Contract 继续有效。

## Parallel Execution

Manifest v2/v3 可用 `execution` 描述 Task DAG。调度器校验依赖、递归层级、Role Scope 与
Scope 冲突，输出一个确定性的可执行 Wave；它不会启动 Agent，也不会修改 Manifest。
Root Workflow Coordinator 按 Wave 分派 Worker，并保持控制面单写者。

```bash
scripts/harness.sh schedule <feature>
```

只有真正独立、能缩短关键路径的工作才应 fan-out。子任务过度串行时，应继续拆出独立
分支并由父级 fan-in，但 `maxWorkers` 是整棵任务树共享的上限，不能按层重复计算。

## Gate Evidence

聊天和临时 Worker 回报可以消失，Gate 证据不能消失。持久证据按 Gate 聚合，而不是按
Agent 数量生成：

- 一个 Feature 保留一份规划 Plan；一个 Gate 保留一份聚合执行证据；
- 叶子 Agent 返回结构化结果，由父级或 Coordinator 合并；
- RED、Verify 和 Review 仍使用不可覆盖、绑定 Revision 与 Commit 的报告；
- UI Feature 的 Screenshot Plan 绑定紧凑屏/大字体场景，Run 保存 PNG 与 hierarchy 索引，
  独立 Review 查看原图；
- 中间研究笔记只有具有跨 Gate 或长期价值时才进入仓库。

只有 Workflow Coordinator Agent 可以在满足 Gate 后推进 Feature Manifest 状态。
实现参与者不能裁决最终 Review Verdict。

## Harness Commands

```bash
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh android
scripts/harness.sh all
scripts/harness.sh protocol
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh control-test
scripts/harness.sh screenshot-test <feature>
scripts/harness.sh schedule <feature>
scripts/harness.sh verify <feature> [--run-id <run-id>]
scripts/harness.sh validate-feature <feature> [--phase protocol|verify|review|complete]
scripts/harness.sh transition <feature> <target> --expected-status <status> --expected-revision <revision> --role <role> [--evidence <sidecar>] [--implementation-commit <40hex>] [--dry-run]
scripts/harness.sh complete <feature> --expected-status <status> --expected-revision <revision> [--dry-run]
scripts/harness.sh doctor
scripts/harness.sh ci-validate <base-commit> <head-commit>
```

这些入口从任意工作目录都先定位实际仓库根。`validate-feature` 与 `doctor` 不写状态；
`transition` / `complete` 在每个 Manifest 的持久锁内重新读取并比较期望源状态和 Revision，
然后原子替换并同步目录；并发陈旧写者只能有一个成功。首次实现和 Review 返工进入
`IMPLEMENTED` 时，`--implementation-commit` 都必填且必须绑定当前 HEAD；Task DAG 的覆盖
只来自已验证真实 Task Diff 的并集，不来自声明 Scope。
`ci-validate` 校验真实 Base→Head Manifest 转换、Revision-bound Plan/Screenshot Plan、治理
Owner、append-only Evidence 和 Git
对象绑定。它只为历史 active schema-v3 → strict Head 提供一次性的保守迁移分支；一般 active
缺少 `control` 仍然 fail closed。

## Mechanical Checks And Attestations

控制模块机械检查 Manifest 类型与状态、声明 Scope 和真实 Git Diff、Evidence Sidecar 的路径、
Revision/Commit/Gate 绑定、测试新鲜度，以及声明的 Reviewer/Implementer 一致性。Reviewer
是否对应现实中的独立身份不能由仓库字段证明；实际变化是否触发更高 Profile 也包含语义
判断。后两项是声明与独立 Review 的 attestation，不得描述为已被自动证明。

## Reference

- Harness v4 流程图：[`Draw.io`](diagrams/harness-v4-flow.drawio) ·
  [`PNG`](diagrams/harness-v4-flow.png)
- 工作流与 Profile：[`workflow.md`](workflow.md)
- 角色和并行授权：[`roles.md`](roles.md)
- Gate 与 Task Contract：[`contracts.md`](contracts.md)
- 产物和 Manifest Schema：[`artifacts.md`](artifacts.md)
- Android 与 Harness Review：[`review-checklist.md`](review-checklist.md)
