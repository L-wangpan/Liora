# macOS One-click Setup v1 Final Independent Review

## Identity

- Feature ID：`macos-one-click-setup-v1`
- Review ID：`20260726T-final-independent`
- Feature Revision：1
- Base Commit：`64946b3b09451570e5029ee4f9e474642b2fcd49`
- Planning Commit：`1c387a5d500231d620b911ef79a222cf2c3c3b2e`
- Reviewed Integration Commit：`f631d412a8b3ec2b378404805a7deefccab2abf8`
- Run Report：`docs/harness/runs/macos-one-click-setup-v1.20260726T134945Z.run.md`
- Diff：`64946b3b09451570e5029ee4f9e474642b2fcd49..f631d412a8b3ec2b378404805a7deefccab2abf8`；实现重点为 `README.md`、`scripts/setup-macos.sh`、`scripts/tests/test_setup_macos.sh`。
- Independence：Reviewer 未参与 Change Spec 或实现。

## Verdict

`CHANGES_REQUIRED`

## Findings

1. **P1 / `MACSETUP-002`、`MACSETUP-005` / `scripts/setup-macos.sh:84-89, 160-168, 269-270`**：`--check` 路径直接进入 `check_environment()`，不会调用 `ensure_brew()`；而 JDK 与 sdkmanager 的 Homebrew fallback 只在 `command -v brew` 成功时执行。虽然 `find_brew()` 明确支持 Apple Silicon 的 `/opt/homebrew/bin/brew` 和 Intel 的 `/usr/local/bin/brew`，它只被默认安装路径使用。对于 Homebrew 已安装在标准目录但尚未加入 `PATH` 的环境——尤其是 Apple Silicon，且本脚本按 `MACSETUP-006` 不持久修改 shell profile——默认配置可在当前进程成功，之后的新终端执行 `--check` 却会误报 Homebrew JDK 17 和 Command-line Tools 缺失。最小修复是让只读发现函数使用 `find_brew()` 返回的绝对路径查询 `openjdk@17` 与 Homebrew prefix，或在 `--check` 中以零写入方式应用该 brew 的 `shellenv`；并增加 `/opt/homebrew`、`/usr/local` 不在 `PATH` 的测试矩阵。
2. **P2 / `MACSETUP-T003`、`MACSETUP-T004` / `scripts/tests/test_setup_macos.sh:96-115`、`docs/harness/runs/macos-one-click-setup-v1.20260726T134945Z.run.md:29-31`**：Run Report 声明自动测试验证了“Key 不回显”和“跳过构建”，但测试把两个 API Key 都 `unset`，没有放入可识别的 secret value 并断言输出不含该值；测试也从未调用 `--skip-build`。`KEEP_ME=unchanged` 不是 API Key，不能证明密钥值不泄露。实现当前的 `report_api_key()` 未直接输出值，`SKIP_BUILD` 分支也直观存在，但 Verification 证据没有覆盖其宣称的行为。需加入已配置环境变量/`local.properties` Key 的不回显断言，并执行 `--skip-build` 后断言命令日志不含 Gradle 构建；Run Report 必须只陈述实际执行证据。

## Functional And Safety Review

