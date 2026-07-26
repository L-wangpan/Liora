# README Project Capabilities v1 Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FAST`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Change Record

#### Intent And Exact Scope

- Intended result: 根据当前仓库中的可执行代码、资源、模块和测试完善根 README，让新用户能
  准确了解已实现能力、建设中边界、架构、环境配置、API Key、安全注意事项和验证命令。
- Read scopes: `README.md`, `settings.gradle.kts`, `gradle/libs.versions.toml`,
  `app/**`, `feature/**`, `core/**`, `service/**`, `docs/product-positioning.md`,
  `docs/harness/**`, `scripts/setup-macos.sh`。
- Write scopes: `README.md`,
  `docs/harness/features/readme-project-capabilities-v1/plan.md`。
- External systems/actions: None.

#### FAST Eligibility

- [x] No product or architecture behavior change.
- [x] No dependency or version change.
- [x] No permission, security or persistent-data change.
- [x] No protocol or governance change.
- [x] Low risk, reversible and mechanically verifiable.

#### Execution Metadata

- Feature revision: 1
- Risk level: LOW

#### Mechanical Verification

| Command | Expected result |
| --- | --- |
| `scripts/harness.sh protocol` | Manifest 和 Harness 结构校验通过。 |
| `scripts/harness.sh build` | README 所列构建入口仍能生成 Debug APK。 |
| `git diff --check` | Markdown 无空白错误。 |
| README 相对链接检查 | 所有仓库内链接的目标文件存在。 |

#### Review Decision

- `reviewRequired`: false
- Reason: 仅重写根 README，内容逐项由源码、Version Catalog、测试路径和现有 Harness
  文档机械核对；不修改产品行为、架构、依赖、安全配置或治理协议。

#### Rollback

恢复本次修改前的 `README.md` 并删除本 Change Record 与 Feature Manifest；无数据影响。

#### Result

- Integration commit: `de1ba5c95021d8f8166935e0b8f118c93e03a40c`。
- Verification run: `docs/harness/features/readme-project-capabilities-v1/evidence/runs/readme-project-capabilities-v1.20260726T143746Z.run.md`，PASS。
- Review report or N/A reason: N/A，`reviewRequired: false`。
- Blockers: None. README 相对链接、Harness Protocol 与 Debug APK 构建均通过。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `DONE`，当前 Role 为 `workflow-coordinator`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

N/A。历史 Feature 未声明此类规划产物。

## Architecture And Design

N/A。历史 Feature 未声明此类规划产物。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

N/A。历史 Feature 未声明此类规划产物。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
