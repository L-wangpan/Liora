# Harness Parallel Scheduling v1 Product Request

## Human Intent

```text
在 Harness 流程中支持任务拆分和多 Agent 协作调度。如果子 Agent 内部串行任务过多，
继续拆分为子任务，完成后分层合并。引入 Fast、Lightweight、Full 流程，减少小任务的
流程和文件开销。
```

## Scenario

Liora 的 Feature、构建配置和架构治理任务复杂度差异很大。当前所有任务都串行经过同一套
完整 Gate，并要求每个 Agent 生成独立文件，导致简单任务耗时和产物数量接近大型产品功能。
当任务内部存在多个独立调查、实现或审查分支时，Harness 还缺少显式依赖、写入范围和
分层汇总规则，无法安全缩短关键路径。

## MVP Scope

第一版包含：

1. `FAST`、`LIGHTWEIGHT`、`FULL` 三种工作流 Profile。
2. 可选的 Feature Execution DAG，声明 Task、Role、依赖、读写范围、状态和输出。
3. Root 与子 Agent 的递归 Fan-out/Fan-in，最大递归深度和最大并发 Worker。
4. 关键路径优先、写入范围冲突检测、Join Barrier 和失败分支局部重试。
5. Human Approval 对已声明 DAG 子任务继承；扩大范围时重新审批。
6. 将持久化要求从“每个 Agent 一个文件”收敛为“每个 Gate 一份证据”。
7. `scripts/harness.sh schedule <feature>` 输出当前可调度任务波次。
8. `scripts/harness.sh protocol` 校验 Execution DAG，同时保持旧 Manifest 兼容。
9. 使用本 Feature 自身进行多 Agent 调研、汇总、验证与独立审查。

## Non-Goals

第一版不包含：

1. 绕过运行环境的 Agent 并发上限。
2. 允许多个 Agent 同时写同一文件或未经协调自动合并冲突。
3. 由 Shell Script 直接启动某个特定 AI 产品的 Agent。
4. 删除现有历史 Run、Review 或 Feature 产物。
5. 修改 Android 产品源码、资源、Gradle 依赖或业务行为。
6. 让子 Agent 通过递归拆分扩大 Human Approval 范围。

## Success Criteria

1. 合法 DAG 能稳定输出不超过并发上限的 Ready Wave。
2. 未知依赖、循环依赖、重复 Task ID、非法状态和重叠写入范围被拒绝。
3. 子任务拆分遵守最大深度，父任务能以 Join Barrier 汇总所有必需分支。
4. 旧 Feature Manifest 无需迁移即可通过 protocol。
5. FAST 和 LIGHTWEIGHT 明显减少强制 Gate 与持久化文件，FULL 保持现有审计能力。
6. 多 Agent 中间调查不强制单独写文件，Gate 转换仍留下完整证据。
7. protocol、调度器测试和独立 Review 全部通过。

## Assumptions

1. 当前执行环境通常最多允许 Root 加 3 个 Worker；Manifest 可声明更低上限。
2. Harness 负责规划和验证调度，不绑定具体 Agent Runtime。
3. 写入范围无法证明互斥时按冲突处理，宁可串行。
4. 最大递归深度默认 2，避免 Agent 管理开销超过并行收益。
5. 现有 Manifest 未声明 `workflowProfile` 或 `execution` 时默认按 `FULL` 处理。
