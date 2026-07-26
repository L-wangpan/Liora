# Family Hub UI v1 RED Run

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Base Commit: `4c84dc5`
- Run ID: `20260725T-red`

## Command

```text
scripts/harness.sh unit
```

## Result

- Exit code: `1`
- Tests executed: `6`
- Expected failures: `3`
- Compilation/dependency failures: `0`

## Expected Failure Evidence

1. `FamilyHubReducerTest.blankTitlesAreRejected`：标题校验占位实现仍返回 true。
2. `FamilyHubReducerTest.homeUsesFirstThreeSortedTodayTasksAndProgress`：首页任务尚未排序和截断。
3. `FamilyHubReducerTest.growthRecordsUseDateDescendingThenId`：成长记录尚未按规则排序。

其余 Repository 写入/发布、读取以及周筛选测试通过。失败原因是缺少预期行为，不是构建、
依赖或环境错误，满足 Red Gate。
