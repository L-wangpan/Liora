# Family Hub UI v1 Architecture Note

## Context

本版本首次把完整 Android UI 和本地持久化接入 Liora。项目级架构要求 UI Feature 使用
MVI、StateFlow、Coroutines 和单向数据流，同时避免在 `:app` 中堆积业务。

## Module

```text
Responsibility: 提供首页、家庭任务和孩子成长组成的单一本地家庭日常闭环。
Public API: FamilyHubActivity（由 :app 启动）。
Allowed Dependencies: AndroidX Lifecycle、Kotlin Coroutines、:app 中已迁移的纯领域模型。
Forbidden Dependencies: 其他 Feature、网络 Client、数据库实现、:app 业务类型。
Owner: Family Hub Feature。
Test Strategy: Reducer/Store/Repository JVM 测试，Activity 启动设备测试，Debug 构建。
```

## Decision

1. 新建 `:feature:family-hub` Android Library，作为 Business Feature Layer。
2. `:app` 保持 Composition Root，只启动 Feature Activity。
3. Feature 内部使用 `contract`、`presentation`、`domain`、`data` 分层。
4. `Intent`、`State` 和 `Effect` 是不可变类型；ViewModel 独占 MutableStateFlow。
5. Repository 暴露 `Flow<FamilyHubSnapshot>`，DataSource 使用 SharedPreferences 和 JSON。
6. I/O 在注入的 Dispatcher 上运行，不创建游离 CoroutineScope。
7. UI 通过 `repeatOnLifecycle(STARTED)` 收集 State 和 Effect。
8. 采用一个垂直切片是为了让首页、任务和成长的第一条本地闭环在一次提交中可验证，不代表
   长期把所有家庭业务放入同一模块。
9. 任务详情和编辑器继续位于 `:feature:family-hub`，以复用当前任务 Single Source of Truth；
   页面通过 MVI State/Intent 驱动，不直接访问 SharedPreferences。
10. 图库接入使用 Android Photo Picker 的图片/视频缩略图网格与可持久读取 URI 授权；
    领域层只保存 URI 字符串和媒体类型，不依赖 Android `Uri`。
11. 旧 JSON 使用可选字段解码实现无损兼容。本次数据规模仍适合 SharedPreferences；当附件
    元数据需要排序、说明或同步时迁移到 Room。
12. 任务与成长记录复用同一个详情表单 Host 和媒体选择能力，但通过显式编辑器类型返回各自
    的 MVI Intent；Activity 不直接写 Repository，标签规范化与目录合并由 Domain/ViewModel
    边界完成。
13. 备份文件使用版本化 ZIP 容器：JSON 清单只保存领域数据和包内媒体引用，媒体文件作为独立
    Entry 存储；导入服务负责校验与复制到应用私有目录，ViewModel 只接收平台无关快照并执行
    合并 Intent。系统文件 URI、ZIP I/O 和 FileProvider 均限制在 Android Data/UI 边界。
14. 提醒时间属于 `FamilyTask` 领域数据；AlarmManager、Notification、运行时权限、开机广播
    与 Calendar Intent 封装在 Feature 的 Android system 边界。ViewModel 仍只持有平台无关
    `LocalDateTime`，Activity 根据完整 State 同步幂等调度，BootReceiver 从 Repository 数据源
    恢复未来提醒。日历使用系统确认页，不申请读取/写入整个日历的权限。

## Extraction Triggers

出现以下任一情况时，评估将 `familytask` 或 `growth` 提取为独立 Feature，并把跨 Feature 数据
下沉到稳定 Service API：

1. 业务拥有独立导航图或三个以上页面。
2. 需要被其他 Feature 复用或独立发布测试。
3. Repository 公共 API 被另一业务调用。
4. 两个领域开始需要不同发布节奏或所有者。

任务页面数量已达到拆分评估信号，但本次不立即拆分：详情、编辑器和列表共享同一个任务
State Owner，且首页仍直接消费任务摘要；现在拆分会先引入不稳定的跨 Feature Service。
退出条件保持为出现第二个消费者或任务领域需要独立发布时执行提取。

## MVI Contract

```text
FamilyHubActivity
  -> FamilyHubIntent
  -> FamilyHubViewModel
  -> FamilyHubRepository Flow
  -> FamilyHubReducer
  -> StateFlow<FamilyHubUiState>
  -> render(state)
```

Effect 使用 `MutableSharedFlow`，`extraBufferCapacity = 1`，仅用于短暂提示。导航目的地属于可
恢复状态，保存在 State 中。

## Consequences

优点是 `:app` 保持轻薄、业务状态只有一个来源，并且 V1 可以用少量依赖完成。代价是
Family Hub 暂时包含两个领域；Extraction Triggers 防止它演化为无边界超级模块。

## Baseline Exceptions

FamilyTask v1 架构说明原计划在完整 UI 开始时迁移到 `:feature:family-task`。本版本采用
`:feature:family-hub` 是有边界的临时例外：当前首页必须同时消费任务与成长摘要，而尚未出现
稳定的跨 Feature Service Contract。退出方案是按上述触发条件拆分并下沉 Contract。
