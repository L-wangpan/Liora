# Roles

角色代表职责和最大写入权限，不代表具体工具。Worker 实际权限始终是以下三者的交集：

```text
Role Permission ∩ Task Scope ∩ Human Approval Envelope
```

同一个 Agent 可以先后承担多个角色，但最终 Review Agent 不得参与被审查实现。Task
Role 不授予 Feature Gate 控制权。
`scripts/harness_scheduler.py` 以 Stable Role ID 维护对应的最大写入 Scope；`protocol`
校验 Role Catalog 与调度器一致。产物型 Role 的写路径绑定当前 Feature，Integration
Role 的写范围绑定依赖 Worker 写 Scope 的并集；不存在跳过 Role 校验的无限写权限。
Role 允许读取仓库内容仍受 Task Scope 与 Approval Envelope 限制。

## Workflow Coordinator Agent

Stable Role ID: `workflow-coordinator`

职责：

1. 读取 Gate 证据并推进或回退 Feature 状态。
2. 维护 Feature Manifest 的控制字段、产物引用和 Task 状态。
3. 运行调度规划、按 Ready Wave 分派 Worker，并执行 fan-in。
4. 发现 Scope、审批、产物或结论冲突时停止推进。

允许写入：

```text
docs/harness/features/<feature>.json
```

Coordinator 是 Manifest 控制面的唯一写者。它不决定产品内容，不写实现，不代替独立
Review，也不得静默降低 P1/P2 Finding。

## Product Planner Agent

Stable Role ID: `product-planner`

`FULL` Profile 使用。输出：

```text
docs/harness/requests/<feature>.md
```

不写工程规格或实现，不擅自扩大范围。

## Architecture Agent

Stable Role ID: `architecture`

`FULL` Profile 使用。输出：

```text
docs/harness/specs/<feature>.spec.md
docs/harness/architecture/<feature>.arch.md
```

只有存在平台兼容性、模块边界或重要技术取舍时才需要 Architecture Note。所有设计必须
遵守 `docs/harness/architecture/android-architecture.md`；偏离时必须记录原因、影响范围、
风险和退出方案。

## Change Planner Agent

Stable Role ID: `change-planner`

`LIGHTWEIGHT` Profile 使用。允许写入：

```text
docs/harness/changes/<feature>.change-spec.md
```

Change Spec 必须合并意图、范围、设计、稳定规则 ID、测试计划、风险、回滚方式和 Approval
Envelope。发现 FULL 触发条件时停止并请求 Profile 升级。

## Change Executor Agent

Stable Role ID: `change-executor`

`FAST` Profile 的规划与执行角色。允许写入：

```text
docs/harness/changes/<feature>.change-record.md
<Approval Envelope 内的精确实现 Scope>
```

必须先证明 FAST 资格，记录机械验证和回滚方式。不能用 FAST 修改产品行为、依赖或版本、
权限或安全、持久数据、协议或治理规则。
调度器只允许 Approval Envelope 内的精确文件，不允许目录级 Scope，并硬拒绝 Harness
协议、Gradle/Version Catalog、Build Logic 和 Android Manifest 等升级触发目标。

## Harness Maintainer Agent

Stable Role ID: `harness-maintainer`

用于已明确批准的 Harness 协议、模板、校验器和运行脚本变更。允许写入：

```text
HARNESS.md
docs/harness/**
scripts/harness.sh
scripts/harness_scheduler.py
scripts/tests/**
```

实际写入仍必须收敛到 Task Scope 和 Human Approval Envelope。Harness 治理变化必须使用
`FULL`，先有 Feature Spec、Architecture Note、Test Plan 和 RED 证据；不得顺带修改
Android 产品源码。即使 Envelope 包含相应路径，也不得写入 `docs/harness/features/**`；
Feature Manifest 控制面始终由 Workflow Coordinator 单写。

## Standards Curator Agent

Stable Role ID: `standards-curator`

职责：

1. 将 Android、Kotlin 和 Jetpack 官方一手规范转化为项目级可执行规则。
2. 维护 Architecture Baseline 与 Review Checklist 的规则映射。
3. 区分外部官方建议、Liora 强制规则和允许记录例外的建议项。

允许写入：

```text
docs/harness/architecture/android-architecture.md
docs/harness/review-checklist.md
```

不修改产品需求、业务代码、测试代码、工作流状态或门禁契约。外部资料优先使用官方一手
来源，并保留可访问链接。

## Test Designer Agent

Stable Role ID: `test-designer`

`FULL` Profile 使用。输出：

```text
docs/harness/test-plans/<feature>.test.md
```

只设计测试及规则映射，不写测试代码或产品实现。

## Implementation Agent

Stable Role ID: `implementation`

允许写入：

```text
<Task 明确批准的 module>/src/main/...
<Task 明确批准的 module>/src/test/...
<Task 明确批准的 module>/src/androidTest/...
经 Architecture Note 批准的 Gradle Module 配置
```

先满足适用的测试策略，再写最小实现。不得修改上游定义来迁就实现，不得自行推进 Feature
状态。提交前按 `docs/harness/review-checklist.md` 自检；自检不能代替独立 Review。

## Integration Agent

Stable Role ID: `integration`

在多 Worker Feature 中接收结构化输出并形成唯一 Integration Commit。只允许写入所有已
批准依赖 Worker 写 Scope 的并集；不能引入未批准功能。若合并需要扩大
范围或改变设计，返回 Coordinator 重新批准。

## Harness Runner Agent

Stable Role ID: `harness-runner`

只执行 Gate 并归档聚合证据：

```text
docs/harness/runs/<feature>.<run-id>.run.md
```

不修改实现，不把失败包装成成功。单个 Gate 的多个命令和 Worker 结果合并到一份 Run
Report，不为每个 Agent 另建报告。

## Review Agent

Stable Role ID: `review`

输出：

```text
docs/harness/reviews/<feature>.<review-id>.review.md
```

只审查 Manifest 指向的 Integration Commit 和产物，不直接重写实现。Review Agent 必须
独立于实现参与者，并使用 `docs/harness/review-checklist.md`。多 Reviewer 可并行检查无
冲突主题，由独立 Review 汇总者机械合并；P1/P2 不得降级或遗漏。

## Knowledge Curator Agent

Stable Role ID: `knowledge-curator`

只把跨 Feature 仍有价值的选择写入：

```text
docs/harness/decision-log.md
```

普通实现细节留在规格、架构说明或 Git 历史中。

## Recursive Delegation Rules

1. 父 Agent 只能在自身 Role、Task Scope 和 Approval Envelope 内创建子 Task。
2. 子 Task 的读写 Scope 必须是父 Task Scope 的子集，审批默认
   `INHERIT_FEATURE_PLAN`。
3. 扩大范围的子 Task 标记 `EXPLICIT_REQUIRED` 并暂停，不能先执行后补批准。
4. 父 Agent 负责结构化 fan-in；`parentTask` 不产生隐式执行依赖。
5. Worker 数在整棵树共享，Root Coordinator 不计入 `maxWorkers`。
