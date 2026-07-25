# CodeLocator Debug v1 Product Request

## Human Intent

```text
在 Liora 项目中集成 bytedance/CodeLocator。
```

## Developer Scenario

开发者运行 Debug App 后，可以通过 Android Studio 的 CodeLocator 插件查看 Activity、
View 层级、文件和运行时信息，同时 Release 产物不携带调试 SDK。

## MVP Scope

1. 在 App 装配层接入 CodeLocator AndroidX Core SDK。
2. 依赖仅进入 Debug 变体。
3. 验证 Debug 构建成功且 Release Runtime Classpath 不包含 CodeLocator。

## Non-Goals

1. 不自动安装 Android Studio IDE 插件。
2. 不集成依赖 Lancet 的代码跳转和字节码插桩能力。
3. 不在业务 Feature 中引用 CodeLocator API。

## Success Criteria

1. Debug Runtime Classpath 包含 `codelocator-core:2.0.4`。
2. Release Runtime Classpath 不包含任何 CodeLocator 组件。
3. 单元测试和 Debug 构建通过。

## Assumptions

1. 开发者在 Android Studio 插件市场单独安装 CodeLocator IDE 插件。
2. 官方 Core SDK 的自动初始化足以提供基础能力。
