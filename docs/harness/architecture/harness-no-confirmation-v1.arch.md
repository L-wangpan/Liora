# Harness No Confirmation v1 Architecture Note

## Context

确认流程同时存在于启动入口和 Execution DAG，导致每个任务开始及范围变化都需要人工往返。
用户明确要求取消该流程。

## Decision

1. 删除启动层 Human Approval Gate。
2. 调度控制由 `Role Permission ∩ Task Scope` 承担。
3. `approval`、`approvalMode` 仅作为旧 v2 兼容输入存在，Validator 不解释其内容，
   Scheduler 不根据它们阻塞 Task。
4. 风险和动作字段保留为 Review 元数据；真正的危险操作仍受执行环境安全策略控制。
5. 历史证据不可改写，因此旧报告中的 Approval 描述保留历史含义。

## Consequences

- Agent 可以连续完成已请求任务，减少等待。
- Harness 不再提供人工授权范围证明；安全边界转为 Role、Task Scope、Review 和运行环境。
- Scope 或目标变化由 Agent 按用户请求合理处理，不再产生确认状态。

## Bootstrap Authorization

用户已明确确认取消确认流程。本 Feature 可修改 `AGENTS.md`、`HARNESS.md`、
`docs/harness/**`、`scripts/harness_scheduler.py` 和 scheduler tests，不修改 Android 产品文件。
