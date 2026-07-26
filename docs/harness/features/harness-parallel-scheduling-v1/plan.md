# Harness Parallel Scheduling v1 Plan

## Intent

此 Plan 由 schema 2 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
在 Harness 流程中支持任务拆分和多 Agent 协作调度。如果子 Agent 内部串行任务过多，
继续拆分为子任务，完成后分层合并。引入 Fast、Lightweight、Full 流程，减少小任务的
流程和文件开销。
```

#### Scenario

Liora 的 Feature、构建配置和架构治理任务复杂度差异很大。当前所有任务都串行经过同一套
完整 Gate，并要求每个 Agent 生成独立文件，导致简单任务耗时和产物数量接近大型产品功能。
当任务内部存在多个独立调查、实现或审查分支时，Harness 还缺少显式依赖、写入范围和
分层汇总规则，无法安全缩短关键路径。

#### MVP Scope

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

#### Non-Goals

第一版不包含：

1. 绕过运行环境的 Agent 并发上限。
2. 允许多个 Agent 同时写同一文件或未经协调自动合并冲突。
3. 由 Shell Script 直接启动某个特定 AI 产品的 Agent。
4. 删除现有历史 Run、Review 或 Feature 产物。
5. 修改 Android 产品源码、资源、Gradle 依赖或业务行为。
6. 让子 Agent 通过递归拆分扩大 Human Approval 范围。

#### Success Criteria

1. 合法 DAG 能稳定输出不超过并发上限的 Ready Wave。
2. 未知依赖、循环依赖、重复 Task ID、非法状态和重叠写入范围被拒绝。
3. 子任务拆分遵守最大深度，父任务能以 Join Barrier 汇总所有必需分支。
4. 旧 Feature Manifest 无需迁移即可通过 protocol。
5. FAST 和 LIGHTWEIGHT 明显减少强制 Gate 与持久化文件，FULL 保持现有审计能力。
6. 多 Agent 中间调查不强制单独写文件，Gate 转换仍留下完整证据。
7. protocol、调度器测试和独立 Review 全部通过。

#### Assumptions

1. 当前执行环境通常最多允许 Root 加 3 个 Worker；Manifest 可声明更低上限。
2. Harness 负责规划和验证调度，不绑定具体 Agent Runtime。
3. 写入范围无法证明互斥时按冲突处理，宁可串行。
4. 最大递归深度默认 2，避免 Agent 管理开销超过并行收益。
5. 现有 Manifest 未声明 `workflowProfile` 或 `execution` 时默认按 `FULL` 处理。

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
  "strategy": "parallel",
  "maxWorkers": 3,
  "maxDepth": 2,
  "approval": {
    "mode": "INHERIT_FEATURE_PLAN",
    "scopeRevision": 1,
    "inheritToDescendants": true,
    "readScopes": [
      "docs/harness/**",
      "scripts/**"
    ],
    "writeScopes": [
      "docs/harness/README.md",
      "docs/harness/artifacts.md",
      "docs/harness/contracts.md",
      "docs/harness/features/harness-parallel-scheduling-v1.json",
      "docs/harness/review-checklist.md",
      "docs/harness/roles.md",
      "docs/harness/templates/**",
      "docs/harness/workflow.md",
      "scripts/harness.sh",
      "scripts/harness_scheduler.py",
      "scripts/tests/**"
    ],
    "externalActions": [],
    "riskLevel": "MEDIUM",
    "destructiveActionsAllowed": false
  },
  "tasks": [
    {
      "id": "architecture-join",
      "kind": "join",
      "role": "architecture",
      "parentTask": null,
      "dependsOn": [
        "research-compatibility",
        "research-dag",
        "research-scheduler"
      ],
      "readScopes": [
        "docs/harness/**",
        "scripts/**"
      ],
      "writeScopes": [],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 1,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "MEDIUM",
      "output": {
        "summary": "三路只读研究已汇入 Feature Spec 与 Architecture Note",
        "changedPaths": [],
        "evidence": [
          "docs/harness/specs/harness-parallel-scheduling-v1.spec.md"
        ],
        "blockers": []
      }
    },
    {
      "id": "research-compatibility",
      "kind": "task",
      "role": "architecture",
      "parentTask": "architecture-join",
      "dependsOn": [],
      "readScopes": [
        "docs/harness/**"
      ],
      "writeScopes": [],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 1,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "LOW",
      "output": {
        "summary": "收敛 Profile、证据精简、角色与 v1 兼容约束",
        "changedPaths": [],
        "evidence": [
          "structured-agent-result:compatibility"
        ],
        "blockers": []
      }
    },
    {
      "id": "research-dag",
      "kind": "task",
      "role": "architecture",
      "parentTask": "architecture-join",
      "dependsOn": [],
      "readScopes": [
        "docs/harness/**"
      ],
      "writeScopes": [],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 1,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "LOW",
      "output": {
        "summary": "收敛 v2 DAG Schema、授权继承与边界校验",
        "changedPaths": [],
        "evidence": [
          "structured-agent-result:dag-schema"
        ],
        "blockers": []
      }
    },
    {
      "id": "research-scheduler",
      "kind": "task",
      "role": "architecture",
      "parentTask": "architecture-join",
      "dependsOn": [],
      "readScopes": [
        "scripts/**"
      ],
      "writeScopes": [],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 1,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "LOW",
      "output": {
        "summary": "收敛确定性 Wave、关键路径、冲突和局部重试算法",
        "changedPaths": [],
        "evidence": [
          "structured-agent-result:scheduler-design"
        ],
        "blockers": []
      }
    },
    {
      "id": "implement-docs",
      "kind": "task",
      "role": "harness-maintainer",
      "parentTask": null,
      "dependsOn": [
        "architecture-join"
      ],
      "readScopes": [
        "docs/harness/**"
      ],
      "writeScopes": [
        "docs/harness/README.md",
        "docs/harness/artifacts.md",
        "docs/harness/contracts.md",
        "docs/harness/review-checklist.md",
        "docs/harness/roles.md",
        "docs/harness/templates/**",
        "docs/harness/workflow.md"
      ],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 2,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "MEDIUM",
      "output": {
        "summary": "Profile、DAG、角色、授权、Gate Evidence 与 Review Contract 已落地",
        "changedPaths": [
          "docs/harness/"
        ],
        "evidence": [
          "7ea33e7e9827f8d23a3cd54f279fb8d20cfdcb3a"
        ],
        "blockers": []
      }
    },
    {
      "id": "implement-scheduler",
      "kind": "task",
      "role": "harness-maintainer",
      "parentTask": null,
      "dependsOn": [
        "architecture-join"
      ],
      "readScopes": [
        "scripts/**"
      ],
      "writeScopes": [
        "scripts/harness.sh",
        "scripts/harness_scheduler.py",
        "scripts/tests/**"
      ],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 2,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "MEDIUM",
      "output": {
        "summary": "调度器、Shell 接口和单元测试已实现",
        "changedPaths": [
          "scripts/harness.sh",
          "scripts/harness_scheduler.py",
          "scripts/tests/test_harness_scheduler.py"
        ],
        "evidence": [
          "bash scripts/harness.sh scheduler-test"
        ],
        "blockers": []
      }
    },
    {
      "id": "integration",
      "kind": "task",
      "role": "workflow-coordinator",
      "parentTask": null,
      "dependsOn": [
        "implement-docs",
        "implement-scheduler"
      ],
      "readScopes": [
        "docs/harness/**",
        "scripts/**"
      ],
      "writeScopes": [
        "docs/harness/features/harness-parallel-scheduling-v1.json"
      ],
      "status": "SUCCEEDED",
      "attempt": 1,
      "maxAttempts": 1,
      "required": true,
      "approvalMode": "INHERIT",
      "riskLevel": "MEDIUM",
      "output": {
        "summary": "文档、模板、调度器、Shell 接口和测试已完成主线程集成",
        "changedPaths": [
          "docs/harness/",
          "scripts/"
        ],
        "evidence": [
          "1e880614a41bd5e8dd4dc89942eb06d17a5ad4d0"
        ],
        "blockers": []
      }
    }
  ]
}
```

