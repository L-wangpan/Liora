# Family Hub UI v1 Feature Spec

## Source

```text
docs/harness/requests/family-hub-ui-v1.md
```

## Domain Model

### FamilyTask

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

### TaskAttachment

1. `uri: String`
2. `type: IMAGE | VIDEO`

### GrowthRecord

1. `id: String`
2. `title: String`
3. `type: GrowthRecordType`
4. `date: LocalDate`
5. `details: String`
6. `attachments: List<TaskAttachment>`

### ChildProfile

1. `nickname: 优优`
2. `fullName: 王晞辰`
3. `birthDate: 2022-08-26`

### FamilyHubState

显式表示 `Loading`、`Empty`、`Content` 和 `Error`；`Content` 包含任务、成长记录、筛选条件
、可复用任务标签和当前底部导航目的地的完整不可变快照。

## Rules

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

## Boundary Cases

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

## Android Integration

1. UI 位于 `:feature:family-hub` Android Library Module。
2. UI 使用 XML View 和一个 Feature Activity。
3. `FamilyHubViewModel` 是 StateFlow 的唯一拥有者，UI 通过 Intent 发送用户意图。
4. View 使用 `repeatOnLifecycle` 收集状态；一次性消息使用受控 SharedFlow Effect。
5. Repository 拥有业务数据 Single Source of Truth，DataSource 仅负责 SharedPreferences I/O。
6. `java.time.LocalDate` 通过 core library desugaring 支持 API 23。
7. `:app` 只负责启动 `FamilyHubActivity`，不包含业务规则和数据访问。

## Out Of Scope

1. 多家庭、多孩子和成员权限。
2. 相机拍摄、应用内视频剪辑、媒体文件复制和收藏。
3. Room、网络与后台任务。

## Open Questions

1. 多孩子切换方式留到 Growth v2，不阻塞实现。
2. Room 迁移在数据模型增加备注、图片或成员关联时重新评估，不阻塞实现。
