# Roles

角色代表职责和最大写入权限，不代表具体工具。Worker 实际权限是以下两者的交集：

```text
Role Permission ∩ Task Scope
```

同一个 Agent 可以先后承担多个角色，但最终 Review Agent 不得参与被审查实现。Task
Role 不授予 Feature Gate 控制权。
`scripts/harness_scheduler.py` 以 Stable Role ID 维护对应的最大写入 Scope；`protocol`
校验 Role Catalog 与调度器一致。产物型 Role 的写路径绑定当前 Feature，Integration
Role 的写范围绑定依赖 Worker 写 Scope 的并集；不存在跳过 Role 校验的无限写权限。
Role 允许读取仓库内容仍受 Task Scope 限制。

Stable Role ID 与人类可读名称由 Scheduler 的单一 Role Catalog 派生。strict Manifest 若
保留 `currentRoleDisplayName`，其值必须与 `currentRole` 精确匹配；`transition` 同步写入两者。
缺少 display 字段的历史 Manifest 不因渐进严格而被批量改写。

## Plan Integrator Agent

Stable Role ID: `plan-integrator`

schema v3 使用。接收产品、架构与测试角色的结构化结论，将它们合并成当前 Feature 唯一的
规划文档：

```text
docs/harness/features/<feature>/plan.md
```

只负责消除重复、标明冲突并保持各章节完整，不替代各专业角色作出新的产品或架构决定。
Manifest、Run、Review 与截图证据仍是独立控制或证据文件。

## Workflow Coordinator Agent

Stable Role ID: `workflow-coordinator`

职责：

1. 读取 Gate 证据并推进或回退 Feature 状态。
2. 维护 Feature Manifest 的控制字段、产物引用和 Task 状态。
3. 运行调度规划、按 Ready Wave 分派 Worker，并执行 fan-in。
4. 发现 Scope、审批、产物或结论冲突时停止推进。

允许写入：

```text
docs/harness/features/<feature>/manifest.json       # schema v3
docs/harness/features/<feature>.json                # schema v1/v2
```

Coordinator 是 Manifest 控制面的唯一写者。它不决定产品内容，不写实现，不代替独立
Review，也不得静默降低 P1/P2 Finding。

`Root` 描述编排关系：Root Coordinator 维护唯一控制面并按 Wave 调度 Worker；它不代表
现实身份认证，也不把 Coordinator 权限传递给被编排 Worker。Worker 仍只能写
`Role Permission ∩ Task Scope`。

## Product Planner Agent

Stable Role ID: `product-planner`

参与 schema v3 时返回结构化产品结论，由 Plan Integrator 合并；历史 schema v1/v2 `FULL`
输出：

```text
docs/harness/requests/<feature>.md
```

不写工程规格或实现，不擅自扩大范围。

## Architecture Agent

Stable Role ID: `architecture`

参与 schema v3 时返回结构化规格/架构结论，由 Plan Integrator 合并；历史 schema v1/v2
`FULL` 输出：

```text
docs/harness/specs/<feature>.spec.md
docs/harness/architecture/<feature>.arch.md
```

只有存在平台兼容性、模块边界或重要技术取舍时才需要 Architecture Note。所有设计必须
遵守 `docs/harness/architecture/android-architecture.md`；偏离时必须记录原因、影响范围、
风险和退出方案。

## Change Planner Agent

Stable Role ID: `change-planner`

schema v3 返回结构化变更计划，由 Plan Integrator 合并；历史 schema v2 `LIGHTWEIGHT`
允许写入：

```text
docs/harness/changes/<feature>.change-spec.md
```

Change Spec 必须合并意图、范围、设计、稳定规则 ID、测试计划、风险和回滚方式。
发现 FULL 触发条件时升级 Profile。

## Change Executor Agent

Stable Role ID: `change-executor`

`FAST` Profile 的规划与执行角色。schema v3 的规划结论由 Plan Integrator 合并；历史
schema v2 允许写入：

```text
docs/harness/changes/<feature>.change-record.md
<Task 声明的精确实现 Scope>
```

必须先证明 FAST 资格，记录机械验证和回滚方式。不能用 FAST 修改产品行为、依赖或版本、
权限或安全、持久数据、协议或治理规则。
调度器只允许 Task 声明的精确文件，不允许目录级 Scope，并硬拒绝 Harness
协议、Gradle/Version Catalog、Build Logic 和 Android Manifest 等升级触发目标。

## Harness Maintainer Agent

Stable Role ID: `harness-maintainer`

用于 Harness 协议、模板、校验器和运行脚本变更。允许写入：

```text
.github/workflows/harness.yml
AGENTS.md
HARNESS.md
docs/harness/**                                      # 不含 Feature Bundle 与 Gate Evidence
scripts/harness.sh
scripts/harness_control.py
scripts/harness_scheduler.py
scripts/screenshot_validator.py
scripts/tests/**
```