## Rules

### Migrated Feature Spec

#### Source

`docs/harness/features/harness-parallel-scheduling-v1/plan.md`

#### Goal

在不绑定具体 AI Runtime 的前提下，让 Harness 能描述、校验并输出可并行执行的
Agent Task Wave，同时减少非 Gate 中间文件，并保持现有 v1 Feature Manifest 可用。

#### Rules

##### HPS-001 — Manifest Compatibility

1. 现有 `schemaVersion: 1` Manifest 必须继续按 `FULL + legacy sequential` 解释。
2. v1 Manifest 不允许声明 `workflowProfile` 或 `execution`；需要新能力时升级为 v2。
3. v2 Manifest 缺少 `workflowProfile` 时默认 `FULL`，缺少 `execution` 时按串行工作流处理。
4. 模板升级不能批量改写历史 Manifest。

##### HPS-002 — Workflow Profiles

1. `FULL` 保持 v2 现有完整 Gate 和产物。
2. `LIGHTWEIGHT` 用一个 Change Spec 合并 Request、Spec、Architecture 和 Test Plan，
   但仍要求验证与独立 Review。
3. `FAST` 仅用于无产品或架构行为变化、低风险、可逆且可机械验证的操作；它使用一个
   Change Record。源码行为、依赖或版本、权限或安全、持久数据、协议或治理规则变化
   必须升级为 `LIGHTWEIGHT` 或 `FULL`。
