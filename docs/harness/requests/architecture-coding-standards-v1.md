# Android Kotlin MVI Coding Standards Product Request

## Human Intent

```text
我发现架构还存在一些问题，比如字符串需要定义在string.xml方便多语言切换，另外常量的
字符串数字的定义需要在单独的常量类中声明，另外帮我找一些比较权威的Andr、kotlin、mvi
编码规范整合到代码架构规范和review规范中
```

## Family Scenario

Liora 将持续增加家庭任务、成长记录、工作记录、工具和知识库页面。多人或多个 Agent
并行扩展功能时，需要一套一致、可审查的 Android/Kotlin/MVI 规范，确保用户文本可本地化、
业务值语义明确、状态流可预测，并避免每个 Feature 采用不同编码习惯。

## MVP Scope

第一版包含：

1. 在项目级 Android Architecture Baseline 中增加资源与本地化规则。
2. 增加魔法字符串、魔法数字、常量、枚举和 Value Object 的选择规则。
3. 整合 Android 官方 Architecture/UDF、Coroutine/Flow 最佳实践和 Kotlin 官方编码约定。
4. 细化 Liora 的 MVI Contract、UI State、Intent、Effect、生命周期和错误处理规则。
5. 建立可逐项执行的 Review Checklist，并将其接入 Review Agent 与 Review Gate。
6. 保存权威来源、项目决策和适用边界，区分官方建议与 Liora 强制规则。

## Non-Goals

第一版不包含：

1. 批量重构现有业务源码、布局或资源。
2. 引入特定 MVI 框架、静态检查插件或格式化工具。
3. 要求所有字面量机械迁移到一个全局 `Constants` 类。
4. 翻译现有文本或交付新的语言包。
5. 修改产品功能、依赖版本或 Gradle Module 边界。

## Success Criteria

1. 用户可见文本、格式化文本、复数和不可翻译文本都有明确资源规则。
2. 常量规则能区分 UI 文本、协议标识、业务阈值、局部实现值、枚举和强类型值。
3. Android、Kotlin、MVI、Flow 与 Coroutine 规则均有官方一手来源或明确的项目决策说明。
4. Review Checklist 能直接判断违规项，并要求问题指向规则 ID 和代码位置。
5. Architecture、Role、Contract 与 Review Checklist 之间没有互相冲突的职责或门禁。
6. `scripts/harness.sh protocol` 通过。

## Assumptions

1. “MVI 权威规范”以 Android 官方 UDF、SSOT、UI State 与 State Holder 指南为基础；
   Android 官方并不存在唯一的独立 MVI 标准。
2. 用户可见文本默认进入 Android Resource；日志、协议字段、数据库字段和内部调试文本
   不因本地化而进入 `strings.xml`。
3. 稳定跨文件常量按最小业务边界放置；禁止建立无职责边界的全局 `Constants` 容器。
4. 官方文档作为依据，Liora 可以在 Architecture Baseline 中把选定建议收紧为项目规则。
