# Harness All Feature Migration v1 Plan

## Intent

将剩余 12 个 schema v1/v2 Feature 全部迁入 schema v3 Bundle，降低规划文件分散程度并
统一发现方式。迁移只改变 Harness 组织结构，不改变任何产品行为、历史结论或 Feature 状态。

## Scope

In Scope：12 个平铺 Manifest、其规划文档、Feature Run/Review、DeepSeek 结构化截图证据、
Family Hub 历史未绑定截图，以及所有受影响的仓库内路径引用。

Out Of Scope：修改 Android 源码；伪造未完成 Feature 的 Commit/Run/Review；删除不可变
Evidence；迁移跨 Feature 的 Architecture Baseline、Decision Log、模板或 Diagram。

## Execution Boundaries

Harness Maintainer 执行机械迁移，Workflow Coordinator 维护本迁移 Feature Manifest，
Harness Runner 验证，未参与迁移的 Review Agent 最终审查。迁移通过单一脚本顺序执行，
避免多个 Worker 同时移动共享目录中的文件。

## Rules

- `HFM-001`：迁移后 `docs/harness/features/*.json` 数量为 0，所有 Manifest 位于 Bundle。
- `HFM-002`：每个旧 Feature 的规划内容无损汇入一个符合九章节 Contract 的 `plan.md`。
- `HFM-003`：所有旧 Run/Review/截图均保留，移动到对应 Bundle Evidence，不覆盖同名文件。
- `HFM-004`：Feature ID、Profile、Revision、Status、Previous Status、Provenance、Verification
  和 Blocker 语义保持不变；Artifact 引用更新为 schema v3。
- `HFM-005`：DeepSeek Screenshot Plan/Evidence 使用 schema v3 路径并继续通过验证。
- `HFM-006`：进行中或历史状态异常的 Feature 只迁移结构，不推进状态或补造 Gate。
- `HFM-007`：迁移后的仓库内旧 Harness 路径引用应更新；Git 历史保留来源。

## Architecture And Design

使用确定性迁移脚本读取旧 Manifest 与其 Artifact，创建 Bundle Plan/Manifest，移动全部同
Feature Evidence，并机械更新 Markdown/JSON 中的路径。旧 `execution` 对 DONE Feature 是
历史执行快照且 Role Scope 属于旧 schema；为避免给 schema v3 注入失效授权，将其完整归档
到 Plan 的迁移说明并将新 Manifest `execution` 设为 `null`。未完成 Feature 当前均无 DAG。

Family Hub 的松散 PNG 没有 Run ID/metadata，保留在
`evidence/screenshots/legacy-unbound/`，明确标记为 legacy，而不是伪造结构化证据。

## Risks And Compatibility

主要风险是内容丢失、旧路径悬空、Evidence 重名和 UI Evidence 绑定失效。迁移脚本在写入前
拒绝目标冲突，Plan 内记录所有源 Artifact，完成后检查旧文件清零、Manifest 字段守恒、
路径引用和 Protocol。Git rename/历史可用于追溯原文件。

兼容性：Harness 命令已支持 schema v3；本迁移完成后不再依赖平铺兼容路径，但 v1/v2
Validator 能力仍保留。

## Test And Verification

- `HFM-T001`：RED 时断言存在 12 个平铺 Manifest；迁移后断言为 0、Bundle 总数为 14。
- `HFM-T002`：逐 Feature 比较迁移前后的稳定 Manifest 字段。
- `HFM-T003`：每个 Plan 通过必填章节校验，并包含全部源 Artifact 内容指纹。
- `HFM-T004`：旧 Run/Review/截图文件集合与新 Evidence 文件集合一一对应。
- `HFM-T005`：扫描仓库活动文档和 Manifest，不存在指向已删除旧 Artifact 的路径。
- `HFM-T006`：`protocol`、Scheduler 36 tests、Screenshot Validator 18 tests 通过。
- `HFM-T007`：`screenshot-test deepseek-chat-v1` 继续通过。

本 Feature 不修改 UI，无需新增截图。

## Rollback

回退迁移 Commit 即可恢复所有原路径；迁移不改变 Android 数据或产品代码。

## Result

已完成结构迁移：12 个 Feature、42 份规划 Artifact 和 151 条路径映射；迁移 Inventory 保存
原 Manifest 稳定字段、源文件 SHA-256 和完整 Path Map。当前共有 14 个 Bundle Manifest、
0 个平铺 Manifest。12 个原 Feature 的 Status、Revision 和 Provenance 语义保持不变；
迁移 Commit 为 `a4a18d96096bbc0d2c7f8757275126dbb35906a6`，P3 文案修正后的 Integration
Commit 为 `7ce19efe5fb600784609706e41ac0e47e32c7b49`。迁移守恒检查、Final Verify 和最终独立
Review 全部通过，Verdict 为 `APPROVED`，无残留 P1/P2/P3。
