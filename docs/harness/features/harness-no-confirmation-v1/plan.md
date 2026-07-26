# Harness No Confirmation v1 Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

取消 Harness 的确认流程。Agent 不再因为读取工程、运行命令、修改文件或 Task Scope
变化而等待人工确认。

#### Scope

1. 删除根协议和 Codex Adapter 的 Human Approval Gate。
2. 删除当前工作流、角色、契约、模板与 Review Checklist 中的确认/Approval Envelope 要求。
3. Execution DAG 不再要求 `approval` 或 `approvalMode`，不再产生
   `EXPLICIT_APPROVAL_REQUIRED`。
4. 保留 Role、Task Scope、Feature-bound 路径、Scope 冲突、风险记录、Join、Retry、
   独立 Review 和系统级危险操作保护。
5. 历史 Manifest、Run 和 Review 不改写；旧 v2 Approval 字段兼容读取但不再产生阻塞。

#### Non-Goals

1. 不取消运行环境、操作系统或工具自身的安全限制。
2. 不扩大任何 Role 的最大写权限。
3. 不修改 Android 产品源码或业务行为。

#### Success Criteria

1. 新任务开始前无需用户回复“确认”。
2. 无 Approval 字段的 v2 DAG 可以通过 protocol 并输出 Ready Wave。
3. 旧 v2 Approval 字段不会触发等待或范围校验。
4. Role/Task Scope 和治理路径保护继续有效。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `DONE`，当前 Role 为 `workflow-coordinator`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

### Legacy Execution Snapshot

```json
{
  "revision": 1,
  "strategy": "serial",
  "maxWorkers": 1,
  "maxDepth": 2,
  "tasks": [
    {
      "id": "remove-confirmation",
      "kind": "task",
      "role": "harness-maintainer",
      "parentTask": null,
      "dependsOn": [],
      "readScopes": [
        "AGENTS.md",
        "HARNESS.md",
        "docs/harness/**",
        "scripts/**"
      ],
      "writeScopes": [
        "AGENTS.md",
        "HARNESS.md",
        "docs/harness/README.md",
        "docs/harness/artifacts.md",
        "docs/harness/contracts.md",
        "docs/harness/review-checklist.md",
        "docs/harness/roles.md",
        "docs/harness/templates/**",
        "docs/harness/workflow.md",
        "scripts/harness_scheduler.py",
        "scripts/tests/**"
      ],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 2,
      "required": true,
      "riskLevel": "MEDIUM",
      "externalActions": [],
      "destructive": false,
      "output": {
        "summary": "根确认 Gate、Approval Envelope 与显式确认阻塞已移除",
        "changedPaths": [
          "AGENTS.md",
          "HARNESS.md",
          "docs/harness/",
          "scripts/harness_scheduler.py",
          "scripts/tests/test_harness_scheduler.py"
        ],
        "evidence": [
          "bash scripts/harness.sh scheduler-test",
          "bash scripts/harness.sh protocol"
        ],
        "blockers": []
      }
    }
  ]
}
```

## Rules

### Migrated Feature Spec

#### Rules

##### HNC-001 — No Human Confirmation Gate

Agent 可依据用户请求和当前 Feature Contract 直接读取、执行、修改与验证，不需要额外确认。

##### HNC-002 — Scheduler Schema

1. 新 v2 Execution 不声明 `approval`。
2. 新 Task 不声明 `approvalMode`。
3. 历史 v2 中的 `approval` 和 `approvalMode` 作为 deprecated 字段接受并忽略。
4. `EXPLICIT_REQUIRED` 不再阻塞 Task，调度输出不再出现
   `EXPLICIT_APPROVAL_REQUIRED`。

##### HNC-003 — Retained Boundaries

1. Worker 写权限仍为 Role Permission 与 Task Scope 的交集。
2. Feature-bound Role、Manifest 单写者、Integration dependency Scope union 保持不变。
3. Task `riskLevel`、`externalActions` 和 `destructive` 继续作为可审查元数据，但不需要
   Approval Envelope 匹配。
4. Scope 安全、冲突检测、Join、Retry、Verification 和独立 Review 保持不变。

##### HNC-004 — Historical Compatibility

历史 Feature Manifest、Run Report 和 Review Report 不批量改写。旧 Approval 字段不再具有
授权或阻塞语义。

#### Acceptance Criteria

1. 根入口和活动协议文档不存在 Human Approval Gate。
2. protocol 接受无 Approval 的 v2 DAG。
3. scheduler tests 覆盖旧 Approval 忽略、新 DAG、Role 边界和危险元数据。
4. Android 产品文件保持不变。

## Architecture And Design

### Migrated Architecture Note

#### Context

确认流程同时存在于启动入口和 Execution DAG，导致每个任务开始及范围变化都需要人工往返。
用户明确要求取消该流程。

#### Decision

1. 删除启动层 Human Approval Gate。
2. 调度控制由 `Role Permission ∩ Task Scope` 承担。
3. `approval`、`approvalMode` 仅作为旧 v2 兼容输入存在，Validator 不解释其内容，
   Scheduler 不根据它们阻塞 Task。
4. 风险和动作字段保留为 Review 元数据；真正的危险操作仍受执行环境安全策略控制。
5. 历史证据不可改写，因此旧报告中的 Approval 描述保留历史含义。

#### Consequences

- Agent 可以连续完成已请求任务，减少等待。
- Harness 不再提供人工授权范围证明；安全边界转为 Role、Task Scope、Review 和运行环境。
- Scope 或目标变化由 Agent 按用户请求合理处理，不再产生确认状态。

#### Bootstrap Authorization

用户已明确确认取消确认流程。本 Feature 可修改 `AGENTS.md`、`HARNESS.md`、
`docs/harness/**`、`scripts/harness_scheduler.py` 和 scheduler tests，不修改 Android 产品文件。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Required Harness Tasks

```text
protocol
scheduler-test
```

#### Matrix

| Test ID | Rule | 场景 |
| --- | --- | --- |
| HNC-T001 | HNC-002 | 无 approval 的 v2 DAG 通过并 Ready |
| HNC-T002 | HNC-002 | 旧 approval/approvalMode 被接受且不阻塞 |
| HNC-T003 | HNC-003 | Role、Feature-bound path 和 Integration union 仍拒绝越权 |
| HNC-T004 | HNC-003 | risk/externalActions/destructive 作为元数据通过类型校验 |
| HNC-T005 | HNC-001 | 活动入口与协议不再要求确认 |

#### RED Expectation

实现前无 `execution.approval` 的 Manifest 会被 protocol 拒绝，旧
`approvalMode=EXPLICIT_REQUIRED` 仍会被调度为等待。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
