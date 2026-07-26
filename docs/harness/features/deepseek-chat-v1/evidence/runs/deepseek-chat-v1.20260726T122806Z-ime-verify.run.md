# DeepSeek Chat v1 Revision 2 IME Verification Run

## Identity

- Feature ID：`deepseek-chat-v1`
- Run ID：`20260726T122806Z-ime-verify`
- Feature Revision：2
- Source Commit：`31f0572f3f2815666eafe4b0f9a7bb3ace52d07e`
- Prior Review：`docs/harness/reviews/deepseek-chat-v1.20260726T122434Z-ime-finding.review.md`
- 完成时间：2026-07-26T12:28:06Z

## Gate

- Gate：VERIFY
- Status：PASSED

## Commands And Evidence

```bash
scripts/harness.sh screenshot-test deepseek-chat-v1
scripts/harness.sh verify deepseek-chat-v1
```

- `protocol`、`unit`、`build`、`screenshot-test` 全部通过。
- Insets Contract 测试确认 Activity 同时读取 `systemBars()` 与 `ime()`，根布局底部采用两者较大值。
- Screenshot Run ID：`20260726T122806Z`；2 Profiles、3 Scenarios 全部通过。
- `keyboard-visible-default` 真机截图确认输入卡片完整位于软键盘上方，输入框与发送按钮无重叠或裁切。
- 键盘隐藏后聊天页恢复导航栏底部间距；测试设备字体设置已恢复为 `1.0`。
- Implementation Commit：`31f0572f3f2815666eafe4b0f9a7bb3ace52d07e`。

## Failures

无。
