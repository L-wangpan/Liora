# CodeLocator Debug v1 Feature Spec

## Source

```text
docs/harness/requests/codelocator-debug-v1.md
```

## Rules

1. `CL-DEBUG-01`：`codelocator-core:2.0.4` 只能声明为 `debugImplementation`。
2. `CL-BOUNDARY-01`：依赖只能位于 `:app`，Feature 不得直接依赖调试 SDK。
3. `CL-RELEASE-01`：Release Runtime Classpath 不得解析出 CodeLocator。
4. `CL-BUILD-01`：集成后 JVM 测试和 Debug 构建必须通过。

## Android Integration

使用 Maven Central 发布的 AndroidX Core SDK。其 `RestrictionBypass` 传递依赖来自 JitPack，
因此统一依赖管理只允许 JitPack 提供 `com.github.ChickenHook` group，避免扩大仓库解析面。
根据官方文档，基础能力不需要显式初始化。本版本不应用 Lancet 插件，避免在没有
AGP 8.7.3 兼容证据时引入旧式字节码转换链。

## Out Of Scope

1. IDE 插件安装。
2. Lancet 代码定位模块。
3. Release 调试能力。
