# Family Hub UI v1 Test Plan

## Source

```text
docs/harness/specs/family-hub-ui-v1.spec.md
```

Required Test Classes：

```text
com.lwangpan.liora.familyhub.FamilyHubReducerTest
com.lwangpan.liora.familyhub.FamilyHubRepositoryTest
```

## Rule Matrix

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

## Not Tested In This Version

1. SharedPreferences 框架本身由 Android 平台负责；JVM 使用可替换 DataSource Fake 验证序列。
2. 精确像素和动画时长通过人工视觉检查，不建立易碎截图测试。
3. 设备测试需要本机模拟器，缺失时仅归档为环境限制，不伪造通过。