- **Bash 3.2：PASS。** 本机 `/bin/bash` 为 `3.2.57`；`bash -n` 与测试脚本均通过。实现未使用关联数组、`mapfile` 等 Bash 4+ 能力。
- **Intel / Apple Silicon：FINDING。** 默认安装路径通过 `find_brew()` 支持 `/usr/local` 与 `/opt/homebrew`；`--check` 的 PATH 缺失边界存在 Finding 1。
- **Homebrew / JDK 17：PASS（除 Finding 1）。** 安装前有交互确认，`--yes` 才自动执行；JDK 主版本经过 `java -version` 校验，Homebrew `openjdk@17` Home 路径处理正确。
- **Android SDK 35：PASS。** compileSdk 从 Version Catalog 读取；当前为 35，Build Tools 缺少独立 catalog 键时回退为 `35.0.0`，并安装 `platform-tools`、`platforms;android-35`、`build-tools;35.0.0`。
- **`local.properties` 保留：PASS。** `write_sdk_dir()` 只移除旧 `sdk.dir` 行，保留其他内容后写入唯一新值；隔离测试覆盖原属性保留和唯一 sdk.dir。
- **API Key 安全：PASS（证据缺口见 Finding 2）。** 脚本只检查环境变量、`local.properties` 和用户 Gradle properties 是否非空，不读取后回显值；缺失时仅输出占位示例。`local.properties` 已被 `.gitignore` 忽略，README 明确禁止提交或公开传播 Key。
- **`--check` 零写入：PASS（工具发现缺陷见 Finding 1）。** 控制流在安装、`mkdir`、`write_sdk_dir` 和 Gradle 构建前退出；测试以 checksum 和空命令日志验证项目文件与外部命令未变化。
- **`--skip-build`：实现 PASS / 验证 FINDING。** 条件分支会跳过 `./gradlew`，但自动化未覆盖，见 Finding 2。
- **外部动作：PASS。** 默认模式对 Homebrew/JDK/Command-line Tools 安装进行确认；SDK license 在非 `--yes` 模式交由 sdkmanager 交互；不修改 shell profile、不连接设备、不处理签名。
- **README：PASS。** 命令、依赖、Key 获取原则、检查/跳过构建入口、构建命令和 APK 路径与实现一致。

## Review Checklist Coverage

### Scope And Architecture

`N/A`：Diff 不修改 Android Component、Module、依赖或 Service API；命令行安装脚本边界由 LIGHTWEIGHT Change Spec 明确。

### Resources And Localization

`N/A`：Diff 不修改 Android UI 或 String Resource；README 与终端中文输出不是 Android Resource。

### Constants And Literal Values

`PASS`：SDK 版本从 Version Catalog 读取，Build Tools fallback、路径和属性名位于单一脚本职责边界；未新增 Kotlin 常量。

### Kotlin

`N/A`：Diff 不含 Kotlin 源码或公共 Kotlin API。

### MVI And UI State

`N/A`：Diff 不含 Android UI、State、Intent、Reducer 或 Effect。

### Flow And Coroutines

`N/A`：Diff 不含 Flow、Coroutine 或异步 Kotlin API。

### Visual Layout And Screenshot

`N/A`：Manifest 正确声明 `uiChange: false`；变更仅涉及 CLI 脚本和 README，没有 Android UI Diff。

### Harness Governance

`FINDING`：Manifest 为 schema v2 / LIGHTWEIGHT，revision、Integration Commit、Run Report 绑定一致；规划 commit 与实现 commit 分离合理，Review Agent 独立。Run Report 对两项未执行测试作了过度声明，见 Finding 2。没有 Execution DAG，Task/Join、递归 Scope、并发、Retry 类别均 N/A。

## Verification Re-run

- `/bin/bash -n scripts/setup-macos.sh scripts/tests/test_setup_macos.sh`：PASS。
- `bash scripts/tests/test_setup_macos.sh`：PASS，输出 `setup-macos tests passed.`。
- `bash scripts/harness.sh protocol`：PASS（11 个 Manifest、1 个 UI Feature）。
- `bash scripts/harness.sh build`：PASS（208 tasks，Debug build successful）。

## Required Rework

1. 统一默认模式与 `--check` 的 Homebrew 绝对路径发现逻辑，补齐 Intel/Apple Silicon 且 brew 不在 PATH 的测试。
2. 增加真实 sentinel API Key 不回显测试和 `--skip-build` 不调用 Gradle 的测试，重新生成准确绑定新 Integration Commit 的 Run Report。
3. 修复后重新进入 Verification 与独立 Review；在此之前不得推进 Completion Gate。
