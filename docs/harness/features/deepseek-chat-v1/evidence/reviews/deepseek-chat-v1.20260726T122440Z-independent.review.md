# DeepSeek Chat v1 Revision 2 Independent Review

## Identity

- Feature ID：`deepseek-chat-v1`
- Review ID：`20260726T122440Z-independent`
- Feature Revision：2
- Reviewed Commit：`2ae7d9619b085cdabbf64503fd300e58102afc5b`
- Base Commit：`fb70e10e575161b25b8d43b836af8ad80515e13e`
- Run Report：`docs/harness/runs/deepseek-chat-v1.20260726T121750Z-rework-verify.run.md`
- Prior Findings：`docs/harness/reviews/deepseek-chat-v1.20260726T120058Z-user-findings.review.md`

## Verdict

`CHANGES_REQUIRED`

## Findings

1. **P1 / `DS-SEND-01` / `DeepSeekChatActivity.kt:109-120`（Reviewed Commit）**：软键盘显示时，Reviewed Commit 的 Insets 处理只使用 `WindowInsetsCompat.Type.systemBars()`，根布局底部没有合并 `Type.ime()` 高度，输入框和发送按钮会被 IME 覆盖。当前两组 Screenshot Scenario 均未打开键盘，因此既未捕获也未机械验证这一核心输入路径。需使用 `maxOf(systemBars.bottom, ime.bottom)`（或等价方案）保持 Composer 位于键盘上方，并新增 IME 可见状态截图。当前工作树已经出现尚未纳入 Reviewed Commit 的候选修复和 Contract 测试，本报告不把未提交改动计入结论。

## Review Coverage

- `DS-API-01`：应用 Manifest 已声明 `android.permission.INTERNET`；验证报告绑定的设备请求返回 HTTP 200，且实机 `Say OK` 得到 `OK`。
- `DS-SEND-01`：Repository 先过滤空文本，再以最后一个有效 Prompt 必须为 USER 作为请求条件；尾随的空 assistant 流式占位消息不会再导致本地提前完成。对应回归测试覆盖远端实际被调用和 Prompt 内容。
- `DS-HISTORY-01` / 迁移：旧版 `COMPLETE + 空 assistant 文本` 在解码时迁移为 `INTERRUPTED`，避免继续伪装成成功回复；旧 `imagePath` 仍被容忍读取且不会重新写入。
- `DS-STATUS-01` / `DS-ERROR-01`：连接、等待首字、生成和慢响应均同时具有页面状态与最新 assistant 消息内状态；异常会落到 FAILED 消息、展示用户可读错误并保留重试入口。
- `DS-THREAD-01`：顶部“对话”入口可发现；历史弹窗展示会话标题、更新时间和当前会话标识，条目可切换会话。
- 发送按钮已改为 48dp `ImageButton`、矢量图标及字符串资源化的 content description，未再依赖易裁切的文字箭头。

## Tests Re-run

- `bash scripts/harness.sh protocol`：PASS（10 个 Manifest、1 个 UI Feature）。
- `JAVA_HOME='/Applications/Android Studio.app/Contents/jbr/Contents/Home' ./gradlew :feature:deepseek-chat:testDebugUnitTest`：对 Reviewed Commit 当时已有测试为 PASS；这些测试未覆盖 IME 可见状态。
- `bash scripts/harness.sh screenshot-test deepseek-chat-v1`：PASS（2 profiles、2 scenarios）。

## Test Gaps

- 本次独立复核未重新发起需要真实 API Key 的联网请求；联网结果采用 Verification Run 中与 Implementation Commit 绑定的 HTTP 200 和设备回复证据。协议、Repository、UI Contract 与截图检查已独立复跑。
- 历史条目点击切换和 FAILED 消息重试仍主要由 Reducer/Repository 逻辑与人工证据覆盖，后续可补充 Activity instrumentation 测试。
- 缺少 IME 可见时输入区处于键盘上方的 Screenshot Scenario；该缺口对应上面的阻塞 Finding。

## Visual Layout And Screenshot

- Verdict：FINDING
- Reviewed Scenarios：`chat-reply-default`、`history-large-font`
- Evidence Run ID / Source Commit binding：`20260726T121750Z` / `2ae7d9619b085cdabbf64503fd300e58102afc5b`，与 Evidence JSON、Manifest 和 Verification Run 一致。
- Clipping / truncation：默认字体下发送矢量图标完整；大字体历史标题、时间、当前会话标识和底部操作按钮均完整可读。
- Alignment / spacing：输入框与发送按钮垂直关系正常；历史条目层级、间距和当前项强调清晰。
- Overlap / viewport / system bars：现有截图未见控件重叠或越过视口、状态栏、导航栏；但没有 IME 可见证据，无法证明 Composer 不被软键盘覆盖。
- Automatic check correlation：现有 Screenshot Plan 的 `withinViewport`、`aligned`、`noOverlap` 均通过，并与对应 PNG/XML 目检结果一致；检查范围未包含 IME。

## Architecture Notes

- 修复保持 Feature 边界：远端协议和历史迁移位于 data 层，状态归约仍经 MVI Contract，Activity 只负责呈现和 Intent 分发。
- 空 assistant 占位消息仍由 ViewModel 建模为 STREAMING；Repository 仅将非空消息映射为 API Prompt，因此 UI 状态模型与远端上下文没有互相污染。
- INTERNET 权限放在最终 app Manifest，符合 Android 权限装配位置；没有引入新的 Feature 横向依赖或硬编码凭据。

## Required Transition

`CHANGES_REQUIRED`。修复 IME Insets，补充并通过 Contract 测试与 IME 可见 Screenshot Scenario 后，重新提交 Verification 和独立 Review。
