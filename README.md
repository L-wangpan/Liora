# Liora

Liora 是一个本地 Kotlin Android 项目，定位为家庭成长规划应用。

第一阶段覆盖五个日常方向：家庭任务、孩子成长记录和培养计划、工作记录、实用手机
工具，以及家庭知识库。

## macOS 一键配置（推荐）

不要求安装 Android Studio。在 macOS 的“终端”中进入仓库目录，执行：

```bash
./scripts/setup-macos.sh
```

脚本会安装或复用 Homebrew、JDK 17、Android Command-line Tools、Android SDK 35，更新
仅本机使用且被 Git 忽略的 `local.properties`，并构建 Debug APK。首次安装期间可能需要
输入 macOS 密码并确认 Android SDK License。构建产物位于：

```text
app/build/outputs/apk/debug/app-debug.apk
```

DeepSeek 或 NanoBanana 页面需要对应 API Key。脚本不会下载或提交密钥；看到缺失提示时，
请向仓库维护人索取，并按提示只写入本机的 `local.properties`。不要把 API Key 发到公开
聊天、写进源码或提交到 Git。

只检查环境或跳过构建时可使用：

```bash
./scripts/setup-macos.sh --check
./scripts/setup-macos.sh --skip-build
```

## Android Studio（可选）

使用 Android Studio 打开：

```text
克隆后的 Liora 仓库目录
```

项目使用 Kotlin、XML 布局、Android Gradle Plugin 8.7.3、Kotlin Android Plugin
2.0.21 和 `compileSdk 35`。

## Harness

所有人类和 AI 编码 Agent 都从 [HARNESS.md](HARNESS.md) 开始。

- 学习流程：[docs/harness-flow.md](docs/harness-flow.md)
- 产品定位：[docs/product-positioning.md](docs/product-positioning.md)
- Agent 中立协议：[docs/harness/README.md](docs/harness/README.md)
- Android Architecture：[docs/harness/architecture/android-architecture.md](docs/harness/architecture/android-architecture.md)

Gradle 同步后可执行：

```bash
scripts/harness.sh protocol
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh verify family-task-v1
```
