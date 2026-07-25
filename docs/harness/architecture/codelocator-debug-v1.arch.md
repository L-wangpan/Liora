# CodeLocator Debug v1 Architecture Note

## Decision

1. CodeLocator 是开发期 Foundation Tool，只允许由 App Composition Root 装配。
2. 使用 `debugImplementation` 保证依赖不传播到 Release。
3. 业务 Feature 不感知 CodeLocator，不改变 MVI、Repository 或 Service Contract。
4. 暂不集成 Lancet；如果未来需要代码跳转能力，必须单独验证 AGP 兼容性并建立新 Feature。

## Consequences

Debug 构建会增加少量体积和依赖解析时间，但 Release 构建与业务模块依赖图保持不变。

## Baseline Exceptions

无。
