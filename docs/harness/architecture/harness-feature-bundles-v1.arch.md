# Harness Feature Bundles v1 Architecture Note

## Context

当前 FULL Feature 的控制面、四份规划文档和证据分散在多个全局目录。文件拆分保留了角色
边界，但增加查找成本，也诱发“每个 Agent 留一份文件”。v3 Profile 已证明单一 Change
Spec 足以承载中低风险规划。

## Decision

新增 schema v3 Bundle，不迁移历史：

```text
docs/harness/features/<feature-id>/
  manifest.json
  plan.md
  screenshot-plan.json            # UI only
  evidence/
    runs/<run-id>.md
    reviews/<review-id>.md
    screenshots/<run-id>/
      evidence.json
      <scenario>.png
      <scenario>.xml
```

Manifest 保持 JSON 单独存在，避免频繁状态变更污染 Plan。Plan 是唯一规划事实源。Run、Review
和 Screenshot Evidence 保持独立、append-only，避免成功结果覆盖失败事实，也保持 Reviewer
独立来源。

## Planning Fan-in

Product、Architecture、Test Worker 可以并行返回结构化 Task Output。`plan-integrator` 在依赖
全部终止后写唯一 `plan.md`。若采用串行规划，同一 Role 也可以按章节完善 Plan，但每次
写入必须有明确依赖，不能无序并发修改同一文件。

## Compatibility

Manifest Locator 先检查旧 `<id>.json`，再检查 `<id>/manifest.json`；同时存在时视为歧义并
失败。目录批量校验同时扫描两种路径并检测重复 ID。schema v1/v2 继续使用原 Artifact 和
Evidence 路径。

## Consequences

1. 新 FULL Feature 从四份规划文档降为一份 Plan。
2. 常规 FAST/LIGHTWEIGHT/FULL 非 UI Feature 稳态约为 3/4/5 个文件。
3. 需要修改 Scheduler、Harness Shell、Screenshot Validator、Role Catalog 和模板。
4. 历史目录数量不会立即下降；减少的是未来增长速度。

## Rejected Alternatives

1. 单一 Markdown 包含 Manifest：机器状态与人类规格耦合，角色写冲突频繁。
2. 把 Run/Review 合入 Plan：破坏 append-only、Commit 绑定和独立审查来源。
3. 批量迁移历史：风险高且对减少未来文件增长没有必要。

## Baseline Exceptions

无 Android Architecture 例外；此变更只影响 Harness 治理。
