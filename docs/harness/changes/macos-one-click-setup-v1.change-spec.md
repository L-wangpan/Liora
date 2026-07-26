# macOS One-click Setup v1 Change Spec

## Intent

让没有 Android 开发经验的 macOS 用户在仓库根目录执行一个命令，即可安装或发现项目
所需的 JDK 17、Android 命令行工具与 SDK 35，生成仅本机使用的 Gradle 配置，并完成一次
Debug 构建验证。未配置 API Key 时，脚本必须明确提示用户向仓库维护人索取，不能将密钥
写入版本控制。

## Scope

- In scope:
  - 新增 macOS 一键环境配置脚本及其离线可重复的自动化测试。
  - 配置 JDK 17、Android SDK Platform 35、Build Tools 35.0.0 与 Platform Tools。
  - 安全更新被 Git 忽略的 `local.properties` 中的 `sdk.dir`。
  - 检查 DeepSeek 与 NanoBanana API Key，并提示向仓库维护人索取缺失的 Key。
  - 更新仓库根 README，说明无需 Android Studio 的命令行使用方式。
- Out of scope:
  - 自动分发、下载或提交任何 API Key。
  - 修改应用行为、Gradle 依赖版本、SDK 版本或 Android Manifest。
  - 支持 Windows、Linux、CI 或正式发布签名环境。
  - 修改用户 shell profile 或自动连接、安装到 Android 设备。

## Execution Boundaries

- Feature revision: 1
- Read scopes: `README.md`, `.gitignore`, `gradle/libs.versions.toml`, `scripts/**`,
  `docs/harness/**`, Android Feature 的 API Key 读取配置。
- Write scopes: `README.md`, `scripts/setup-macos.sh`, `scripts/tests/test_setup_macos.sh`,
  本 Feature 的 Change Spec、Manifest、Run Report 与 Review Report。
- External systems/actions: 脚本由用户运行时可能访问 Homebrew、Google Android SDK 仓库并
  请求接受 Android SDK License；实现和测试阶段不执行软件安装。
- Risk level: MEDIUM。脚本会安装开发工具，并更新本地但不受 Git 管理的
  `local.properties`；不修改 shell profile 或应用源码。

## Design And Rules

| Rule ID | Rule |
| --- | --- |
| `MACSETUP-001` | 默认入口必须是仓库根目录可直接执行的 `./scripts/setup-macos.sh`，且只支持 macOS。 |
| `MACSETUP-002` | 脚本必须安装或复用 JDK 17、Android Command-line Tools，并按 Version Catalog 当前声明配置 Platform 35、Build Tools 35.0.0 和 Platform Tools。 |
| `MACSETUP-003` | 脚本只更新 `local.properties` 的 `sdk.dir`，保留现有其他属性；密钥不得被回显、覆盖或加入 Git。 |
| `MACSETUP-004` | 缺少 `DEEPSEEK_API_KEY` 或 `NANOBANANA_API_KEY` 时必须提示用户向仓库维护人索取，并给出仅写入本机 `local.properties` 的方法；缺 Key 不阻塞基础构建。 |
| `MACSETUP-005` | `--check` 只执行环境检查，不安装软件、不写文件、不构建；`--skip-build` 完成配置但跳过 Gradle 构建。 |
| `MACSETUP-006` | 脚本不得静默修改 shell profile；完成时必须输出后续构建命令与 APK 位置。 |

## Compatibility And Risks

- Compatibility: 支持 Intel 与 Apple Silicon macOS，兼容 `/usr/local`、`/opt/homebrew` 和
  已有 Android Studio SDK；使用 Bash 3.2 可用语法。
- Risks:
  - Homebrew 或 Android SDK 下载受网络、磁盘和上游仓库可用性影响。
  - Homebrew 安装器或 Android License 仍可能要求用户输入密码/确认。
  - 客户端本地开发 Key 最终会进入 Debug APK，不能作为生产密钥方案。
- Upgrade-to-FULL triggers: 改动 SDK/AGP/Kotlin 版本、应用运行行为、密钥分发方案、正式
  发布签名或跨平台安装架构时升级为 FULL。

## Test And Verification

| Test ID | Rule ID | Command or evidence |
| --- | --- | --- |
| `MACSETUP-T001` | `MACSETUP-001`, `MACSETUP-005` | `bash scripts/tests/test_setup_macos.sh` 覆盖非 macOS拒绝与参数校验。 |
| `MACSETUP-T002` | `MACSETUP-002`, `MACSETUP-003` | Fake Homebrew/SDK 集成测试验证包安装参数、SDK 包清单与 `local.properties` 保留行为。 |
| `MACSETUP-T003` | `MACSETUP-004` | 集成测试断言缺 Key 时出现“向仓库维护人索取”且输出不包含已有密钥值。 |
| `MACSETUP-T004` | `MACSETUP-005`, `MACSETUP-006` | `bash -n scripts/setup-macos.sh`，并测试 `--check` 不产生写入。 |
| `MACSETUP-T005` | 全部 | `scripts/harness.sh protocol` 与 `scripts/harness.sh build`。 |

## Rollback

删除新增脚本、测试及 README 章节即可回滚仓库变更。用户本机通过 Homebrew 安装的软件由
用户按需卸载；`local.properties` 仅更新 `sdk.dir`，回滚前的其他属性保持不变。脚本不会
删除 SDK、Key 或用户文件。

## Open Questions

- None.
