# Liora

Liora 是一个面向家庭的、本地优先的 Android 成长规划应用。它把家庭任务、孩子成长、
工作安排、实用工具和家庭资料沉淀到同一个入口，并通过模块化架构持续扩展。

当前工程使用 Kotlin 与 XML View，可直接构建 Debug APK；Android Studio 是可选工具，
macOS 用户也可以使用仓库内的一键配置脚本完成环境准备和构建。

## 当前能力

### 家庭空间

- 首页聚合今日安排、任务完成进度、孩子成长入口和五类家庭模块。
- 家庭任务支持创建、查看、编辑、删除和完成状态切换。
- 支持今天、本周、全部筛选，以及家庭、孩子、工作、知识和工具分类。
- 支持任务标签、重点标记、日期、详情、图片/视频附件和自定义提醒时间。
- 可将任务信息交给系统日历应用继续编辑。
- 任务提醒使用系统通知，并在设备重启后重新同步。
- 孩子成长记录支持创建、查看、编辑和删除，包含里程碑、习惯、学习探索、家庭活动、
  成长回顾五种类型及图片/视频附件。
- 家庭数据保存在本机，支持连同附件导出为 `.liora` 备份并重新导入。

### AI 实用工具

- **DeepSeek 助手**：支持多轮对话、流式回复、等待/生成状态、失败重试、新建与切换会话、
  清空当前会话，以及本地聊天历史。
- **NanoBanana 生图**：支持文本生成图片、异步任务轮询、生成历史、历史详情、编辑提示词
  再生成、失败重试和保存图片到系统相册。

AI 能力需要网络和对应服务的 API Key。提示词、聊天内容或生成请求会发送给相应的第三方
服务；家庭任务、成长记录和聊天/生图历史则保存在当前设备的应用私有存储中。

### 仍在建设

- 家庭资料、成员管理、通知设置、数据与隐私、关于页面目前为占位入口。
- 工作记录和家庭知识库当前复用任务分类与筛选能力，尚未形成独立的记录/知识管理模块。
- 当前 API Key 注入方式只适合本地开发版；正式发布前应迁移到受控服务端代理。

## 工程结构

| Module | Layer | Responsibility |
| --- | --- | --- |
| `:app` | App | Application、Launcher Activity、顶层 Feature 装配 |
| `:feature:family-hub` | Feature | 家庭首页、任务、成长记录、提醒、日历与备份恢复 |
| `:feature:deepseek-chat` | Feature | DeepSeek 对话、SSE 流式响应与本地会话历史 |
| `:feature:nanobanana` | Feature | 工具箱、AI 生图、生成历史与相册保存 |
| `:core:network` | Foundation | 可替换的网络 Contract、OkHttp 请求与流式读取 |
| `:core:image` | Foundation | Fresco 初始化及网络图片组件 |
| `:service:utility-navigation-api` | Service API | 家庭空间到工具箱/AI Feature 的导航 Contract |

业务 Feature 采用 MVI 与单向数据流：UI 发送 Intent，ViewModel/Reducer 生成不可变
`StateFlow` 状态；Repository 协调本地数据源或远程服务。完整约束见
[Android Architecture](docs/harness/architecture/android-architecture.md)。

## 技术基线

| Item | Version / Choice |
| --- | --- |
| Language | Kotlin 2.0.21，JVM 17 |
| UI | Android XML View、AndroidX Activity/Lifecycle |
| Async state | Kotlin Coroutines、Flow、StateFlow |
| Network | OkHttp 4.12.0 |
| Image | Fresco 3.6.0 |
| Build | Gradle Wrapper、Android Gradle Plugin 8.7.3 |
| Android SDK | `minSdk 23`、`targetSdk 35`、`compileSdk 35` |
| Test | JUnit 4、AndroidX Test、Espresso |

依赖、插件与 Android SDK 版本统一声明在
[`gradle/libs.versions.toml`](gradle/libs.versions.toml)。

