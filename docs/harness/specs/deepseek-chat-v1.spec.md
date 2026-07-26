# DeepSeek Chat Assistant v1 Feature Spec

## Rules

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

## Boundary Cases

空白文字、Revision 1 遗留附件字段、历史 JSON 损坏、空 SSE、分片 JSON、usage-only 帧、`[DONE]`、非 2xx、限流、无余额、超长等待、配置变化、进程重启和用户在生成中重复点击。
