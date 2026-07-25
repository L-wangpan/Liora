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
