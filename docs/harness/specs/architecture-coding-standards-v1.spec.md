# Android Kotlin MVI Coding Standards Feature Spec

## Source

```text
docs/harness/requests/architecture-coding-standards-v1.md
```

## Domain Model

1. Official Guidance：Android Developers 或 Kotlin 官方公开的一手建议。
2. Liora Required Rule：Liora 将官方建议或项目决策收紧为必须遵守的规则。
3. Liora Recommendation：默认遵守，但可在 Feature Architecture Note 中说明理由后偏离。
4. Review Check：与稳定 Rule ID 映射的可验证审查项。
5. User-facing Text：用户在 UI、通知、无障碍描述或错误提示中可感知的文本。
6. Semantic Constant：具有跨语句或跨文件稳定业务含义的字符串、数值或时长。

## Rules

1. `STD-SOURCE-001`：规范引用必须优先采用 Android Developers、Kotlin 官方文档等一手
   来源，并区分官方建议与 Liora 项目决策。
2. `STD-RES-001`：用户可见文本必须使用 Android String Resource；默认资源必须完整。
3. `STD-RES-002`：格式化、复数、不可翻译文本、翻译上下文和 Resource 命名必须有明确规则。
4. `STD-CONST-001`：禁止无语义的魔法字符串和魔法数字；稳定值必须按最小职责边界命名。
5. `STD-CONST-002`：禁止全局无边界 `Constants` 类；应根据语义选择局部常量、领域对象、
   `enum class`、`sealed interface`、`value class`、配置或 Android Resource。
6. `STD-KOTLIN-001`：Kotlin 源码遵守官方 Coding Conventions，包括命名、文件组织、
   可见性、不可变性和常量命名。
7. `STD-MVI-001`：Liora MVI 必须建立在 UDF、SSOT、不可变 UI State 和明确事件入口上。
8. `STD-MVI-002`：State、Intent、Effect、Reducer 和 ViewModel 的职责与禁止事项必须可审查。
9. `STD-FLOW-001`：Flow 收集、StateFlow 暴露、错误、取消、共享和生命周期必须明确。
10. `STD-COROUTINE-001`：Coroutine 遵守结构化并发、Dispatcher 注入、主线程安全和可测试性。
11. `STD-REVIEW-001`：Review Checklist 必须覆盖上述规则，并要求 finding 指向 Rule ID 与代码位置。
12. `STD-GOV-001`：规范例外必须进入 Feature Architecture Note，说明理由、范围、风险和退出方案。

## Boundary Cases

1. 日志、埋点事件名、协议字段、数据库列名和内部调试文本不是用户可见文本，不放入
   `strings.xml`；它们仍受常量和敏感信息规则约束。
2. 格式参数使用 String Resource placeholder；数量变化使用 `plurals`，不能拼接句子模拟翻译。
3. 品牌名、协议 Token 等不可翻译文本使用 `translatable="false"` 或语义常量，按使用层选择。
4. `0`、`1`、`-1` 等只在语义完全清晰且局部时允许直接使用；重试次数、超时、分页大小、
   状态码等必须命名或强类型化。
5. 单文件私有常量优先放在使用点附近；只有同一业务边界多处复用时才建立命名对象。
6. 一次性 UI 事件不能用来绕开持久 State；导航或短暂消息必须声明丢失、重放和订阅语义。
7. 官方 Architecture 文档中的推荐项不是自动成为项目强制项；只有写入 Baseline 并标为
   Required 的规则才作为阻塞审查依据。

## Android Integration

1. 更新 `docs/harness/architecture/android-architecture.md`。
2. 新增 `docs/harness/review-checklist.md`。
3. Review Agent 和 Implementation Agent 使用同一 Checklist，避免实现与审查标准漂移。
4. 本 Feature 不修改 `src/`、`res/`、Gradle 配置或产品行为。

## Out Of Scope

1. 批量修复现有代码违规。
2. 引入 ktlint、detekt、Android Lint 自定义规则或 MVI Framework。
3. 提供翻译内容。
4. 改变当前 Feature 状态或业务契约。

## Open Questions

1. `scripts/harness.sh protocol` 是否已实现由验证阶段确认；若命令缺失，记录为现有 Harness
   阻塞，不在本 Feature 中静默扩展脚本范围。