4. 本 Feature 修改 Harness 治理，必须使用 `FULL`。

##### HPS-003 — Execution DAG

v2 Manifest 可声明 `execution`：

- `strategy`: `serial | parallel`
- `maxWorkers`: `1..3`，表示 Root Coordinator 之外全树共享的 Worker 数
- `maxDepth`: `0..2`
- `approval`: 包含 `mode=INHERIT_FEATURE_PLAN`、`scopeRevision`、
  `inheritToDescendants`、获批 `readScopes/writeScopes`、`externalActions`、
  `riskLevel` 和 `destructiveActionsAllowed`
- `tasks`: Task 数组

每个 Task 至少包含：

- `id`、`kind=task|join`、`role`
- `parentTask`、`dependsOn`
- `readScopes`、`writeScopes`
- `status`
- `attempt`、`maxAttempts`
- `required`
- `approvalMode=INHERIT|EXPLICIT_REQUIRED`
- `riskLevel=LOW|MEDIUM|HIGH`
- `externalActions`、`destructive`
- `output`

`parentTask` 只表示递归委派层级，不产生隐式执行依赖；执行顺序只由 `dependsOn` 决定。

##### HPS-004 — Status And Join

1. 持久状态为 `PENDING | RUNNING | SUCCEEDED | FAILED | BLOCKED | SKIPPED`；
   `READY` 只由调度器推导。
2. `join` 必须依赖其所有直接子 Task。
3. Join 只有在依赖全部终止后才 Ready；Required 分支失败或阻塞时只能汇总为阻塞，
   不能把失败包装成通过。
4. `SUCCEEDED | FAILED | BLOCKED | SKIPPED` 必须有结构化 `output`；
   `SKIPPED` 必须记录原因。

##### HPS-005 — Recursive Delegation

1. 只有存在至少两个真正独立分支，且能缩短关键路径时才拆分。
2. 子 Task 的读写 Scope 必须是父 Task Scope 的子集，深度不得超过 `maxDepth`。
3. 禁止把同一串行工作按 A→B→C 逐级转交制造假并行。
4. `maxWorkers` 在整棵 Agent 树共享，不按每层重新计算。
5. 叶子 Agent 返回结构化结果，由父级 fan-in；每个 Gate 只保留一份持久证据。

