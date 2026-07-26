# NanoBanana AI Image v1 Test Plan

1. `NANO-PROMPT-01`：空白提示词产生校验错误且不调用 Repository。
2. `NANO-HISTORY-01`：两次相同或编辑后的生成产生两个不同 ID 的记录。
3. `NANO-POLL-01`：处理中继续查询，成功/失败停止并更新记录。
4. `NANO-ERROR-01`：提交或查询异常进入可重试失败态。
5. `NANO-RESULT-01`：成功图片 URL 进入 State。
6. `NANO-NAV-01`、`NANO-SAVE-01`、`NANO-SECRET-01`：通过构建、Manifest/源码审查与设备手测验证。
7. 模块边界：`:feature:nanobanana` 不依赖 `:feature:family-hub`；Family Hub 不依赖 NanoBanana；导航只使用 API Contract。
8. 网络边界：MockWebServer 验证 OkHttp 请求方法、Header、Body 与非 2xx 响应；Feature 源码不得引用 `okhttp3`。
9. UI 标准：工具页、创作页、历史页和详情页均使用 Insets + `18dp/24dp/56dp/48dp` 二级页顶部 Contract，并与任务详情页对齐。

Gate：先以缺失测试类确认 RED，再实现，执行 `scripts/harness.sh protocol`、`scripts/harness.sh unit`、`scripts/harness.sh build`。
