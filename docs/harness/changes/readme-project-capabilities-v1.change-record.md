# README Project Capabilities v1 Change Record

## Intent And Exact Scope

- Intended result: 根据当前仓库中的可执行代码、资源、模块和测试完善根 README，让新用户能
  准确了解已实现能力、建设中边界、架构、环境配置、API Key、安全注意事项和验证命令。
- Read scopes: `README.md`, `settings.gradle.kts`, `gradle/libs.versions.toml`,
  `app/**`, `feature/**`, `core/**`, `service/**`, `docs/product-positioning.md`,
  `docs/harness/**`, `scripts/setup-macos.sh`。
- Write scopes: `README.md`,
  `docs/harness/changes/readme-project-capabilities-v1.change-record.md`。
- External systems/actions: None.

## FAST Eligibility

- [x] No product or architecture behavior change.
- [x] No dependency or version change.
- [x] No permission, security or persistent-data change.
- [x] No protocol or governance change.
- [x] Low risk, reversible and mechanically verifiable.

## Execution Metadata

- Feature revision: 1
- Risk level: LOW

## Mechanical Verification

| Command | Expected result |
| --- | --- |
| `scripts/harness.sh protocol` | Manifest 和 Harness 结构校验通过。 |
| `scripts/harness.sh build` | README 所列构建入口仍能生成 Debug APK。 |
| `git diff --check` | Markdown 无空白错误。 |
| README 相对链接检查 | 所有仓库内链接的目标文件存在。 |

## Review Decision

- `reviewRequired`: false
- Reason: 仅重写根 README，内容逐项由源码、Version Catalog、测试路径和现有 Harness
  文档机械核对；不修改产品行为、架构、依赖、安全配置或治理协议。

## Rollback

恢复本次修改前的 `README.md` 并删除本 Change Record 与 Feature Manifest；无数据影响。

## Result

- Integration commit: `de1ba5c95021d8f8166935e0b8f118c93e03a40c`。
- Verification run: `docs/harness/runs/readme-project-capabilities-v1.20260726T143746Z.run.md`，PASS。
- Review report or N/A reason: N/A，`reviewRequired: false`。
- Blockers: None. README 相对链接、Harness Protocol 与 Debug APK 构建均通过。
