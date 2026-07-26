# macOS One-click Setup v1 Final Re-review

## Identity

- Feature ID：`macos-one-click-setup-v1`
- Review ID：`20260726T-final-rereview`
- Feature Revision：1
- Base Commit：`64946b3b09451570e5029ee4f9e474642b2fcd49`
- Previous Integration Commit：`f631d412a8b3ec2b378404805a7deefccab2abf8`
- Reviewed Integration Commit：`3b26c0ee0ba6cca70409546770987e80dd67e9bb`
- Fix Diff：`f631d412a8b3ec2b378404805a7deefccab2abf8..3b26c0ee0ba6cca70409546770987e80dd67e9bb`
- Run Report：`docs/harness/runs/macos-one-click-setup-v1.20260726T140108Z-final.run.md`
- Prior Review：`docs/harness/reviews/macos-one-click-setup-v1.20260726T-final-independent.review.md`
- Independence：Reviewer 未参与实现或修复。

## Verdict

`APPROVED`

## Findings

无。

## Prior Finding Resolution

### P1：brew 不在 PATH 时 `--check` 误报

`CLOSED`。

- `find_java_17_home()` 不再依赖 `command -v brew`；它调用 `find_brew()` 并使用返回的绝对路径执行 `--prefix openjdk@17`。
- `find_sdkmanager()` 同样通过绝对 brew 路径取得 Homebrew prefix，再定位 Command-line Tools。
- `find_brew()` 保留 `/opt/homebrew/bin/brew` 与 `/usr/local/bin/brew` 两个生产路径，并增加 `LIORA_SETUP_BREW` 作为隔离测试注入点。
- 测试清除正常工具 PATH、置空 `JAVA_HOME`，仅通过不在 PATH 的绝对 Fake brew 执行 `--check`；JDK 17、sdkmanager、Platform 35、Build Tools 35.0.0 与 Platform Tools 均被正确发现。
- 该路径只执行 brew 的只读 prefix 查询，没有安装、文件写入或 Gradle 构建；`--check` 零写入语义未回归。

### P2：sentinel Key 与 `--skip-build` 证据缺失

`CLOSED`。

- 测试设置 `DEEPSEEK_API_KEY=sentinel-key-must-not-appear`，断言输出确认 Key 已配置，同时明确断言 sentinel 值未出现。
- 初始无 Key 场景仍断言“请向仓库维护人索取 API Key”，缺失提示未回归。
- 测试实际调用 `--yes --skip-build`，清空命令日志后断言没有任何 `gradlew` 调用，并验证跳过构建提示。
- 新 Run Report 对上述测试的描述与实际测试代码和复跑结果一致，不再包含无法追溯的声明。

## Regression Review

- 修复 Diff 仅修改 `scripts/setup-macos.sh` 与 `scripts/tests/test_setup_macos.sh`，未改变 README、Android 源码、Gradle 版本、SDK 版本、Manifest 或密钥分发方案。
- Bash 3.2 兼容性保持：本机 `/bin/bash 3.2.57` 的语法检查和完整测试通过，没有引入 Bash 4+ 语法。
- Intel 与 Apple Silicon 标准 Homebrew 目录仍由同一个 `find_brew()` 顺序发现；PATH 内 brew 继续优先使用。
- JDK 17 主版本校验、SDK 35 / Build Tools 35.0.0 / Platform Tools 安装参数未变化。
- `local.properties` 仍只替换 `sdk.dir` 并保留其他属性；API Key 只检查是否存在，不输出实际值。
- 默认构建、交互确认、license 处理、不修改 shell profile和最终 APK 路径提示均未变化。

## Verification

独立复跑：

- `/bin/bash -n scripts/setup-macos.sh scripts/tests/test_setup_macos.sh`：PASS。
- `/bin/bash scripts/tests/test_setup_macos.sh`：PASS，输出 `setup-macos tests passed.`。
- `bash scripts/harness.sh protocol`：PASS（11 个 Manifest、1 个 UI Feature）。

绑定 Run Report 记录：

- `scripts/harness.sh verify macos-one-click-setup-v1`：PASS。
- Harness build：PASS（208 tasks up-to-date）。
- Source Commit：`3b26c0ee0ba6cca70409546770987e80dd67e9bb`，与 Manifest provenance 和 Run Report 一致。

## Review Checklist Coverage

- **Scope And Architecture：N/A。** 无 Android Component、Module、Dependency Matrix 或 Service API Diff。
- **Resources And Localization：N/A。** 无 Android UI/String Resource Diff。
- **Constants And Literal Values：PASS。** SDK 版本继续来源于 Version Catalog；新增测试路径值局限在隔离测试边界。
- **Kotlin：N/A。** 无 Kotlin Diff。
- **MVI And UI State：N/A。** 无 UI State、Intent、Reducer 或 Effect Diff。
- **Flow And Coroutines：N/A。** 无 Flow/Coroutine Diff。
- **Visual Layout And Screenshot：N/A。** Manifest `uiChange: false`，没有 Android UI 变更。
- **Harness Governance：PASS。** LIGHTWEIGHT schema v2、revision 1、Change Spec、Integration Commit 与唯一最终 Run Report 绑定一致；Reviewer 独立。无 Execution DAG，因此 Task/Join、递归 Scope、并行与 Retry 项 N/A。上一轮 P1/P2 未降级，均有实现和测试证据关闭。

## Architecture Notes

无批准例外，也不需要新增 Architecture Note。修复没有触发升级 FULL 的版本、依赖、权限、安全模型、持久数据、协议或应用行为变化。

## Required Transition

`APPROVED`。可由 Workflow Coordinator 将 Feature 从 `VERIFIED / review` 推进到 Completion Gate。
