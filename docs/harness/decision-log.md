# Decision Log

## 2026-07-25：Agent 中立 Harness

Decision：

Liora 的 AI Harness 不绑定任何具体 AI 编码 Agent。工程通过 `docs/harness/` 中的
角色、契约、模板和验证脚本约束 Agent 行为。

Why：

这样可以让 Codex、Claude Code、Cursor、Gemini CLI 或人类开发者通过同一套工程
协议协作，避免流程被某个工具的上下文和习惯锁定。

Consequence：

后续每个功能都需要留下产品需求、工程规格、测试计划、运行报告、审查报告和关键决策。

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
