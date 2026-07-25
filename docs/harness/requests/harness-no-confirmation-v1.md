# Harness No Confirmation v1 Product Request

## Human Intent

取消 Harness 的确认流程。Agent 不再因为读取工程、运行命令、修改文件或 Task Scope
变化而等待人工确认。

## Scope

1. 删除根协议和 Codex Adapter 的 Human Approval Gate。
2. 删除当前工作流、角色、契约、模板与 Review Checklist 中的确认/Approval Envelope 要求。
3. Execution DAG 不再要求 `approval` 或 `approvalMode`，不再产生
   `EXPLICIT_APPROVAL_REQUIRED`。
4. 保留 Role、Task Scope、Feature-bound 路径、Scope 冲突、风险记录、Join、Retry、
   独立 Review 和系统级危险操作保护。
5. 历史 Manifest、Run 和 Review 不改写；旧 v2 Approval 字段兼容读取但不再产生阻塞。

## Non-Goals

1. 不取消运行环境、操作系统或工具自身的安全限制。
2. 不扩大任何 Role 的最大写权限。
3. 不修改 Android 产品源码或业务行为。

## Success Criteria

1. 新任务开始前无需用户回复“确认”。
2. 无 Approval 字段的 v2 DAG 可以通过 protocol 并输出 Ready Wave。
3. 旧 v2 Approval 字段不会触发等待或范围校验。
4. Role/Task Scope 和治理路径保护继续有效。
