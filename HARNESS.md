# Liora Harness Protocol

这是所有参与 Liora 开发的人类和 AI 编码 Agent 的统一入口。任何特定 Agent
使用的入口文件都只能指向本文件，不能复制或重新定义这里的协议。

## Human Approval Gate

本 Gate 适用于所有 Agent、Role 和 Feature，并且优先于后续工作流规则。

在执行以下任何操作之前，Agent 必须先向用户说明方案并等待明确确认：

1. 读取或搜索工程文件。
2. 运行命令、测试、构建或脚本。
3. 创建、修改、移动或删除文件。
4. 调用会访问工程、外部服务或本机环境的工具。
5. 执行 Git、发布、部署或其他会改变状态的操作。

执行前说明必须包含：

1. 对目标的理解。
2. 准备采用的实现思路。
3. 预计读取或修改的文件与系统。
4. 验证方式。
5. 已知风险和影响范围。

只有用户明确回复“确认”“执行”或同等含义的授权后，Agent 才能执行。授权只覆盖
已经说明的范围；如果执行过程中需要改变方案、扩大范围或引入新的重要操作，必须暂停
并重新请求确认。

不需要工具和工程上下文即可完成的讨论、解释和方案比较，可以直接回答，但不能顺带
执行任何操作。

## Start Here

修改一个功能之前：

1. 阅读 `docs/harness/architecture/android-architecture.md`。
2. 阅读 `docs/harness/features/<feature>.json`。
3. 阅读 `currentRole` 指定的角色职责。
4. 只读取功能清单引用的产物。
5. 遵守该角色允许修改的文件范围。
6. 交接给下一个角色前，在仓库中留下可持久化的证据。

聊天记录可以作为补充上下文，但不能作为事实来源。

## Sources Of Truth

优先级从高到低：

1. `docs/harness/features/<feature>.json`：工作流状态和产物引用。
2. `docs/harness/contracts.md`：门禁和角色退出条件。
3. `docs/harness/architecture/android-architecture.md`：项目级 Android Architecture Baseline。
4. 功能清单引用的需求、规格、架构说明和测试计划：功能行为。
5. Git 历史和运行报告：实现与验证证据。

当两个产物互相冲突时，停止对应的状态转换并记录冲突，不能静默选择其中一个。

## Commands

```bash
scripts/harness.sh protocol
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh verify <feature>
```

`verify` 比 `unit` 和 `build` 更严格：它还需要检查功能状态、Commit 来源、必要测试类、
单元测试和 Android 构建。

## Workflow

状态机、角色职责、产物规则和门禁契约分别位于：

1. `docs/harness/workflow.md`
2. `docs/harness/roles.md`
3. `docs/harness/contracts.md`
4. `docs/harness/artifacts.md`