##### HPS-006 — Authorization

1. Workflow Coordinator 是 Feature Gate owner；Task 的 `role` 是 Worker 的局部授权。
2. Worker 实际权限是 Role 权限、Task Scope、Human Approval Envelope 三者的交集。
3. Human Approval 可继承到既有 Task 和范围内子 Task。
4. 扩大文件范围、外部系统、破坏性动作、目标、风险或 Profile 时，Task 必须变为
   `EXPLICIT_REQUIRED` 并暂停。
5. `approval.scopeRevision` 必须匹配 Feature `revision`，否则不能调度。
6. Validator 必须机械校验每个 Task 的 Scope/Action 位于 Approval Envelope 内，写入
   Scope 还必须位于 Role 的最大写权限内。
7. Task 风险不能高于 Approval Envelope；Feature 产物型 Role 只能写当前 Feature 的路径，
   Integration Role 只能写依赖 Worker 写 Scope 的并集。
8. Workflow Coordinator 是 Feature Manifest 唯一写者。FAST Change Executor 可写
   Approval Envelope 内的精确安全文件，但目录级 Scope、Harness 治理、Gradle/版本、
   Build Logic 和 Android Manifest 必须升级 Profile。

##### HPS-007 — Scope Safety

1. Scope 只允许仓库相对 POSIX 文件路径或末尾带 `/**` 的目录路径。
2. 禁止绝对路径、`..`、空路径及其他 Glob。
3. 没有依赖可达关系的 Task 若存在 write/write 或 write/read Scope 重叠，协议校验失败。
4. 有明确传递依赖的 Task 可使用重叠 Scope，因为它们不会并行。

##### HPS-008 — Deterministic Scheduling

1. 调度器是 Python 标准库脚本；`protocol` 与 `schedule` 复用同一个校验器。
2. `scripts/harness.sh schedule <feature>` 只校验并输出 JSON Wave，不修改 Manifest、
   不启动 Agent。
3. 可用槽位为 effective workers 减去 `RUNNING` Task 数；`serial` 策略最多输出一个。
4. Candidate 按下游最长关键路径降序、Task ID 升序排列。
5. Wave 不得和 RUNNING 或本 Wave 已选 Task 产生 Scope 冲突。
6. 输出必须区分 `READY | RUNNING | BLOCKED | COMPLETE | NO_EXECUTION_PLAN`。

##### HPS-009 — Local Retry

1. `FAILED` 且 `attempt < maxAttempts` 时输出 `RETRY`，只重跑失败分支。
2. 已成功且独立的分支不得重跑。
3. 失败耗尽后，依赖它的 Task 不得执行；其他独立 Ready Task 仍可执行。

##### HPS-010 — Review Independence

1. 所有 Worker 输出先汇入唯一 Integration Commit，Verify 和 Review 只绑定该 Commit。
2. 实现参与者不能裁决最终 Review Verdict。
3. 多 Reviewer 结果可机械汇总，但 P1/P2 不能由 Coordinator 静默降级。

#### Acceptance Criteria

1. 新调度器通过合法性、兼容性、并发、冲突、Join、重试与确定性测试。
2. `scripts/harness.sh protocol` 同时接受历史 v1 Manifest 和合法 v2 Manifest。
3. `scripts/harness.sh schedule harness-parallel-scheduling-v1` 输出 JSON Ready Wave。
4. `verify` 能按 Profile 选择必要产物并支持 scheduler test task。
5. 文档明确 Profile、授权继承、递归拆分、Gate Evidence 和独立 Review 规则。

## Architecture And Design

### Migrated Architecture Note

#### Context

现有 Harness 是严格串行状态机，并要求每个 Agent 创建文件，导致调查类任务被串行化且
产生大量低价值文件。并行能力必须保留 Human Approval Gate、Role 权限和独立 Review，
也不能把 Harness 绑定到某一种 Agent Runtime。

#### Decision