其中 `.github/workflows/harness.yml` 与 `scripts/harness_control.py` 是精确实现 Scope，不授予
其他 workflow 或任意 Python 脚本写权限。实际写入仍必须收敛到 Task Scope。Harness 治理
变化必须使用 `FULL`：schema v3 先有覆盖
规格、架构和测试设计的 Feature Plan 与 RED 证据；历史 schema v1/v2 保持 Feature Spec、
Architecture Note、Test Plan 和 RED 证据。不得顺带修改 Android 产品源码，也不得写入
`docs/harness/features/**`、`docs/harness/runs/**`、`docs/harness/reviews/**` 或
`docs/harness/screenshots/**`。Feature Manifest 控制面始终由 Workflow Coordinator 单写；
Gate Evidence 始终由 Harness Runner / Review Agent 写。

CI 对 Harness Maintainer 治理路径执行 Git Base→Head 校验。治理 Diff 必须由同一范围内发生
变化且已经完成的 strict `FULL` Feature 所有：该 Feature 的 `control.writeScopes` 覆盖每个
治理路径，并绑定当前 Revision 的 RED、通过的 Verify 和已批准的独立 Review Evidence。
新增 Feature 必须 strict；删除或重命名 Bundle Manifest 直接失败。CI 从两个 Commit 快照
读取 Manifest 及其引用的 Evidence，不以工作区最终文件或自报的 `previousStatus` 代替历史；
已存在的 Run、Review 与 Screenshot Evidence 保持 append-only，修改、删除或重命名均失败。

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

参与 schema v3 时返回结构化测试结论，并可写当前 Bundle 的 `screenshot-plan.json`；历史
schema v1/v2 `FULL` 输出：

```text
docs/harness/test-plans/<feature>.test.md
docs/harness/screenshot-plans/<feature>.json
docs/harness/features/<feature>/screenshot-plan.json
```

只设计测试及规则映射，不写测试代码或产品实现。UI Feature 同时输出 Screenshot Plan，
声明设备 Profile、场景、证据路径与自动几何断言。

## Implementation Agent

Stable Role ID: `implementation`

允许写入：

```text
<Task 声明的 module>/src/main/...
<Task 声明的 module>/src/test/...
<Task 声明的 module>/src/androidTest/...
经 Architecture Note 声明的 Gradle Module 配置
```

先满足适用的测试策略，再写最小实现。不得修改上游定义来迁就实现，不得自行推进 Feature
状态。提交前按 `docs/harness/review-checklist.md` 自检；自检不能代替独立 Review。

## Integration Agent

Stable Role ID: `integration`

在多 Worker Feature 中接收结构化输出并形成唯一 Integration Commit。只允许写入依赖
Worker 写 Scope 的并集；不能引入规格外功能。若合并需要扩大范围或改变设计，返回
Coordinator 更新规划。

## Harness Runner Agent

Stable Role ID: `harness-runner`

只执行 Gate 并归档聚合证据：

```text
docs/harness/runs/<feature>.<run-id>.run.md
docs/harness/screenshots/<feature>/<run-id>/**
docs/harness/features/<feature>/evidence/runs/<run-id>.md
docs/harness/features/<feature>/evidence/runs/<run-id>.meta.json
docs/harness/features/<feature>/evidence/screenshots/<run-id>/**
```

不修改实现，不把失败包装成成功。单个 Gate 的多个命令和 Worker 结果合并到一份 Run
Report，不为每个 Agent 另建报告。
UI Feature 依据 Screenshot Plan 采集/归档 PNG 与 UIAutomator hierarchy，执行
`screenshot-test`，并在 Run Report 中索引每个 Scenario。

## Review Agent

Stable Role ID: `review`

输出：

```text
docs/harness/reviews/<feature>.<review-id>.review.md
docs/harness/features/<feature>/evidence/reviews/<review-id>.md
docs/harness/features/<feature>/evidence/reviews/<review-id>.meta.json
```

只审查 Manifest 指向的 Integration Commit 和产物，不直接重写实现。Review Agent 必须
使用未参与实现的独立 Context，并遵守 `docs/harness/policy.json`：SOLO 允许同一开发者，
TEAM 还要求不同 Git 作者。审查使用 `docs/harness/review-checklist.md`。多 Reviewer 可并行检查无
冲突主题，由独立 Review 汇总者机械合并；P1/P2 不得降级或遗漏。
UI Feature 必须实际查看 Scenario 图片；自动边界检查不能替代视觉 Review。

Run Markdown 与 Run Sidecar 只能由 Harness Runner 写；Review Markdown 与 Review Sidecar
只能由 Review Agent 写。Harness Maintainer 可以维护模板和校验实现，但不能代写 Feature
Evidence。Reviewer ID、Git 作者与 Context 声明可被机械检查，现实身份和 Context 是否真实
独立仍是 Review Agent 的 attestation。

## Knowledge Curator Agent

Stable Role ID: `knowledge-curator`

只把跨 Feature 仍有价值的选择写入：

```text
docs/harness/decision-log.md
```

普通实现细节留在规格、架构说明或 Git 历史中。

## Recursive Delegation Rules

1. 父 Agent 只能在自身 Role 与 Task Scope 内创建子 Task。
2. 子 Task 的读写 Scope 必须是父 Task Scope 的子集。
3. 需要扩大范围时由 Coordinator 更新 Task Plan，不进入人工确认状态。
4. 父 Agent 负责结构化 fan-in；`parentTask` 不产生隐式执行依赖。
5. Worker 数在整棵树共享，Root Coordinator 不计入 `maxWorkers`。
