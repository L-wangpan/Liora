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
scripts/harness.sh screenshot-test <feature>
scripts/harness.sh schedule <feature>
scripts/harness.sh verify <feature>
```

## Reference

- Harness v4 流程图：[`Draw.io`](diagrams/harness-v4-flow.drawio) ·
  [`PNG`](diagrams/harness-v4-flow.png)
- 工作流与 Profile：[`workflow.md`](workflow.md)
- 角色和并行授权：[`roles.md`](roles.md)
- Gate 与 Task Contract：[`contracts.md`](contracts.md)
- 产物和 Manifest Schema：[`artifacts.md`](artifacts.md)
- Android 与 Harness Review：[`review-checklist.md`](review-checklist.md)
