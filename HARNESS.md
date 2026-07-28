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
2. 阅读 `docs/harness/policy.json`，确认当前 `SOLO | TEAM` 协作模式。
3. 读取目标 Manifest：新 Feature 使用
   `docs/harness/features/<feature>/manifest.json`，历史 Feature 仍可使用
   `docs/harness/features/<feature>.json`。
4. 阅读 `currentRole` 指定的角色职责。
5. 只读取功能清单引用的产物。
6. 遵守该角色允许修改的文件范围。
7. 交接给下一个角色前，在仓库中留下可持久化的证据。

聊天记录可以作为补充上下文，但不能作为事实来源。

## Sources Of Truth

优先级从高到低：

1. 目标 Feature Manifest：工作流状态和产物引用。
2. `docs/harness/policy.json`：当前仓库协作模式。
3. `docs/harness/contracts.md`：门禁和角色退出条件。
4. `docs/harness/architecture/android-architecture.md`：项目级 Android Architecture Baseline。
5. 功能清单引用的 Plan（历史 schema 使用需求、规格、架构说明和测试计划）：功能行为。
6. Git 历史和运行报告：实现与验证证据。

当两个产物互相冲突时，停止对应的状态转换并记录冲突，不能静默选择其中一个。

## Commands

```bash
scripts/harness.sh protocol
scripts/harness.sh validate-policy
scripts/harness.sh unit
scripts/harness.sh build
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

`verify` 比 `unit` 和 `build` 更严格：它还需要检查功能状态、Commit 来源、必要测试类、
单元测试、Android 构建，以及 UI Feature 声明的截图证据。执行任何 Gate 命令前，Verify
会证明声明 Scope 内的当前实现内容与 `implementationCommit` 一致；目标 Manifest 的合法
控制转换、精确的 Bundle 锁和目标 Bundle 新增 regular Evidence 不作为实现漂移。随后所有
Gate 命令都在由该 Commit 创建的隔离 detached snapshot 中运行，不执行 Coordinator 工作树。
snapshot 只会从安全的本机 `local.properties` 桥接一个绝对 `sdk.dir`，生成只含该字段的临时
配置；API Key 和其他本机属性不会复制。Secrets 必须通过显式环境变量或 Gradle 安全配置提供。

所有命令都先定位 `scripts/harness.sh` 所属仓库，因此可从任意工作目录调用。strict Feature
只能由 `transition` / `complete` 推进；`doctor` 只输出诊断，不修改 Manifest。
`RED_CONFIRMED -> IMPLEMENTED` 与 `CHANGES_REQUIRED -> IMPLEMENTED` 都必须同时传入
`--implementation-commit`；Harness 在同一次原子转换中绑定当前 HEAD、核对 Feature/Task
真实 Diff，返工边还会清空被拒绝 Commit 的 Verify/Review 绑定。

## Control Boundaries

新建和活动 schema v3 Feature 必须声明 strict `control`；活动 schema v1/v2 继续使用原有
Legacy Contract 和 Verify 路径，缺少该字段的历史 `DONE` Feature 只按 `LEGACY_FROZEN`
读取。Root Workflow Coordinator 负责调度各 Role Worker，并且是
Manifest 状态、Revision、Role、引用与 Task 状态的唯一写者；“Root”表示编排树根，不扩大
任何 Worker 的 Role 或 Task Scope。Run Evidence 只能由 Harness Runner 生成，Review
Evidence 只能由独立 Review Agent 生成。

Harness 可以机械校验声明的 Scope、Git Diff、状态转换、Evidence 绑定，以及 Reviewer ID
与 Review Context 是否满足当前 `SOLO | TEAM` 协作契约。它不能证明外部身份或 Context
真实性，也不能仅凭字段判断某项语义变化是否本应升级 Profile；这些仍需参与者声明与独立
Review 佐证。

## Workflow

状态机、角色职责、产物规则和门禁契约分别位于：

1. `docs/harness/workflow.md`
2. `docs/harness/roles.md`
3. `docs/harness/contracts.md`
4. `docs/harness/artifacts.md`
