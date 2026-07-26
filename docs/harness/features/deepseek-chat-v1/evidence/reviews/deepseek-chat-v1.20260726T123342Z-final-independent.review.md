# DeepSeek Chat v1 Revision 2 Final Independent Review

## Identity

- Feature ID：`deepseek-chat-v1`
- Review ID：`20260726T123342Z-final-independent`
- Feature Revision：2
- Reviewed Commit：`31f0572f3f2815666eafe4b0f9a7bb3ace52d07e`
- Previous Implementation Commit：`2ae7d9619b085cdabbf64503fd300e58102afc5b`
- Run Report：`docs/harness/runs/deepseek-chat-v1.20260726T122806Z-ime-verify.run.md`
- Prior IME Finding：`docs/harness/reviews/deepseek-chat-v1.20260726T122434Z-ime-finding.review.md`

## Verdict

`APPROVED`

## Findings

无。

## IME Finding Resolution

- `DeepSeekChatActivity.bindInsets()` 同时读取 `WindowInsetsCompat.Type.systemBars()` 与 `WindowInsetsCompat.Type.ime()`，根布局底部 Padding 使用 `maxOf(bars.bottom, ime.bottom)`；键盘隐藏后自然回落到系统栏底部高度。
- Insets Listener 安装后调用 `ViewCompat.requestApplyInsets(root)`，避免初始 Insets 分发时机早于 Listener 安装而遗漏布局更新。
- Composer 新增稳定资源 ID `deepseek_composer`，Screenshot Plan 可机械定位输入区整体，而不只检查内部输入框和按钮。
- `keyboard-visible-default` hierarchy 中 Composer 为 `[68,1233][1012,1424]`，输入框为 `[96,1272][826,1396]`，发送按钮为 `[849,1261][984,1396]`。输入框与按钮横向间隔 23px、中心 Y 相差约 5.5px，满足 8px 容差且没有重叠。
- 原始 PNG 明确包含实际软键盘；Composer 完整位于键盘顶边上方，卡片、提示文字、发送图标均未被遮挡或裁切。

## Regression Review

- `2ae7d96..31f0572` 的提交差异仅包含 IME Insets、Composer ID、对应 Contract 测试和 Screenshot Scenario，没有改动网络、Repository、历史迁移、流状态、错误映射或会话逻辑。
- INTERNET 权限仍存在于最终 app Manifest。
- 空 assistant 占位消息仍会被过滤出 API Prompt，最后一个有效 Prompt 为 USER 时仍会发起远端请求。
- 旧 `COMPLETE + 空 assistant` 消息仍迁移为 `INTERRUPTED`；历史列表标题、更新时间、当前会话标记和会话切换实现未回退。
- 默认字体聊天截图仍显示完整发送图标与可发现的“对话”入口；大字体历史弹窗的文本和操作按钮仍完整可读。

## Tests Re-run

- `bash scripts/harness.sh protocol`：PASS（10 个 Manifest、1 个 UI Feature）。
- `./gradlew :feature:deepseek-chat:testDebugUnitTest :app:assembleDebug`：PASS。
- `bash scripts/harness.sh screenshot-test deepseek-chat-v1`：PASS（2 profiles、3 scenarios）。

## Test Gaps

- Insets JVM Contract 测试属于源码结构检查，不是行为级 Android 测试；本次由包含真实键盘窗口的真机 PNG 与 hierarchy 几何证据补足，因此不阻塞验收。
- `withinViewport` 本身不会识别独立 IME 窗口边界；最终判定同时采用原图目检、Composer hierarchy 坐标和实现中的 IME Insets 处理。

## Visual Layout And Screenshot

- Verdict：PASS
- Reviewed Scenarios：`chat-reply-default`、`history-large-font`、`keyboard-visible-default`
- Evidence Run ID / Source Commit binding：`20260726T122806Z` / `31f0572f3f2815666eafe4b0f9a7bb3ace52d07e`，Evidence JSON、Feature Manifest 与 Verification Run 一致。
- Clipping / truncation：三组场景均未发现影响使用的裁切或截断；键盘场景的输入提示和发送图标完整。
- Alignment / spacing：键盘场景 Composer 保持原有 191px 高度，输入框与发送按钮中心对齐并保留横向间隔。
- Overlap / viewport / system bars：Composer、输入框和发送按钮位于应用可见区域且在软键盘上方；没有彼此重叠或侵入状态栏、导航栏。
- Automatic check correlation：3 个 Scenario 的 `withinViewport`、`aligned`、`noOverlap` 全部通过，且与 PNG/XML 人工复核一致。

## Architecture Notes

- 修复局限在 Activity 的系统窗口适配和 UI 证据契约，没有改变 MVI 数据流或 Feature 依赖边界。
- 采用系统栏与 IME 底部 Insets 的较大值，可同时覆盖三键/手势导航与键盘显示、隐藏状态，避免重复叠加底部空间。

## Required Transition

`APPROVED`。可将 Feature 从 `VERIFIED / review` 转入 Harness 完成态。
