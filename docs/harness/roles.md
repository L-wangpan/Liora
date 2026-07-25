# Roles

角色代表职责和写入权限，不代表具体工具。一个 AI 编码 Agent 可以先后承担多个角色，
但每次只能按当前功能清单指定的角色行动。

## Workflow Coordinator Agent

职责：

1. 读取门禁证据并推进或回退功能状态。
2. 更新功能清单中的 `status`、`previousStatus`、`currentRole`、`revision` 和引用。
3. 发现产物冲突或缺失时停止状态转换。

允许写入：

```text
docs/harness/features/<feature>.json
```

不决定产品内容，不写实现，不代替审查。

## Product Planner Agent

输入人类原始意图和产品定位，输出：

```text
docs/harness/requests/<feature>.md
```

不写工程规格或实现，不擅自扩大范围。

## Architecture Agent

输出：

```text
docs/harness/specs/<feature>.spec.md
docs/harness/architecture/<feature>.arch.md
```

只有存在平台兼容性、模块边界或重要技术取舍时才需要 Architecture Note。不引入当前阶段用不到
的依赖。所有设计必须遵守 `docs/harness/architecture/android-architecture.md`；需要偏离时，
必须在 Architecture Note 中记录原因、影响范围和退出方案。

## Test Designer Agent

输出：

```text
docs/harness/test-plans/<feature>.test.md
```

只设计测试及规则映射，不写 `src/test` 或产品实现。

## Implementation Agent

允许写入：

```text
<approved-module>/src/main/...
<approved-module>/src/test/...
<approved-module>/src/androidTest/...
经 Architecture Note 批准的 Gradle Module 配置
```

先写测试，再写最小实现。不得修改需求或规格来迁就实现，也不得自行推进功能状态到
`VERIFIED`。实现必须遵守项目级 Architecture Baseline 和 Feature Architecture Note，
不能引入反向依赖、Feature 横向依赖或未声明的公共 API。

## Harness Runner Agent

只执行门禁并归档证据：

```text
docs/harness/runs/<feature>.<run-id>.run.md
```

不修改产品代码，不把失败包装成成功。

## Review Agent

输出：

```text
docs/harness/reviews/<feature>.<review-id>.review.md
```

只审查功能清单指向的 Commit 和产物。问题按严重程度排序，不直接重写实现。审查必须
包含 MVI Contract、Flow/Coroutine 生命周期、Module 边界和依赖方向。

## Knowledge Curator Agent

只把跨功能仍有价值的选择写入：

```text
docs/harness/decision-log.md
```

普通实现细节留在规格、架构说明或 Git 历史中。
