# Artifacts

所有 Agent 交接都通过仓库文件和 Git Commit 完成。功能清单是控制面，Markdown
文件是人类可读的内容面，Harness 命令和运行报告是执行证据。

## Directory Layout

```text
HARNESS.md
docs/harness/
  architecture/android-architecture.md
  architecture/<feature>.arch.md
  features/<feature>.json
  requests/<feature>.md
  specs/<feature>.spec.md
  test-plans/<feature>.test.md
  runs/<feature>.<run-id>.run.md
  reviews/<feature>.<review-id>.review.md
  templates/
  decision-log.md
```

## Feature Manifest

Feature Manifest 必须包含：

1. `schemaVersion`
2. `featureId`
3. `revision`
4. `status`、`previousStatus` 和 `currentRole`
5. 当前产物路径
6. `baseCommit` 和 `implementationCommit`
7. 必要 Harness 任务和测试类

Feature Manifest 不保存长篇需求或审查内容。

## Identity And Versioning

Feature ID 使用：

```text
<domain>-<feature>-v<n>
```

需求语义变化时增加功能版本。当前版本内部产物变化时增加 `revision`。运行和审查使用
不可复用的 ID，例如：

```text
family-task-v1.20260725T103000.run.md
family-task-v1.20260725T110000.review.md
```

## Artifact Rules

1. 上游产物路径保持稳定，修改后增加功能清单版本。
2. 运行报告和审查报告不覆盖，只新增。
3. 所有验证与审查绑定功能版本和 Git Commit。
4. 失败结果也必须归档。
5. 只有跨功能的重要技术选择进入决策日志。
6. 特定 Agent 的入口文件只能指向 `HARNESS.md`，不得复制协议。
7. Android Feature 和 Module 必须遵守项目级 `architecture/android-architecture.md`。
