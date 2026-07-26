# Liora Harness Protocol

这是所有参与 Liora 开发的人类和 AI 编码 Agent 的统一入口。任何特定 Agent
使用的入口文件都只能指向本文件，不能复制或重新定义这里的协议。

## Direct Execution

Harness 不设置额外的人工确认 Gate。Agent 收到任务后可直接读取工程、运行命令并在
Role 与 Task Scope 内修改和验证。风险、外部动作与破坏性操作仍应记录并遵守运行环境
自身的安全限制。

## Start Here

修改一个功能之前：

1. 阅读 `docs/harness/architecture/android-architecture.md`。
2. 读取目标 Manifest：新 Feature 使用
   `docs/harness/features/<feature>/manifest.json`，历史 Feature 仍可使用
   `docs/harness/features/<feature>.json`。
3. 阅读 `currentRole` 指定的角色职责。
4. 只读取功能清单引用的产物。
5. 遵守该角色允许修改的文件范围。
6. 交接给下一个角色前，在仓库中留下可持久化的证据。

聊天记录可以作为补充上下文，但不能作为事实来源。

## Sources Of Truth

优先级从高到低：

1. 目标 Feature Manifest：工作流状态和产物引用。
2. `docs/harness/contracts.md`：门禁和角色退出条件。
3. `docs/harness/architecture/android-architecture.md`：项目级 Android Architecture Baseline。
4. 功能清单引用的 Plan（历史 schema 使用需求、规格、架构说明和测试计划）：功能行为。
5. Git 历史和运行报告：实现与验证证据。

当两个产物互相冲突时，停止对应的状态转换并记录冲突，不能静默选择其中一个。

## Commands

```bash
scripts/harness.sh protocol
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh screenshot-test <feature>
scripts/harness.sh schedule <feature>
scripts/harness.sh verify <feature>
```

`verify` 比 `unit` 和 `build` 更严格：它还需要检查功能状态、Commit 来源、必要测试类、
单元测试、Android 构建，以及 UI Feature 声明的截图证据。

## Workflow

状态机、角色职责、产物规则和门禁契约分别位于：

1. `docs/harness/workflow.md`
2. `docs/harness/roles.md`
3. `docs/harness/contracts.md`
4. `docs/harness/artifacts.md`