1. Feature Gate 状态机与 Task Execution DAG 分层：Manifest `status` 仍表示 Feature Gate，
   `execution.tasks[*].status` 只表示局部 Task 状态。
2. 使用 `scripts/harness_scheduler.py` 作为无副作用的校验和规划内核，
   `scripts/harness.sh` 仅提供 `protocol`、`schedule` 和测试入口。
3. 调度器不启动 Agent、不写 Manifest。Root Workflow Coordinator 根据输出 Wave 分派工作，
   并独占控制面的状态写入。
4. v2 Schema 显式启用新能力；v1 不迁移并继续执行原有 FULL 串行语义。
5. Scope 冲突采用保守的 exact path / trailing `/**` 前缀模型，避免任意 Glob 的歧义。
6. READY 状态不持久化，避免 Manifest 中缓存状态过期。

#### Role And Bootstrap Authorization

用户已在本任务中明确批准实施“并行 Harness v3”，范围包括 Harness 文档、模板、调度与
验证脚本、测试、提交和独立 Review，不包括 Android 产品源码。

在正式角色规则落地前，本 Architecture Note 为本 Feature 提供一次性 bootstrap 授权：

- Architecture/Test Design 可写本 Feature 的 Spec、Architecture Note、Test Plan。
- Harness Maintainer 可写 `docs/harness/**`、`scripts/harness.sh`、
  `scripts/harness_scheduler.py` 和 `scripts/tests/**`。
- Workflow Coordinator 仍独占本 Feature Manifest 控制字段。
- Review Agent 只写本 Feature Review Report。

长期权限由本 Feature 新增的 `Harness Maintainer Agent` 与并行 Role Contract 接管；
此例外随 Feature 进入 `DONE` 终止。

#### Data Flow

```text
Feature Manifest v1/v2
  -> shared validator
  -> normalized execution model
  -> dependency/delegation/scope checks
  -> ready candidates
  -> deterministic conflict-free Wave JSON
  -> Root Coordinator dispatches Agents
  -> structured leaf results
  -> join/integration
  -> one Gate evidence artifact
```

#### Compatibility

- Python 3 标准库实现，无新增第三方依赖。
- `schemaVersion: 1` 缺少新字段时保持旧语义。
- `schemaVersion: 2` 可不声明 execution，此时按所选 Profile 的串行 Gate 工作流执行。
- 本版不删除或重写历史 Run/Review 文件，只改变未来证据规则。

#### Consequences

- Harness 可以在独立 Scope 上并行，同时在控制面保持单写者。
- Task 状态仍需由 Coordinator 根据实际 Agent 结果更新；CLI 不承担 Runtime 编排。
- 保守 Scope 可能拒绝本可并行的宽目录任务，调用方应缩窄 Scope 或增加依赖。

#### Rejected Alternatives

1. 在 Bash 中继续嵌入调度逻辑：难以单元测试且 protocol/schedule 容易漂移。
2. 调度器直接启动 Agent：绑定 Runtime，并越过 Root Coordinator 的授权控制。
3. 任意 Glob Scope：难以稳定证明互斥关系。
4. 为每个 Agent 创建 Markdown：持久文件数量与 Agent 数线性增长。

#### Baseline Exceptions

本 Feature 不修改 Android 产品实现，Android Baseline 不适用。上述 bootstrap 权限是唯一例外，
退出条件为本 Feature `DONE`。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

`docs/harness/features/harness-parallel-scheduling-v1/plan.md`

Required Harness Tasks：

```text
protocol
scheduler-test
```

#### Test Matrix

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

#### RED Expectation

实现前 `scheduler-test` 必须失败，因为共享调度模块和 Harness Task 尚不存在。该失败是缺少
目标能力，而不是 Android 构建、环境或第三方依赖错误。

#### Not Tested In This Version

1. 真实 AI Runtime 的启动、取消和跨进程资源占用。
2. 多机器分布式调度。
3. Android 产品功能行为。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
