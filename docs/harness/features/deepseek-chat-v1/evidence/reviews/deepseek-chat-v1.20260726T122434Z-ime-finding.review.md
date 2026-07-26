# DeepSeek Chat v1 Revision 2 IME Review

## Identity

- Feature ID：`deepseek-chat-v1`
- Review ID：`20260726T122434Z-ime-finding`
- Feature Revision：2
- Reviewed Commit：`2ae7d9619b085cdabbf64503fd300e58102afc5b`
- Review Source：用户真机验收反馈

## Verdict

`CHANGES_REQUIRED`

## Finding

1. **P1 / UI 手测、`DS-SEND-01`**：软键盘弹出后输入框未移动至键盘上方，输入区被 IME 覆盖。`DeepSeekChatActivity.bindInsets()` 只消费 `systemBars()`，未将 `WindowInsetsCompat.Type.ime()` 的底部高度合并到根布局 Padding。

## Required Rework

- 根布局底部 Insets 使用系统栏与 IME 高度的较大值。
- 键盘显示时输入框与发送按钮必须完整位于 IME 上方且互不重叠。
- 键盘隐藏后恢复正常导航栏底部间距。
- 增加可机械检查的 Insets Contract 测试，并归档键盘显示状态的真机 Screenshot Scenario。
