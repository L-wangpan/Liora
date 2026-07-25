# Centralized Gradle Dependency Catalog Architecture Note

## Context

根构建脚本声明插件版本，`:app` 和 `:feature:family-hub` 分别以字符串声明第三方
Library。相同依赖及版本在多个模块重复出现，升级和审查需要跨文件搜索。

## Module Placement

```text
Layer: Build Configuration（不属于运行时 Layer）
Module: Root、:app、:feature:family-hub
Responsibility: 集中声明插件、Android SDK 和第三方 Library，并由各模块按需引用
Public API: Gradle Version Catalog 生成的 libs 类型安全访问器
Allowed Dependencies: 现有插件、现有 Maven Library、现有 Project Dependency
Forbidden Dependencies: 新增或升级依赖、业务 Module 反向依赖、Catalog 对产品源码的泄漏
Owner: Project build configuration
Test Strategy: JVM 结构测试、Harness unit、Harness build
```

## Decision

1. 使用 Gradle 原生 Version Catalog。
2. 唯一入口为标准路径 `gradle/libs.versions.toml`，依赖 Gradle 自动导入，不在
   `settings.gradle.kts` 重复声明 Catalog。
3. `[versions]` 保存 Android SDK 与共享版本；`[plugins]` 保存插件 ID；`[libraries]`
   保存 Maven 坐标。
4. Alias 采用按生态和 Artifact 可读命名，生成稳定的 Kotlin 类型安全访问器。
5. 不使用 Bundle：当前依赖数量较少，且不同 Configuration（例如 test、androidTest、
   debug、desugaring）不适合被无差别组合。

## MVI And Data Flow

```text
Intent: 不适用，构建配置变更
State: 不适用
Effect: 不适用
Flow Ownership: 不适用
Coroutine Scope: 不适用
Error Contract: Gradle 配置、解析、编译或测试失败通过非零退出码报告
```

## Service Contracts

不新增或修改运行时 Service Contract。

## Consequences

1. 插件和 Library 的坐标及版本可从一个文件定位。
2. 模块脚本只表达“使用什么”，不再持有版本。
3. Catalog Alias 成为构建配置 API；重命名 Alias 需要同步修改使用处。
4. 应用发布版本、Java 工具链与 Gradle Wrapper 仍保留各自专用配置位置。

## Rejected Alternatives

1. `buildSrc` 常量：增加额外构建逻辑和编译成本，且 Gradle 已原生提供 Version Catalog。
2. 根脚本 `extra` 属性：缺少类型安全访问器，维护体验较差。
3. Convention Plugin：当前仅两个 Module，超出本次最小迁移范围。

## Baseline Exceptions

无。此次变更只影响构建配置，不改变 Android Architecture Layer 依赖方向。
