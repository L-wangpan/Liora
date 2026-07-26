# DeepSeek Chat Assistant Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### MVP

1. “实用工具”新增 DeepSeek 助手入口，进入接近主流 AI 助手的沉浸式聊天页。
2. 支持新建和切换会话、查看历史消息，并在进程重启后恢复会话。
3. 消息仅支持文字输入；历史对话持续展示文字消息。
4. 使用 DeepSeek 官方对话补全接口和流式响应，回复在同一气泡中逐步出现。
5. 对连接、等待首字、生成、耗时较长、失败和重试提供持续且不打断用户的状态反馈。

#### Constraints And Non-goals

Revision 2 按产品决定取消图片和附件能力，不提供选择、预览、保存或发送入口。附件解析、图片识别、云端历史同步、Markdown 富文本、语音输入和多模型切换不在本版范围。

生产环境不应由 APK 长期持有供应商密钥；本地开发版从环境变量、Gradle 属性或被 Git 忽略的 `local.properties` 注入。正式发布应迁移到服务端代理。

#### Success Criteria

文字回复可流式展示；空白消息和重复发送被阻止；失败后可重试且不复制用户消息；历史顺序稳定；旧历史中的附件字段被安全忽略；取消页面会停止在途请求；密钥不进入版本库、资源或 Manifest。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `DONE`，当前 Role 为 `workflow-coordinator`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Rules

1. `DS-NAV-01`：实用工具页展示 DeepSeek 助手卡片，并仅通过 `UtilityNavigationContract` Action 打开独立聊天 Feature。
2. `DS-THREAD-01`：首次进入自动创建空会话；新建会话、切换会话和清空当前会话都以持久 State 表达。
3. `DS-HISTORY-01`：会话和消息在本地持久化，按最近更新时间倒序展示；消息在会话内按创建顺序展示。
4. `DS-SEND-01`：发送文字去除首尾空白后不能为空；流式请求期间拒绝重复发送。
5. `DS-TEXT-ONLY-01`：聊天 Contract、UI 和持久化模型不提供图片或附件字段、入口、预览和提示。
6. `DS-MIGRATION-01`：Revision 1 历史 JSON 中遗留的 `imagePath` 字段读取时被安全忽略，不影响文字消息恢复；已有私有图片文件不主动删除。
7. `DS-API-01`：请求使用 `POST https://api.deepseek.com/chat/completions`、Bearer 鉴权、`model=deepseek-v4-flash`、`stream=true`，并发送当前会话的文字 user/assistant 上下文。
8. `DS-STREAM-01`：解析 `text/event-stream` 的 `data:` 帧，累计 `choices[0].delta.content`，忽略空增量和 usage 帧，以 `[DONE]` 完成。
9. `DS-STATUS-01`：请求依次呈现连接中、等待回复、生成中；等待超过阈值后进入耗时较长提示，但不得取消请求。
10. `DS-ERROR-01`：配置、401/402/422/429/500/503、网络、空响应和协议错误映射为稳定中文错误，可从失败消息重试。
11. `DS-CANCEL-01`：离开页面或开始新会话时取消在途请求，不吞掉 `CancellationException`，未完成助手消息标记为已中断。
12. `DS-SECRET-01`：API Key 只由环境变量、Gradle 属性或未提交本地属性注入，不进入源码、Android Resource、Manifest 或 Git 历史。

#### Boundary Cases

空白文字、Revision 1 遗留附件字段、历史 JSON 损坏、空 SSE、分片 JSON、usage-only 帧、`[DONE]`、非 2xx、限流、无余额、超长等待、配置变化、进程重启和用户在生成中重复点击。

## Architecture And Design

### Migrated Architecture Note

#### Decision

新增 `:feature:deepseek-chat`，拥有纯文字聊天 UI、MVI Contract、DeepSeek 协议映射与会话历史。`:app` 只装配该 Feature；`:feature:nanobanana` 的实用工具页通过 `:service:utility-navigation-api` 新 Action 导航，不形成 Feature 横向依赖。

