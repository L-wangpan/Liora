# FamilyTask v1 Test Plan

## Source

Spec：

```text
docs/harness/specs/family-task-v1.spec.md
```

Required JVM Test Class：

```text
com.lwangpan.liora.familytask.FamilyTaskTest
```

## Rule Matrix

| Test ID | Spec Rule | 场景 | Layer |
| --- | --- | --- | --- |
| `FT-T01` | `FT-VALID-01` | 空白标题创建或校验失败 | JVM |
| `FT-T02` | `FT-DUE-01` | 昨天截止且未完成时逾期 | JVM |
| `FT-T03` | `FT-DUE-01` | 今天截止不逾期 | JVM |
| `FT-T04` | `FT-DUE-02` | 已完成且日期已过仍不逾期 | JVM |
| `FT-T05` | `FT-SORT-01` | 未完成任务排在已完成任务前 | JVM |
| `FT-T06` | `FT-SORT-02` | 低优先级逾期任务排在高优先级未逾期任务前 | JVM |
| `FT-T07` | `FT-SORT-03` | 逾期状态相同时高优先级在前 | JVM |
| `FT-T08` | `FT-SORT-04` | 其他排序键相同时有截止日期的任务在前 | JVM |
| `FT-T09` | `FT-SORT-05` | 其他排序键相同时较早截止日期在前 | JVM |
| `FT-T10` | `FT-SORT-06` | 所有业务排序键相同时按 ID 稳定排序 | JVM |

## Android Instrumentation Tests

v1 暂不要求。FamilyTask 接入首页 UI 后再补。

## Not Tested In This Version

1. 数据库读写
2. 通知触发
3. 多用户协作
4. 时区和具体时间点
