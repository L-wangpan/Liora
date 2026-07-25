# Workflow

Liora Harness 是一个 Agent 中立的状态机。角色可以由不同 AI 编码 Agent、人类或
脚本承担，但状态转换和交接规则保持不变。

## State Machine

```text
INTENT
  -> REQUEST_READY
  -> SPEC_READY
  -> TEST_READY
  -> RED_CONFIRMED
  -> IMPLEMENTED
  -> VERIFIED
  -> APPROVED
  -> DONE
```

失败与返工：

```text
RED_CONFIRMED -- 测试意外通过 ------> TEST_READY
IMPLEMENTED   -- 验证失败 ----------> IMPLEMENTED
VERIFIED      -- 审查发现代码问题 ---> CHANGES_REQUIRED
CHANGES_REQUIRED -- 修复实现 -------> IMPLEMENTED
CHANGES_REQUIRED -- 需求存在问题 ---> SPEC_READY
任意状态      -- 外部阻塞 ----------> BLOCKED
BLOCKED       -- 阻塞解除 ----------> previousStatus
```

## Transition Rules

1. `docs/harness/features/<feature>.json` 是唯一状态源。
2. 只有 Workflow Coordinator Agent 可以修改 `status`、`currentRole` 和产物引用。
3. Workflow Coordinator Agent 只能在当前 Role 满足退出 Gate 后推进状态。
4. 内容 Agent 不得自行把自己的工作标记为通过。
5. 需求或规格变化会使所有下游产物失效；协调 Agent 必须回退状态并增加
   `revision`。
6. 每次验证和审查必须绑定功能版本与 Git Commit。

## Stages

### Request

Product Planner Agent 把 Human Intent 整理为 Product Request。输出需要明确场景、范围、非目标、
假设和成功标准。

### Specification

Architecture Agent 生成 Feature Spec。涉及模块边界、平台兼容性或重要技术选择时，
同时生成 Architecture Note。

### Test Design

Test Designer Agent 只产出 Test Plan，不写测试代码。规则和测试必须使用稳定 ID
建立映射。

### Test First

Implementation Agent 根据 Test Plan 编写测试。Harness Runner Agent 执行定向测试并
记录预期失败证据，Workflow Coordinator Agent 才能推进到 `RED_CONFIRMED`。

### Implementation

Implementation Agent 编写满足 Feature Spec 的最小实现。完成后必须形成 Git Commit，作为后续运行和
审查的不可变输入。

### Verification

Harness Runner Agent 执行：

```bash
scripts/harness.sh verify <feature>
```

成功后写 Run Report，记录 Commit、Feature Revision、命令、退出码和测试证据。

### Review

Review Agent 读取 Feature Manifest 引用的 Feature Spec、Test Plan、Run Report 及对应 Commit Diff，输出
`APPROVED` 或 `CHANGES_REQUIRED`，但不直接修改实现。

### Completion

Knowledge Curator Agent 记录真正具有长期价值的决策。Workflow Coordinator Agent
检查所有 Gate 后把 Feature 推进到 `DONE`。
