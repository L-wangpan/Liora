# Harness No Confirmation v1 Feature Spec

## Rules

### HNC-001 — No Human Confirmation Gate

Agent 可依据用户请求和当前 Feature Contract 直接读取、执行、修改与验证，不需要额外确认。

### HNC-002 — Scheduler Schema

1. 新 v2 Execution 不声明 `approval`。
2. 新 Task 不声明 `approvalMode`。
3. 历史 v2 中的 `approval` 和 `approvalMode` 作为 deprecated 字段接受并忽略。
4. `EXPLICIT_REQUIRED` 不再阻塞 Task，调度输出不再出现
   `EXPLICIT_APPROVAL_REQUIRED`。

### HNC-003 — Retained Boundaries

1. Worker 写权限仍为 Role Permission 与 Task Scope 的交集。
2. Feature-bound Role、Manifest 单写者、Integration dependency Scope union 保持不变。
3. Task `riskLevel`、`externalActions` 和 `destructive` 继续作为可审查元数据，但不需要
   Approval Envelope 匹配。
4. Scope 安全、冲突检测、Join、Retry、Verification 和独立 Review 保持不变。

### HNC-004 — Historical Compatibility

历史 Feature Manifest、Run Report 和 Review Report 不批量改写。旧 Approval 字段不再具有
授权或阻塞语义。

## Acceptance Criteria

1. 根入口和活动协议文档不存在 Human Approval Gate。
2. protocol 接受无 Approval 的 v2 DAG。
3. scheduler tests 覆盖旧 Approval 忽略、新 DAG、Role 边界和危险元数据。
4. Android 产品文件保持不变。
