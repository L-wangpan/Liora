# DeepSeek Chat Assistant v1 Architecture Note

## Decision

新增 `:feature:deepseek-chat`，拥有聊天 UI、MVI Contract、DeepSeek 协议映射、会话历史与私有图片附件。`:app` 只装配该 Feature；`:feature:nanobanana` 的实用工具页通过 `:service:utility-navigation-api` 新 Action 导航，不形成 Feature 横向依赖。

`:core:network` 新增平台无关的行流 `NetworkClient.executeLineStream`，返回 `Flow<String>`；OkHttp 类型继续隐藏在实现内。DeepSeek Remote DataSource 将 SSE 行映射为 Feature-local 增量。Repository 是会话 Single Source of Truth，持久化使用版本容忍 JSON；附件通过最小 `ChatAttachmentStore` 接口隔离 Android `ContentResolver` 和私有文件 I/O。

UI 遵守 MVI：`DeepSeekIntent` 是唯一入口，`DeepSeekUiState` 为只读 `StateFlow`。请求进度建模为互斥 `ChatResponseState`。流式增量在 ViewModel Scope 收集并归约到同一 assistant 消息，自然提供打字机效果；取消由该 Scope 传播。耗时提醒由可注入 delay 产生并在首字到达后退出。

```text
Responsibility: DeepSeek 多轮文字聊天、本地会话历史、图片附件展示、流式交互状态。
Public API: DeepSeekChatActivity（通过 UtilityNavigationContract Action 启动）。
Allowed Dependencies: :core:network、:service:utility-navigation-api、AndroidX Activity/Lifecycle、Coroutines。
Forbidden Dependencies: :feature:nanobanana、:feature:family-hub、:app、OkHttp 具体类型、硬编码凭据。
Owner: DeepSeek Chat Feature。
Test Strategy: Reducer、Repository、SSE Parser JVM 测试，Core Network 流测试，Debug 构建和手工图片选择验证。
```

## Persistence And Security

会话元数据和消息 JSON 写入 Feature 私有 SharedPreferences；附件复制进 `filesDir/deepseek_attachments`，历史只保存生成文件名。历史损坏回退为空列表，单张附件丢失仅降级为文字消息。图片不上传，降低用户误传隐私风险。

开发 Key 按现有工程模式注入 `BuildConfig`，不会进入仓库，但 APK 内客户端密钥仍可被提取。这是本地开发约束，不是生产安全方案；正式发布的退出方案是将鉴权与供应商请求迁移到受控后端，客户端仅持有短期用户凭证。

Effect 不用于 Loading、错误、导航确认或完成；系统图片选择器由 Activity Result Contract 触发，它是无法持久恢复的外部系统动作，直接由明确的 UI 附件控件启动，不承载业务数据。
