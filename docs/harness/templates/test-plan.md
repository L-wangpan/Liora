# <Feature> Test Plan

> Legacy schema v1/v2 only. 新 Feature 使用 `templates/feature-plan.md`。

## Source

```text
docs/harness/specs/<feature>.spec.md
```

Required Test Classes：

```text
<fully.qualified.TestClass>
```

## Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `<TEST-ID>` | `<RULE-ID>` | | JVM / 设备测试 |

## Screenshot Verification

- UI Change：`true / false`
- Screenshot Plan：`docs/harness/screenshot-plans/<feature>.json / N/A（说明原因）`
- Required Coverage：`compact`、`large-font`；按 Feature 增加长文本、RTL、深色模式、
  横竖屏和系统栏场景。
- Capture Method：设备测试 / UIAutomator / ADB + 可复现导航步骤。
- Automatic Checks：`withinViewport` / `aligned` / `noOverlap`。
- Evidence Binding：每次 Run 使用唯一 `screenshotRunId` 和 `evidence.json` 绑定 Integration
  Commit；不同 Scenario 不复用 PNG/XML。

## Not Tested In This Version

1.
