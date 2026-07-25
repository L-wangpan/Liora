# Harness Parallel Scheduling v1 Test Plan

## Source

`docs/harness/specs/harness-parallel-scheduling-v1.spec.md`

Required Harness Tasks：

```text
protocol
scheduler-test
```

## Test Matrix

| Test ID | Spec Rule | 场景 |
| --- | --- | --- |
| HPS-T001 | HPS-001 | 旧 v1 Manifest 无新字段可通过并返回 legacy 结果 |
| HPS-T002 | HPS-001 | v1 声明 v2 字段被拒绝；v2 默认 FULL |
| HPS-T003 | HPS-003 | 非法 profile、strategy、worker、depth、status、attempt 被拒绝 |
| HPS-T004 | HPS-003 | 重复、自引用、未知依赖与未知 parent 被拒绝 |
| HPS-T005 | HPS-003 | dependency cycle 与 parent cycle 被拒绝 |
| HPS-T006 | HPS-005 | depth 2 通过，depth 3 拒绝 |
| HPS-T007 | HPS-007 | 非法路径、无序 W/W 与 W/R 冲突被拒绝 |
| HPS-T008 | HPS-007 | 有传递依赖的重叠 Scope 通过 |
| HPS-T009 | HPS-008 | 两个独立 Task 在同一 Wave；serial 只选一个 |
| HPS-T010 | HPS-008 | RUNNING Task 扣减全局槽位 |
| HPS-T011 | HPS-008 | 超过槽位时按关键路径、ID 确定性排序 |
| HPS-T012 | HPS-009 | 失败分支局部 RETRY，成功分支不重跑 |
| HPS-T013 | HPS-009 | 重试耗尽阻塞下游但不阻塞独立分支 |
| HPS-T014 | HPS-004 | Join 覆盖所有 child，等待全部终态 |
| HPS-T015 | HPS-004 | Required child 失败时 Join 只能汇总 BLOCKED |
| HPS-T016 | HPS-004 | 终态缺 output、SKIPPED 缺原因被拒绝 |
| HPS-T017 | HPS-008 | 全部成功输出 COMPLETE |
| HPS-T018 | HPS-006 | approval revision 不匹配或范围扩大时拒绝调度 |
| HPS-T019 | HPS-002 | verify 按 FULL/LIGHTWEIGHT/FAST 校验产物 |
| HPS-T020 | HPS-008 | Shell schedule 对非法 ID、缺文件返回非零且不启动 Agent |

## RED Expectation

实现前 `scheduler-test` 必须失败，因为共享调度模块和 Harness Task 尚不存在。该失败是缺少
目标能力，而不是 Android 构建、环境或第三方依赖错误。

## Not Tested In This Version

1. 真实 AI Runtime 的启动、取消和跨进程资源占用。
2. 多机器分布式调度。
3. Android 产品功能行为。

