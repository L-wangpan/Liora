# NanoBanana AI Image v1 Architecture Note

## Decision

Revision 2 撤销把 NanoBanana 放在 `:feature:family-hub` 的临时方案。该能力拥有独立页面、网络协议、持久化历史和发布节奏，迁移为 `:feature:nanobanana`。通用网络能力下沉至 `:core:network`，内部使用 OkHttp；通用图片展示下沉至 `:core:image`，内部使用 Fresco 3.6.0。Fresco 3.7.0 由 Kotlin 2.2 编译，与项目 Kotlin 2.0.21 基线不兼容，因此在工具链独立升级前固定使用 3.6.0。两个 Foundation Module 均不得向 Feature 泄漏具体框架类型。跨 Feature 导航通过 `:service:utility-navigation-api` 的稳定 Action Contract 协作，Feature 之间无横向 Gradle 依赖。

```text
Responsibility: NanoBanana 文生图、任务轮询、本地历史、工具入口与相册保存。
Public API: UtilityToolsActivity（通过 UtilityNavigationContract Action 启动）。
Allowed Dependencies: :core:network、:core:image、:service:utility-navigation-api、AndroidX Lifecycle、Coroutines。
Forbidden Dependencies: :feature:family-hub、:app、OkHttp 具体类型、硬编码凭据。
Owner: NanoBanana Feature。
Test Strategy: Reducer/Repository JVM 测试、Core Network MockWebServer 测试、Debug 构建。
```

`:core:network` 是 Foundation Component：只负责请求执行、超时、Header/Body 传输和 HTTP 错误边界，不理解 NanoBanana 协议。`:feature:nanobanana` 的 Remote DataSource 负责 JSON 协议映射。轮询由 ViewModel 生命周期 Scope 管理；历史采用版本容忍 JSON。二级页 UI 必须遵守 `secondary-page-ui-standard.md`。

## Module Declarations

```text
:core:network
Responsibility: 通用 HTTP 请求执行。
Public API: NetworkClient.execute(NetworkRequest): NetworkResponse。
Allowed Dependencies: OkHttp、Coroutines。
Forbidden Dependencies: Feature 语义、Android UI。
Owner: Foundation。
Test Strategy: MockWebServer JVM tests。

:service:utility-navigation-api
Responsibility: 工具 Feature 的稳定导航 Contract。
Public API: UtilityNavigationContract.ACTION_OPEN_UTILITY_TOOLS。
Allowed Dependencies: none beyond Android library runtime。
Forbidden Dependencies: Feature 实现。
Owner: App navigation service contract。
Test Strategy: compile/build contract verification。

:core:image
Responsibility: 应用统一网络图片初始化、缓存与展示。
Public API: ImageFoundation.initialize(Context)、NetworkImageView.setImageUrl(String?)。
Allowed Dependencies: Fresco。
Forbidden Dependencies: Feature 语义、向消费者暴露 Fresco 类型。
Owner: Foundation。
Test Strategy: 编译边界检查、真机封面加载验证。
```
