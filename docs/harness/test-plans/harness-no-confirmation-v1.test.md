# Harness No Confirmation v1 Test Plan

## Required Harness Tasks

```text
protocol
scheduler-test
```

## Matrix

| Test ID | Rule | 场景 |
| --- | --- | --- |
| HNC-T001 | HNC-002 | 无 approval 的 v2 DAG 通过并 Ready |
| HNC-T002 | HNC-002 | 旧 approval/approvalMode 被接受且不阻塞 |
| HNC-T003 | HNC-003 | Role、Feature-bound path 和 Integration union 仍拒绝越权 |
| HNC-T004 | HNC-003 | risk/externalActions/destructive 作为元数据通过类型校验 |
| HNC-T005 | HNC-001 | 活动入口与协议不再要求确认 |

## RED Expectation

实现前无 `execution.approval` 的 Manifest 会被 protocol 拒绝，旧
`approvalMode=EXPLICIT_REQUIRED` 仍会被调度为等待。
