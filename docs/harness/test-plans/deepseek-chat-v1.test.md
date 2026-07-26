# DeepSeek Chat Assistant v1 Test Plan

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
