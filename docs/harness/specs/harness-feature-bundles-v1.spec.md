# Harness Feature Bundles v1 Feature Spec

## Source

`docs/harness/requests/harness-feature-bundles-v1.md`

## Rules

### HFB-001 — Bundle Layout

schema v3 Manifest 位于 `docs/harness/features/<feature-id>/manifest.json`，Plan 位于同目录
`plan.md`，运行、审查和截图证据位于 `evidence/` 下的独立子目录。

### HFB-002 — Single Planning Artifact

schema v3 的所有 Profile 只声明 `artifacts.plan`。Plan 必须包含稳定的身份、意图、范围、
规则、架构/设计、风险、测试映射、回滚和结果章节；Profile 可以将不适用章节标为 N/A，
但不能用聊天补全缺失信息。

### HFB-003 — Evidence Separation

Run、Review、Screenshot Plan/PNG/XML/Metadata 不得嵌入 Plan。证据路径必须位于当前 Bundle，
使用唯一 ID，绑定 Feature Revision 与 Integration Commit，且不得覆盖旧证据。

### HFB-004 — Compatibility

schema v1/v2 的路径、Artifact Contract 和命令行为保持不变。`validate-all`、`verify`、
`schedule` 和 `screenshot-test` 必须同时发现平铺 Manifest 与 Bundle Manifest，并拒绝同一
Feature ID 同时存在两份 Manifest。

### HFB-005 — Role And Fan-in

新增 `plan-integrator` Role，负责把 Product、Architecture、Test 等结构化 Worker 结果汇入
唯一 Plan。叶子 Worker 可以只返回 Task Output；无依赖 Worker 不得并发写同一 Plan。

### HFB-006 — Profile Gates

schema v3 仍保留 FULL/LIGHTWEIGHT/FAST：FULL 要求 RED 和独立 Review，LIGHTWEIGHT 要求
独立 Review，FAST 由 Plan 内 `reviewRequired` 决定。聚合文件不能成为降低 Gate 的理由。

### HFB-007 — Template And Decision Consistency

Run 模板使用通用 `Planning Artifact/Profile` 字段；Decision Log 必须记录 v3 已取代“所有
Feature 都生成四份规划文件”的旧结论。

### HFB-008 — Audit Without Destructive Migration

Protocol 应报告或测试控制面完整性。旧 Feature 的过期状态在独立审计结果中列明，但本次
不得伪造 Commit、Review 或完成状态，也不得删除历史证据。

## Boundary Cases

1. Bundle 目录名与 Manifest `featureId` 不一致时失败。
2. 同一个 Feature 同时存在 `<id>.json` 和 `<id>/manifest.json` 时失败。
3. Plan 不存在、越出 Bundle、或缺少必填一级/二级章节时失败。
4. schema v3 使用旧 Artifact Key 或旧 evidence 路径时失败。
5. schema v1/v2 不得被新规则强制迁移。

## Out Of Scope

1. Android Feature 行为。
2. 删除旧 Diagram、Run、Review 或 Screenshot。
3. 自动重写历史 schema。

## Open Questions

无。