## 快速开始

### macOS 一键配置（推荐）

将仓库下载或克隆到本机，在“终端”中进入仓库根目录后执行：

```bash
./scripts/setup-macos.sh
```

脚本会安装或复用 Homebrew、JDK 17、Android Command-line Tools 和 Android SDK 35，
更新仅本机使用且被 Git 忽略的 `local.properties`，然后构建 Debug APK。首次运行可能需要
输入 macOS 密码并确认 Android SDK License。

可选参数：

```bash
./scripts/setup-macos.sh --check       # 只检查，不安装、不写文件、不构建
./scripts/setup-macos.sh --skip-build  # 完成配置但跳过构建
./scripts/setup-macos.sh --yes         # 非交互接受工具安装与 SDK License
```

### Android Studio（可选）

使用 Android Studio 打开仓库根目录，等待 Gradle Sync 完成，然后运行 `app` 配置即可。
工程要求 JDK 17 和 Android SDK 35。

## API Key 配置

DeepSeek 和 NanoBanana 分别读取以下配置：

```properties
DEEPSEEK_API_KEY=<向仓库维护人索取>
NANOBANANA_API_KEY=<向仓库维护人索取>
```

请向仓库维护人索取需要的 API Key，并只选择一种本机配置方式：

1. 写入仓库根目录的 `local.properties`（该文件已被 Git 忽略）。
2. 设置同名环境变量。
3. 写入本机 `~/.gradle/gradle.properties`。

不要把 Key 写入 Kotlin/XML、Android Manifest、截图、Issue、聊天记录或 Git Commit。
开发版 Key 会被注入 Debug APK，仍可能被提取，因此不能用于正式生产分发。

## 构建与安装

```bash
./gradlew :app:assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

APK 输出位置：

```text
app/build/outputs/apk/debug/app-debug.apk
```

安装需要已通过 USB 或无线调试连接的 Android 设备；可先用 `adb devices` 检查连接状态。

## 测试与质量门禁

```bash
./gradlew testDebugUnitTest              # JVM 单元测试
./gradlew connectedDebugAndroidTest      # 需要模拟器或真机
./gradlew assembleDebug                  # 全量 Debug 构建

scripts/harness.sh protocol              # Harness/Manifest 结构
scripts/harness.sh unit                  # 项目单元测试
scripts/harness.sh build                 # APK 构建
scripts/harness.sh screenshot-test <feature>  # UI 截图证据校验
scripts/harness.sh verify <feature>       # Feature 聚合门禁
```

当前测试覆盖家庭任务/成长状态转换、本地持久化、备份恢复、提醒与日历集成、网络层、
DeepSeek SSE/Reducer/Repository，以及 NanoBanana Reducer/Repository。

## 开发规范与 Harness

所有人类开发者和 AI 编码 Agent 都从 [`HARNESS.md`](HARNESS.md) 开始。Harness 支持
FULL、LIGHTWEIGHT 和 FAST 工作流、任务拆分与多 Agent 调度、独立 Review，以及 UI
截图的截断、对齐、重叠和视口验证。

- [产品定位](docs/product-positioning.md)
- [Harness 使用说明](docs/harness/README.md)
- [Harness 学习流程](docs/harness-flow.md)
- [Android Architecture 与编码规范](docs/harness/architecture/android-architecture.md)
- [Code Review Checklist](docs/harness/review-checklist.md)

## 数据与发布注意事项

- 家庭任务、成长记录、AI 历史默认存放在应用本机私有数据中；卸载应用通常会清除这些数据，
  请在卸载前导出家庭备份。
- `.liora` 备份包含家庭数据和可读取的媒体附件，请按私人文件妥善保管。
- AI 服务的可用性、计费、内容政策和数据处理方式由对应服务提供方决定。
- 当前仓库面向开发和验证场景，未配置正式签名、服务端密钥代理或应用商店发布流程。
