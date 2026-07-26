# Decision Log

## 2026-07-25：Agent 中立 Harness

Decision：

Liora 的 AI Harness 不绑定任何具体 AI 编码 Agent。工程通过 `docs/harness/` 中的
角色、契约、模板和验证脚本约束 Agent 行为。

Why：

这样可以让 Codex、Claude Code、Cursor、Gemini CLI 或人类开发者通过同一套工程
协议协作，避免流程被某个工具的上下文和习惯锁定。

Consequence（已由 2026-07-26 Feature Bundle 决策取代）：

旧 schema Feature 按原格式保留；新 Feature 不再要求分别生成产品需求、工程规格和测试计划。

## 2026-07-26：Feature Bundle 与单一规划文件

Decision：

新 Feature 使用 schema v3 Bundle。每个 Feature 只有一份 `plan.md` 作为规划事实源；Manifest
保持独立控制面，Run、Review 和 Screenshot Evidence 保持独立、不可覆盖。

Why：

按角色拆分多份规划文件带来重复内容和查找成本，也会让并行 Agent 数量错误地决定文件
数量。单 Plan 通过结构化输出和 `plan-integrator` fan-in 保留专业分工，同时显著降低未来
文件增长。

Consequence：

FULL/LIGHTWEIGHT/FAST 只改变 Plan 深度和 Gate，不改变规划文件数量。历史 schema v1/v2
不批量迁移；一个 Feature 的失败、验证和审查历史仍以独立 Evidence 保留。

## 2026-07-25：家庭任务 v1 从领域层开始

Decision：

家庭任务 v1 先只做纯 Kotlin 领域层和 JVM 单元测试，不接 UI、数据库、账号、同步
和通知。

Why：

第一条 Harness 链路的目标是验证 Agent 协作协议，而不是一次性完成产品功能。领域层
最适合练习测试先行、审查和运行报告。

Consequence：

第一版成功标准是 `scripts/harness.sh unit` 和 `scripts/harness.sh build` 通过。

## 2026-07-25：Gradle Version Catalog 作为统一构建入口

Decision：

Liora 使用 `gradle/libs.versions.toml` 统一声明 Android SDK、构建插件和第三方 Library
的坐标与版本。Module 构建脚本只通过类型安全 Alias 和 Version Accessor 使用这些声明。

Why：

随着业务 Module 增加，分散的版本和坐标容易漂移，也增加升级与审查成本。Gradle 原生
Version Catalog 能提供单一入口和类型安全访问器，不需要引入 `buildSrc` 或过早建设
Convention Plugin。

Consequence：

新增插件、第三方 Library 或 Android SDK 版本时先更新 Catalog，再在 Module 中引用。
应用发布版本、Java 工具链和 Gradle Wrapper 继续保留在各自专用配置位置。

## 2026-07-25：项目级 Android、Kotlin 与 MVI 编码规范

Decision：

Liora 使用带稳定 Rule ID 的 Architecture Baseline 和统一 Review Checklist 约束后续
Feature。用户可见文本进入 Android String Resource；稳定业务值按最小职责边界命名或
强类型化，不建立无边界全局 `Constants`。MVI 采用 Android 官方 UDF/SSOT 与 State-first：
ViewModel 默认处理事件并更新 UI State，Channel/SharedFlow Effect 只作为具有完整
Architecture Note 的例外。

Why：

统一规则能让不同开发者和 Agent 使用同一套可验证标准，并支持本地化、不可变状态、
结构化并发和稳定 Module 边界。State-first 可以减少配置变化或未订阅期间的一次性事件丢失，
也避免把业务状态隐藏在不可恢复的 Effect 中。

Consequence：

Implementation Agent 提交前按 Checklist 自检；独立 Review 必须覆盖所有适用类别并引用
Rule ID。Effect 例外必须记录理由、范围、投递风险、验证证据和退出方案。