`:core:network` 新增平台无关的行流 `NetworkClient.executeLineStream`，返回 `Flow<String>`；OkHttp 类型继续隐藏在实现内。DeepSeek Remote DataSource 将 SSE 行映射为 Feature-local 增量。Repository 是会话 Single Source of Truth，持久化使用版本容忍 JSON。Revision 2 删除附件 Store 和所有 Android 文件读取依赖。

UI 遵守 MVI：`DeepSeekIntent` 是唯一入口，`DeepSeekUiState` 为只读 `StateFlow`。请求进度建模为互斥 `ChatResponseState`。流式增量在 ViewModel Scope 收集并归约到同一 assistant 消息，自然提供打字机效果；取消由该 Scope 传播。耗时提醒由可注入 delay 产生并在首字到达后退出。

```text
Responsibility: DeepSeek 多轮文字聊天、本地会话历史与流式交互状态。
Public API: DeepSeekChatActivity（通过 UtilityNavigationContract Action 启动）。
Allowed Dependencies: :core:network、:service:utility-navigation-api、AndroidX Activity/Lifecycle、Coroutines。
Forbidden Dependencies: :feature:nanobanana、:feature:family-hub、:app、OkHttp 具体类型、硬编码凭据。
Owner: DeepSeek Chat Feature。
Test Strategy: Reducer、Repository、纯文字 Contract、SSE Parser JVM 测试，Core Network 流测试和 Debug 构建。
```

#### Persistence And Security

会话元数据和文字消息 JSON 写入 Feature 私有 SharedPreferences。读取 Revision 1 JSON 时，JSON 解析器自然忽略已移除的 `imagePath` 字段；后续保存不再写入附件字段。历史损坏回退为空列表。为避免破坏用户数据，Revision 1 已创建的私有附件文件不在本次迁移中删除。

开发 Key 按现有工程模式注入 `BuildConfig`，不会进入仓库，但 APK 内客户端密钥仍可被提取。这是本地开发约束，不是生产安全方案；正式发布的退出方案是将鉴权与供应商请求迁移到受控后端，客户端仅持有短期用户凭证。

Effect 不用于 Loading、错误、导航确认或完成。Revision 2 不再触发系统图片选择器或其他附件相关外部动作。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

1. `DS-SEND-01`：空输入不提交；生成中重复发送不新增消息或请求；正常发送先持久化 user 消息。
2. `DS-THREAD-01`、`DS-HISTORY-01`：新建、切换、清空、排序、重启恢复和损坏 JSON 回退。
3. `DS-TEXT-ONLY-01`：`ChatMessage` Contract 不存在附件字段；布局、Activity、ViewModel 和 String Resource 不存在附件入口或提示。
4. `DS-MIGRATION-01`：Revision 1 历史中的未知 `imagePath` 字段不影响文字消息恢复，重新保存时不再输出该字段。
5. `DS-API-01`：Fake Remote 捕获模型、上下文和流式调用；源码审查 URL/Header/Body。
6. `DS-STREAM-01`：内容增量、空增量、usage 帧、`[DONE]` 和畸形帧解析。
7. `DS-STATUS-01`：连接、等待、首字后生成、慢响应提醒和完成的确定性 Reducer 转换。
8. `DS-ERROR-01`：无 Key、限流、余额不足、服务异常、空响应进入可重试失败态，重试不复制 user 消息。
9. `DS-CANCEL-01`：取消传播并将未完成消息标记中断。
10. `DS-NAV-01`、`DS-SECRET-01`：Manifest/依赖/源码审查与 Debug 构建；Git 扫描不得出现 Key。
11. Core Network：MockWebServer 验证 POST Header/Body 和多行流按序发出，非 2xx 转为 `NetworkException`。
12. UI 手测：默认 Locale、窄屏、Insets、键盘顶起、自动滚到底部、历史抽屉、长回复和失败重试，并确认没有附件控件。

Gate：先运行新增测试并确认因缺少实现失败，归档 RED；实现后执行 `scripts/harness.sh protocol`、`scripts/harness.sh unit`、`scripts/harness.sh build` 和 `scripts/harness.sh verify deepseek-chat-v1`。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `2`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
