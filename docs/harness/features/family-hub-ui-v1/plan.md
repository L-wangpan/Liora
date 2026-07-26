# Family Hub UI v1 Plan

## Intent

此 Plan 由 schema 1 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
基于“温润自然的家庭操作台”UI 方案，实现首页、家庭任务和孩子成长的第一版可运行体验，
遵守 Liora Android Architecture 与 Harness 工作流。
```

#### Family Scenario

家庭成员每天打开 Liora 后，可以先看到今日安排，在同一套安静、温暖的界面中完成任务，
并记录孩子的成长瞬间。所有数据在没有账号和网络的情况下仍可保存在本机。

#### MVP Scope

第一版包含：

1. 首页问候、今日安排、完成进度和五个家庭空间入口。
2. 家庭任务的今天/本周/全部筛选、创建、完成和删除。
3. 孩子成长时间线以及成长记录创建和删除。
4. 首页、计划、记录、我的四个顶层目的地。
5. 加载、空内容、内容和错误状态的显式建模。
6. 本地持久化与重启恢复。
7. 工作记录、实用工具和知识库入口提供明确的建设中反馈。
8. 每个家庭任务提供独立详情页，展示日期、标题、详情和媒体附件。
9. 新建与编辑任务使用同一套完整表单，并可从系统图库选择图片和视频。
10. “我的家庭”提供家庭信息、动态概览、家庭管理及设置支持入口。
11. 顶层页面需要连续两次系统返回或边缘返回才退出应用。
12. 孩子成长页展示优优（王晞辰，2022年8月26日出生）的动态年龄、生日概览和成长时间线。
13. 成长页顶部留白与其他顶层页面协调，时间线记录可进入包含日期、标题、详情和媒体的二级页。
14. 任务支持选择已有标签和创建可复用的自定义标签。
15. 成长时间线优先使用记录中的第一张图片作为封面，没有图片时显示稳定随机配色的默认图。
16. 所有家庭数据自动保存在本机，并支持包含媒体文件的单文件备份导出与跨设备导入恢复。
17. 任务可设置日期与时间提醒，到时发送系统通知，并可将内容预填到手机系统日历日程。

#### Non-Goals

第一版不包含：

1. 账号、家庭成员权限或云同步。
2. Room、媒体文件复制、远端图片存储和系统通知。
3. 周期任务、复杂统计和 AI 自动规划。
4. 工作记录、工具箱和知识库的完整业务页面。
5. 深色模式和平板专用双栏布局。

#### Success Criteria

1. 用户能在首页看到今日任务、完成任务并获得同步更新的进度。
2. 用户能创建、筛选、完成和删除家庭任务。
3. 用户能创建和删除成长记录，并按时间倒序浏览。
4. 应用重启后任务和成长记录仍然存在。
5. 主要交互目标不小于 48dp，状态不只依赖颜色表达。
6. JVM 测试和 Debug Android 构建通过。
7. 用户能查看、创建和编辑包含日期、详情、图片或视频的完整任务；旧任务无损兼容。
8. 用户能在“我的家庭”查看实时家庭概览，且不会因一次误触边缘返回退出应用。
9. 用户能打开、创建和编辑完整成长记录，并为任务选择或新建标签。
10. 用户重启应用后数据仍存在，并能通过备份文件在重装或更换手机后恢复数据与媒体。
11. 用户能开启、修改和取消任务提醒；重启设备或从备份恢复后未来提醒继续有效。

#### Assumptions

1. V1 仅管理一个默认家庭和一个默认孩子“优优”（大名王晞辰）。
2. 数据量较小，JSON 字符串写入 SharedPreferences 足以满足 MVP。
3. 当前阶段一个可独立验证的 Family Hub 垂直切片比提前拆出多个半成品 Feature 更容易
   保持单向数据流；拆分触发条件记录在 Architecture Note。
4. 日常使用保留系统文档 URI 的长期读取授权；导出备份时把可访问媒体复制进备份包。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `VERIFIED`，当前 Role 为 `review`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Source

```text
docs/harness/features/family-hub-ui-v1/plan.md
```

#### Domain Model

##### FamilyTask

1. `id: String`
2. `title: String`
3. `category: TaskCategory`
4. `priority: TaskPriority`
5. `status: TaskStatus`
6. `dueDate: LocalDate?`
7. `details: String`
8. `attachments: List<TaskAttachment>`
9. `tags: List<String>`
10. `reminderAt: LocalDateTime?`

##### TaskAttachment

1. `uri: String`
2. `type: IMAGE | VIDEO`

##### GrowthRecord

1. `id: String`
2. `title: String`
3. `type: GrowthRecordType`
4. `date: LocalDate`
5. `details: String`
6. `attachments: List<TaskAttachment>`

##### ChildProfile

1. `nickname: 优优`
2. `fullName: 王晞辰`
3. `birthDate: 2022-08-26`

##### FamilyHubState

显式表示 `Loading`、`Empty`、`Content` 和 `Error`；`Content` 包含任务、成长记录、筛选条件
、可复用任务标签和当前底部导航目的地的完整不可变快照。

#### Rules

1. `HUB-TASK-VALID-01`：去除首尾空白后的空标题不能保存。
2. `HUB-TASK-SORT-01`：任务排序复用 FamilyTask v1 的状态、逾期、优先级、日期和 ID 规则。
3. `HUB-TASK-FILTER-01`：“今天”只展示截止日为今天的任务。
4. `HUB-TASK-FILTER-02`：“本周”展示今天至本周日之间截止的任务。
5. `HUB-TASK-FILTER-03`：“全部”展示所有任务。
6. `HUB-TASK-TOGGLE-01`：切换完成状态后，首页进度和列表使用同一个 StateFlow 快照更新。
7. `HUB-GROWTH-VALID-01`：去除首尾空白后的空成长记录标题不能保存。
8. `HUB-GROWTH-SORT-01`：成长记录按日期倒序、ID 升序排列。
9. `HUB-PERSIST-01`：每次创建、切换状态或删除后持久化完整业务集合。
10. `HUB-HOME-01`：首页最多展示排序后的前三条今日任务，并显示完成数/总数。
11. `HUB-NAV-01`：底部导航切换只改变当前目的地，不复制业务数据。
12. `HUB-ERROR-01`：持久化读取失败映射为稳定错误状态，不向 UI 泄漏框架异常。
13. `HUB-DRAWER-01`：首页、计划页和记录页可通过左侧边缘右滑或菜单入口打开任务抽屉。
14. `HUB-DRAWER-02`：抽屉展示今日、本周、全部及各任务分类的实时数量。
15. `HUB-DRAWER-03`：选择时间范围或任务分类后关闭抽屉、进入计划页并只展示匹配任务。
16. `HUB-DRAWER-04`：抽屉打开状态和分类选择属于完整 UI State，由 Intent 驱动更新。
17. `HUB-TASK-DETAIL-01`：点击任一任务进入二级详情页，展示日期、标题、详情与全部附件。
18. `HUB-TASK-EDITOR-01`：新建和编辑共用完整表单，标题必填，日期必填，详情可为空。
19. `HUB-TASK-MEDIA-01`：表单通过系统 Photo Picker 以图库缩略图网格多选图片和视频，
    并可在保存前移除附件。
20. `HUB-TASK-MEDIA-02`：应用持久保存所选文档 URI 的读取授权；图片显示缩略图，视频显示
    可辨识的视频卡片并可交给系统播放器打开。
21. `HUB-TASK-UPDATE-01`：编辑任务时保留 ID、状态、分类和优先级，只更新表单字段。
22. `HUB-TASK-COMPAT-01`：没有详情或附件字段的旧 JSON 任务按空详情、空附件读取。
23. `HUB-TASK-NAV-01`：详情与编辑目的地属于可恢复 UI State，返回时回到来源任务列表。
24. `HUB-TASK-REFRESH-01`：任务保存后立即发布新快照，并进入“全部”任务列表，使刚新增或
    修改日期的任务始终可见；持久化失败时恢复保存前快照。
25. `HUB-PROFILE-01`：“我的家庭”展示家庭品牌信息、今日完成进度、任务总数和成长记录数。
26. `HUB-PROFILE-02`：家庭资料、成员管理、通知设置、数据与隐私、关于应用以清晰分组卡片
    呈现；未完成入口必须提供明确反馈。
27. `HUB-EXIT-01`：顶层页面第一次系统返回或边缘返回仅提示再次返回退出；在 `2000ms`
    窗口内第二次返回才退出，超时后重新计数。
28. `HUB-EXIT-02`：任务抽屉打开时返回优先关闭抽屉，二级页面返回优先回到上一级，均不计入
    顶层退出次数。
29. `HUB-CHILD-PROFILE-01`：成长页展示小名“优优”、大名“王晞辰”和生日“2022年8月26日”。
30. `HUB-CHILD-AGE-01`：年龄由生日和当前日期动态计算，未满周岁显示月龄，满周岁后显示
    周岁和剩余月数，不允许写死年龄。
31. `HUB-CHILD-BIRTHDAY-01`：成长页展示距离下一次生日的自然日数量；生日当天显示“今天”。
32. `HUB-GROWTH-PAGE-01`：成长页使用孩子资料概览卡、生日/年龄/下次生日数据卡和带类型、
    完整日期的成长时间线。
33. `HUB-GROWTH-SPACING-01`：成长页标题区域使用独立顶部间距，不得紧贴系统状态栏。
34. `HUB-GROWTH-DETAIL-01`：点击成长时间线记录进入二级详情页，展示日期、标题、类型、详情
    和全部媒体附件；新建与编辑复用同一完整表单。
35. `HUB-GROWTH-COMPAT-01`：旧成长记录缺少详情或附件时按空值读取。
36. `HUB-TASK-TAG-01`：任务表单允许多选已有标签，并允许创建自定义标签；自定义标签自动选中。
37. `HUB-TASK-TAG-02`：标签保存前去除首尾空白、忽略空标签，并按大小写不敏感去重。
38. `HUB-TASK-TAG-03`：已使用和新建的标签进入可复用标签集合，保存后立即随任务快照刷新并持久化。
39. `HUB-GROWTH-COVER-01`：成长时间线封面使用附件中第一张可读取图片；没有图片或图片失效时
    使用由记录 ID 决定的稳定默认配色与树苗图标。
40. `HUB-BACKUP-01`：任务、标签、成长记录、详情及仍可读取的图片和视频导出为带版本号的
    单个备份文件，用户通过系统文件选择器决定保存位置。
41. `HUB-RESTORE-01`：导入前校验备份格式和版本，将媒体恢复到应用私有目录，并通过 MVI
    Intent 合并进 Repository 的完整快照；相同 ID 保留本机版本，新 ID 追加，标签去重。
42. `HUB-RESTORE-02`：成功导入后立即发布并持久化新快照；应用重启后恢复结果保持不变。
43. `HUB-BACKUP-ERROR-01`：损坏、版本不支持或无法读取的备份不得修改当前数据，并显示失败提示。
44. `HUB-REMINDER-01`：任务可选择具体提醒时间；未来提醒由系统 AlarmManager 调度，到时发送
    通知，点击通知进入对应任务详情。
45. `HUB-REMINDER-02`：编辑提醒会替换旧调度，关闭提醒或删除任务会取消调度；设备重启后
    从本地快照重新调度未来提醒。
46. `HUB-REMINDER-PERSIST-01`：提醒时间随任务 JSON 和备份文件往返，旧任务缺少字段时按无提醒读取。
47. `HUB-CALENDAR-01`：任务可通过系统 Calendar Insert Intent 预填标题、详情、开始时间；
    没有提醒时间时按截止日期创建全天日程，最终保存由用户在系统日历确认。

#### Boundary Cases

1. 今日没有任务。
2. 本周日跨月。
3. 所有今日任务均已完成。
4. 删除最后一条任务或成长记录。
5. SharedPreferences 中存在损坏 JSON。
6. 相同日期的多条成长记录。
7. 用户取消系统图库选择。
8. 同时选择图片和视频。
9. 已授权媒体被用户从系统中删除或访问失效。
10. 编辑或删除当前正在查看的任务。
11. 第一次返回后超过退出窗口再返回。
12. 第一次返回后打开并关闭任务抽屉。
13. 当前日期早于生日。
14. 生日当天以及跨年的下一次生日计算。
15. 自定义标签为空、与已有标签仅大小写不同或包含首尾空白。
16. 旧成长记录没有详情和附件。
17. 成长记录只有视频、首张图片失效或没有任何附件。
18. 备份文件损坏、版本过新、部分原媒体已被删除。
19. 导入数据与本机数据存在相同 ID 和重复标签。
20. 通知权限被拒绝、提醒时间已经过去、任务被删除或设备重启。
21. 设备没有可处理 Calendar Insert Intent 的日历应用。

#### Android Integration

1. UI 位于 `:feature:family-hub` Android Library Module。
2. UI 使用 XML View 和一个 Feature Activity。
3. `FamilyHubViewModel` 是 StateFlow 的唯一拥有者，UI 通过 Intent 发送用户意图。
4. View 使用 `repeatOnLifecycle` 收集状态；一次性消息使用受控 SharedFlow Effect。
5. Repository 拥有业务数据 Single Source of Truth，DataSource 仅负责 SharedPreferences I/O。
6. `java.time.LocalDate` 通过 core library desugaring 支持 API 23。
7. `:app` 只负责启动 `FamilyHubActivity`，不包含业务规则和数据访问。

#### Out Of Scope

1. 多家庭、多孩子和成员权限。
2. 相机拍摄、应用内视频剪辑、媒体文件复制和收藏。
3. Room、网络与后台任务。

#### Open Questions

1. 多孩子切换方式留到 Growth v2，不阻塞实现。
2. Room 迁移在数据模型增加备注、图片或成员关联时重新评估，不阻塞实现。

## Architecture And Design

### Migrated Architecture Note

#### Context

本版本首次把完整 Android UI 和本地持久化接入 Liora。项目级架构要求 UI Feature 使用
MVI、StateFlow、Coroutines 和单向数据流，同时避免在 `:app` 中堆积业务。

#### Module

```text
Responsibility: 提供首页、家庭任务和孩子成长组成的单一本地家庭日常闭环。
Public API: FamilyHubActivity（由 :app 启动）。
Allowed Dependencies: AndroidX Lifecycle、Kotlin Coroutines、:app 中已迁移的纯领域模型。
Forbidden Dependencies: 其他 Feature、网络 Client、数据库实现、:app 业务类型。
Owner: Family Hub Feature。
Test Strategy: Reducer/Store/Repository JVM 测试，Activity 启动设备测试，Debug 构建。
```

#### Decision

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

#### Extraction Triggers

出现以下任一情况时，评估将 `familytask` 或 `growth` 提取为独立 Feature，并把跨 Feature 数据
下沉到稳定 Service API：

1. 业务拥有独立导航图或三个以上页面。
2. 需要被其他 Feature 复用或独立发布测试。
3. Repository 公共 API 被另一业务调用。
4. 两个领域开始需要不同发布节奏或所有者。

任务页面数量已达到拆分评估信号，但本次不立即拆分：详情、编辑器和列表共享同一个任务
State Owner，且首页仍直接消费任务摘要；现在拆分会先引入不稳定的跨 Feature Service。
退出条件保持为出现第二个消费者或任务领域需要独立发布时执行提取。

#### MVI Contract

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

#### Consequences

优点是 `:app` 保持轻薄、业务状态只有一个来源，并且 V1 可以用少量依赖完成。代价是
Family Hub 暂时包含两个领域；Extraction Triggers 防止它演化为无边界超级模块。

#### Baseline Exceptions

FamilyTask v1 架构说明原计划在完整 UI 开始时迁移到 `:feature:family-task`。本版本采用
`:feature:family-hub` 是有边界的临时例外：当前首页必须同时消费任务与成长摘要，而尚未出现
稳定的跨 Feature Service Contract。退出方案是按上述触发条件拆分并下沉 Contract。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

```text
docs/harness/features/family-hub-ui-v1/plan.md
```

Required Test Classes：

```text
com.lwangpan.liora.familyhub.FamilyHubReducerTest
com.lwangpan.liora.familyhub.FamilyHubRepositoryTest
```

#### Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `HUB-T01` | `HUB-TASK-VALID-01` | 空白任务标题被拒绝 | JVM |
| `HUB-T02` | `HUB-TASK-FILTER-01` | 今天筛选仅包含今天截止任务 | JVM |
| `HUB-T03` | `HUB-TASK-FILTER-02` | 本周筛选正确处理周日和跨月 | JVM |
| `HUB-T04` | `HUB-TASK-TOGGLE-01` | 完成任务后首页进度更新 | JVM |
| `HUB-T05` | `HUB-GROWTH-VALID-01` | 空白成长标题被拒绝 | JVM |
| `HUB-T06` | `HUB-GROWTH-SORT-01` | 成长记录按日期倒序 | JVM |
| `HUB-T07` | `HUB-PERSIST-01` | 写入并重新读取完整快照 | JVM |
| `HUB-T08` | `HUB-HOME-01` | 首页只展示前三条今日任务 | JVM |
| `HUB-T09` | `HUB-ERROR-01` | 损坏数据映射为稳定失败 | JVM |
| `HUB-T10` | `HUB-NAV-01` | 切换目的地保留业务集合 | JVM |
| `HUB-T11` | `HUB-DRAWER-03` | 选择分类只改变可见任务，不改变业务集合 | JVM |
| `HUB-T12` | `HUB-TASK-EDITOR-01` | 完整表单保存标题、日期、详情和附件 | JVM |
| `HUB-T13` | `HUB-TASK-UPDATE-01` | 编辑完整任务保留 ID、状态、分类与优先级 | JVM |
| `HUB-T14` | `HUB-TASK-COMPAT-01` | 旧 JSON 无详情和附件时可正常读取 | JVM |
| `HUB-T15` | `HUB-TASK-MEDIA-01` | 多个图片和视频附件随快照持久化恢复 | JVM |
| `HUB-T16` | `HUB-TASK-REFRESH-01` | 保存先发布快照，写入失败时恢复旧快照 | JVM |
| `HUB-T17` | `HUB-EXIT-01` | 退出窗口内第二次返回退出，超时后重新计数 | JVM |
| `HUB-T18` | `HUB-CHILD-AGE-01` | 年龄按周岁和月数动态计算 | JVM |
| `HUB-T19` | `HUB-CHILD-BIRTHDAY-01` | 下次生日处理生日当天和跨年 | JVM |
| `HUB-T20` | `HUB-TASK-TAG-02` | 标签去空白、忽略空值并按大小写去重 | JVM |
| `HUB-T21` | `HUB-GROWTH-DETAIL-01` | 成长详情、附件和标签集合随完整快照往返 | JVM |
| `HUB-T22` | `HUB-RESTORE-01` | 导入合并按 ID 保留本机版本并去重标签 | JVM |
| `HUB-T23` | `HUB-BACKUP-01` | 单文件备份往返保留完整字段和媒体 | 设备测试 |
| `HUB-T24` | `HUB-REMINDER-PERSIST-01` | 提醒时间随快照编解码和备份往返 | 设备测试 |
| `HUB-T25` | `HUB-REMINDER-02` | 任务提醒集合只保留未来提醒并可取消 | JVM |
| `HUB-A01` | Android Integration | Activity 可启动并显示首页 | 设备测试 |
| `HUB-A02` | Android Integration | 任务详情和完整编辑表单可打开 | 设备测试 |
| `HUB-A03` | `HUB-PROFILE-01` | 我的家庭页面可显示动态概览和分组入口 | 设备测试 |
| `HUB-A04` | `HUB-GROWTH-PAGE-01` | 成长页显示孩子资料、动态年龄和时间线 | 设备测试 |
| `HUB-A05` | `HUB-GROWTH-DETAIL-01` | 时间线可打开成长详情并进入完整编辑表单 | 设备测试 |
| `HUB-A06` | `HUB-TASK-TAG-01` | 任务编辑器可选择已有标签和创建标签 | 设备测试 |
| `HUB-A07` | `HUB-GROWTH-COVER-01` | 成长首图显示，缺图时稳定回退默认封面 | 设备测试 |
| `HUB-A08` | `HUB-BACKUP-01` | 系统文件选择器可导出单文件备份 | 设备测试 |
| `HUB-A09` | `HUB-RESTORE-02` | 导入后立即刷新且重启应用仍保留 | 设备测试 |
| `HUB-A10` | `HUB-REMINDER-01` | 真机调度通知并可从通知进入任务详情 | 设备测试 |
| `HUB-A11` | `HUB-CALENDAR-01` | 系统日历编辑页收到正确的预填内容 | 设备测试 |

#### Not Tested In This Version

1. SharedPreferences 框架本身由 Android 平台负责；JVM 使用可替换 DataSource Fake 验证序列。
2. 精确像素和动画时长通过人工视觉检查，不建立易碎截图测试。
3. 设备测试需要本机模拟器，缺失时仅归档为环境限制，不伪造通过。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `VERIFIED`、Revision `10`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
