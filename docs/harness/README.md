# Liora Agent-Neutral Harness v2

这个目录定义 Liora 的 AI Harness 协议。它不绑定任何具体 AI 编码 Agent，而是把
需求、角色、输入输出、验证和复盘沉淀为仓库内可迁移的工程产物。

## Core Idea

不要让工程适配某个 AI Agent；让所有 AI Agent 适配工程协议。

任何 Agent 或人类开发者进入项目后，都应先阅读根目录
[`HARNESS.md`](../../HARNESS.md)，再按功能清单指向的内容工作。

Android Module、MVI、Flow、Coroutines、组件化和服务化必须遵守
[`architecture/android-architecture.md`](architecture/android-architecture.md)。

## Control Plane

每个功能都有一个唯一状态源：

```text
docs/harness/features/<feature>.json
```

功能清单只保存状态、当前角色、产物引用和验证要求。需求与设计正文仍保存在可读的
Markdown 产物中。

## Workflow Diagram

![Liora Harness v2 工作流](diagrams/harness-v2-flow.svg)

- Android Studio / GitHub 预览：[`harness-v2-flow.svg`](diagrams/harness-v2-flow.svg)
- PNG 预览：[`harness-v2-flow.png`](diagrams/harness-v2-flow.png)
- draw.io 可编辑源文件：[`harness-v2-flow.drawio.xml`](diagrams/harness-v2-flow.drawio.xml)

源文件修改后重新生成预览：

```bash
scripts/export-harness-diagram.sh
```

## First Practice Thread

第一条实践链路是家庭任务 v1：

```text
features/family-task-v1.json
  -> requests/family-task-v1.md
  -> specs/family-task-v1.spec.md
  -> architecture/family-task-v1.arch.md
  -> test-plans/family-task-v1.test.md
  -> runs/family-task-v1.<run-id>.run.md
  -> reviews/family-task-v1.<review-id>.review.md
  -> decision-log.md
```

这条链路先聚焦纯 Kotlin 领域层，不接数据库、UI、同步和账号系统。

## Harness Commands

```bash
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh android
scripts/harness.sh all
scripts/harness.sh protocol
scripts/harness.sh verify family-task-v1
```

## Rule Of Thumb

每一次 Agent 参与都必须留下一个可读产物。聊天内容可以消失，工程产物必须留下。
只有 Workflow Coordinator Agent 可以在满足 Gate 后推进 Feature Manifest 状态。
