# NanoBanana AI Image Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### MVP

1. “实用工具”进入卡片式二级页，其中提供 NanoBanana 生图入口。
2. 用户填写提示词并生成图片；页面完整呈现提交、轮询、成功、失败和重试状态。
3. 成功结果可预览并保存到系统相册。
4. 每次提交都创建独立历史记录；历史提示词可载入编辑，但再次提交仍新增记录。
5. 使用 `nanobanana-2`、文生图、`1:1` 默认参数。

#### Non-goals

图生图、多模型高级参数、云端历史同步、后台持续轮询与删除历史不在本版范围。

#### Success Criteria

空提示词不会提交；任务终态停止轮询；失败记录可重试；进程重启后历史仍存在；密钥不进入版本库；相册保存结果有明确反馈。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `SPEC_READY`，当前 Role 为 `test-designer`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Rules

1. `NANO-NAV-01`：实用工具卡进入卡片式二级页，NanoBanana 卡进入生图页。
2. `NANO-PROMPT-01`：提示词去除首尾空白后不能为空。
3. `NANO-HISTORY-01`：每次生成请求在网络调用前新增独立历史记录；从历史载入并编辑后也不得覆盖原记录。
4. `NANO-API-01`：提交固定携带 `mediaType=image`、`model=nanobanana-2`、`scene=text-to-image` 与 `options.aspectRatio=1:1`。
5. `NANO-POLL-01`：`queuing`、`pending`、`processing` 每 3 秒轮询；`success`、`failed` 停止。
6. `NANO-ERROR-01`：HTTP、协议、配置、超时与服务失败映射为可重试错误，不向 UI 泄漏异常。
7. `NANO-RESULT-01`：成功态至少包含一张 `outputImages` 图片并可预览。
8. `NANO-SAVE-01`：图片下载并写入 MediaStore；保存成功和失败均提供反馈。
9. `NANO-SECRET-01`：API Key 仅从未提交的本地属性或环境变量注入，不写入源码、资源或 Manifest。

#### Boundary Cases

空白提示词、无 API Key、非 2xx、`code=-1`、未知状态、成功但无图片、轮询超时、图片下载失败、历史 JSON 损坏。

## Architecture And Design

### Migrated Architecture Note

#### Decision

Revision 2 撤销把 NanoBanana 放在 `:feature:family-hub` 的临时方案。该能力拥有独立页面、网络协议、持久化历史和发布节奏，迁移为 `:feature:nanobanana`。通用网络能力下沉至 `:core:network`，内部使用 OkHttp；通用图片展示下沉至 `:core:image`，内部使用 Fresco 3.6.0。Fresco 3.7.0 由 Kotlin 2.2 编译，与项目 Kotlin 2.0.21 基线不兼容，因此在工具链独立升级前固定使用 3.6.0。两个 Foundation Module 均不得向 Feature 泄漏具体框架类型。跨 Feature 导航通过 `:service:utility-navigation-api` 的稳定 Action Contract 协作，Feature 之间无横向 Gradle 依赖。

```text
Responsibility: NanoBanana 文生图、任务轮询、本地历史、工具入口与相册保存。
Public API: UtilityToolsActivity（通过 UtilityNavigationContract Action 启动）。
Allowed Dependencies: :core:network、:core:image、:service:utility-navigation-api、AndroidX Lifecycle、Coroutines。
Forbidden Dependencies: :feature:family-hub、:app、OkHttp 具体类型、硬编码凭据。
Owner: NanoBanana Feature。
Test Strategy: Reducer/Repository JVM 测试、Core Network MockWebServer 测试、Debug 构建。
```

`:core:network` 是 Foundation Component：只负责请求执行、超时、Header/Body 传输和 HTTP 错误边界，不理解 NanoBanana 协议。`:feature:nanobanana` 的 Remote DataSource 负责 JSON 协议映射。轮询由 ViewModel 生命周期 Scope 管理；历史采用版本容忍 JSON。二级页 UI 必须遵守 `secondary-page-ui-standard.md`。

#### Module Declarations

```text
:core:network
Responsibility: 通用 HTTP 请求执行。
Public API: NetworkClient.execute(NetworkRequest): NetworkResponse。
Allowed Dependencies: OkHttp、Coroutines。
Forbidden Dependencies: Feature 语义、Android UI。
Owner: Foundation。
Test Strategy: MockWebServer JVM tests。

:service:utility-navigation-api
Responsibility: 工具 Feature 的稳定导航 Contract。
Public API: UtilityNavigationContract.ACTION_OPEN_UTILITY_TOOLS。
Allowed Dependencies: none beyond Android library runtime。
Forbidden Dependencies: Feature 实现。
Owner: App navigation service contract。
Test Strategy: compile/build contract verification。

:core:image
Responsibility: 应用统一网络图片初始化、缓存与展示。
Public API: ImageFoundation.initialize(Context)、NetworkImageView.setImageUrl(String?)。
Allowed Dependencies: Fresco。
Forbidden Dependencies: Feature 语义、向消费者暴露 Fresco 类型。
Owner: Foundation。
Test Strategy: 编译边界检查、真机封面加载验证。
```

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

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

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `SPEC_READY`、Revision `2`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
