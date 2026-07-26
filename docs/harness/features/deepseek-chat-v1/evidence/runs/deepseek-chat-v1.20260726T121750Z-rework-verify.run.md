# DeepSeek Chat v1 Revision 2 Rework Verification Run

## Identity

- Feature ID：`deepseek-chat-v1`
- Run ID：`20260726T121750Z-rework-verify`
- Feature Revision：2
- Source Commit：`2ae7d9619b085cdabbf64503fd300e58102afc5b`
- Prior Review：`docs/harness/reviews/deepseek-chat-v1.20260726T120058Z-user-findings.review.md`
- 完成时间：2026-07-26T12:17:50Z

## Gate

- Gate：VERIFY
- Status：PASSED

## Commands And Evidence

```bash
scripts/harness.sh verify deepseek-chat-v1
scripts/harness.sh screenshot-test deepseek-chat-v1
```

- `protocol`、`unit`、`build`、`screenshot-test` 全部通过。
- 新增回归测试覆盖 Android 网络权限、不可截断的图片发送按钮、可发现的历史入口、消息状态文案、空助手占位不得短路请求，以及旧空回复迁移。
- DeepSeek 官方 API 连通性检查返回 HTTP 200。
- 真机发送 `Say OK` 后收到了 DeepSeek 流式回复 `OK`。
- Implementation Commit：`2ae7d9619b085cdabbf64503fd300e58102afc5b`。

## Screenshot Evidence

- Screenshot Run ID：`20260726T121750Z`
- `chat-reply-default`：`docs/harness/screenshots/deepseek-chat-v1/20260726T121750Z/chat-reply-default.png` 与同名 hierarchy；确认发送按钮完整、输入框无重叠、顶部“对话”入口可见。
- `history-large-font`：`docs/harness/screenshots/deepseek-chat-v1/20260726T121750Z/history-large-font.png` 与同名 hierarchy；确认 1.3 倍字体下标题、日期、当前会话标记及操作按钮无截断。
- 自动几何检查：2 Profiles、2 Scenarios 通过。

## Root Causes Resolved

1. App Manifest 缺少 `android.permission.INTERNET`，真机无法访问 DeepSeek。
2. Repository 将末尾空助手占位误判为“空消息”，在网络调用前直接完成。
3. 字符发送箭头受字体度量影响发生裁切，已替换为固定尺寸 Vector `ImageButton`。
4. 历史入口图标不易发现，列表信息层级不足；已改为明确“对话”入口及标题/日期列表。

## Failures

无。
