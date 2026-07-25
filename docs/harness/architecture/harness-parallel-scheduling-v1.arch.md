# Harness Parallel Scheduling v1 Architecture Note

## Context

现有 Harness 是严格串行状态机，并要求每个 Agent 创建文件，导致调查类任务被串行化且
产生大量低价值文件。并行能力必须保留 Human Approval Gate、Role 权限和独立 Review，
也不能把 Harness 绑定到某一种 Agent Runtime。

## Decision

1. Feature Gate 状态机与 Task Execution DAG 分层：Manifest `status` 仍表示 Feature Gate，
   `execution.tasks[*].status` 只表示局部 Task 状态。
2. 使用 `scripts/harness_scheduler.py` 作为无副作用的校验和规划内核，
   `scripts/harness.sh` 仅提供 `protocol`、`schedule` 和测试入口。
3. 调度器不启动 Agent、不写 Manifest。Root Workflow Coordinator 根据输出 Wave 分派工作，
   并独占控制面的状态写入。
4. v2 Schema 显式启用新能力；v1 不迁移并继续执行原有 FULL 串行语义。
5. Scope 冲突采用保守的 exact path / trailing `/**` 前缀模型，避免任意 Glob 的歧义。
6. READY 状态不持久化，避免 Manifest 中缓存状态过期。

## Role And Bootstrap Authorization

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

## Data Flow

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

## Compatibility

- Python 3 标准库实现，无新增第三方依赖。
- `schemaVersion: 1` 缺少新字段时保持旧语义。
- `schemaVersion: 2` 可不声明 execution，此时按所选 Profile 的串行 Gate 工作流执行。
- 本版不删除或重写历史 Run/Review 文件，只改变未来证据规则。

## Consequences

- Harness 可以在独立 Scope 上并行，同时在控制面保持单写者。
- Task 状态仍需由 Coordinator 根据实际 Agent 结果更新；CLI 不承担 Runtime 编排。
- 保守 Scope 可能拒绝本可并行的宽目录任务，调用方应缩窄 Scope 或增加依赖。

## Rejected Alternatives

1. 在 Bash 中继续嵌入调度逻辑：难以单元测试且 protocol/schedule 容易漂移。
2. 调度器直接启动 Agent：绑定 Runtime，并越过 Root Coordinator 的授权控制。
3. 任意 Glob Scope：难以稳定证明互斥关系。
4. 为每个 Agent 创建 Markdown：持久文件数量与 Agent 数线性增长。

## Baseline Exceptions

本 Feature 不修改 Android 产品实现，Android Baseline 不适用。上述 bootstrap 权限是唯一例外，
退出条件为本 Feature `DONE`。

