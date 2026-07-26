# Agent Invocation

将下面的提示词交给任意 AI 编码 Agent：

```text
阅读 HARNESS.md，并定位 docs/harness/features/<feature>/manifest.json；历史 Feature
可能仍使用 docs/harness/features/<feature>.json。
只扮演功能清单中 currentRole 指定的角色。
读取被引用的输入，遵守该角色允许写入的文件范围，并满足退出契约。
不要自行推进工作流状态。
完成后报告：修改的产物、验证证据、假设和阻塞项。
```
