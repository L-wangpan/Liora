# Harness Feature Bundles v1 Product Request

## Human Intent

审计 `docs/harness` 全部文件后，减少每个 Feature 的规划文件数量。一个功能应尽可能聚合为
一份完整文件，但不能牺牲机器状态、Commit 绑定、独立 Review 和 UI 截图证据。

## Scenario

人类或 Agent 开始一个新 Feature 时，只需要定位一个 Feature 目录和一份完整 Plan，而不必
在 Request、Spec、Architecture、Test Plan 四个目录之间跳转。并行 Agent 的研究结果由
Plan Integrator 汇总，不要求每个 Agent 生成 Markdown。

## MVP Scope

1. 新增 schema v3 Feature Bundle，旧 schema v1/v2 原地兼容。
2. schema v3 使用 `manifest.json`、`plan.md` 和 `evidence/`。
3. FULL、LIGHTWEIGHT、FAST 都只要求一个 Plan；Profile 决定 Plan 必填章节和 Gate。
4. Run、Review、Screenshot Evidence 保持独立、不可覆盖。
5. Harness 命令可透明定位旧平铺 Manifest 与新 Bundle Manifest。
6. 修复已发现的模板、Decision Log 和状态审计问题。

## Non-Goals

1. 不批量迁移或删除历史 Feature、Run、Review、截图。
2. 不把二进制截图嵌入 Markdown。
3. 不降低 FULL 的 RED、Verify、独立 Review 或 UI 截图要求。
4. 不修改 Android 产品代码、依赖或构建版本。

## Success Criteria

1. 一个 schema v3 Feature 只使用一份 `plan.md` 表达意图、规格、架构、测试和风险。
2. v1/v2 的 12 个现有 Manifest 继续通过 Protocol。
3. schema v3 的路径、Plan 章节、Role Scope、Verify 与截图声明均有自动测试。
4. Harness 文档明确“一份规划文件，不是一份总文件”。
5. Scheduler、Screenshot Validator 和 Protocol 测试全部通过。

## Assumptions

1. Git History 是实现差异来源，但不能替代当前 Gate 的关键验证证据。
2. 历史文件只审计和标记，不在本 Feature 中做破坏性清理。
