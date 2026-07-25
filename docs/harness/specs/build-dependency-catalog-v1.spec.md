# Centralized Gradle Dependency Catalog Feature Spec

## Source

```text
docs/harness/requests/build-dependency-catalog-v1.md
```

## Domain Model

本 Feature 不新增运行时领域模型。构建配置使用以下概念：

1. Version：插件或 Library 的版本值。
2. Plugin Alias：插件 ID 与 Version 的统一别名。
3. Library Alias：Maven 坐标与 Version 的统一别名。
4. Android SDK Version：`compileSdk`、`minSdk` 与 `targetSdk` 的整数配置来源。
5. Project Dependency：Gradle Module 之间的本地依赖，不属于第三方 Catalog 条目。

## Rules

1. `BUILD-CATALOG-001`：项目必须使用 `gradle/libs.versions.toml` 作为构建插件、Android
   SDK 与第三方 Library 声明的统一入口。
2. `BUILD-CATALOG-002`：`com.android.application`、`com.android.library` 和
   `org.jetbrains.kotlin.android` 的版本只在 Version Catalog 中声明。
3. `BUILD-CATALOG-003`：现有第三方 Library 的 Maven 坐标与版本只在 Version Catalog
   中声明；模块构建脚本使用类型安全别名引用。
4. `BUILD-CATALOG-004`：共享同一版本的相关 Library 应引用同一个 Version key，避免
   版本漂移。
5. `BUILD-CATALOG-005`：迁移不得新增、删除或升级现有插件及第三方 Library。
6. `BUILD-CATALOG-006`：`compileSdk`、`minSdk` 和 `targetSdk` 必须在 Version Catalog
   中统一声明，模块通过类型安全 Version Accessor 获取整数值。
7. `BUILD-CATALOG-007`：根构建脚本和模块构建脚本不得继续包含可迁移的插件版本或
   第三方 Maven 坐标字符串。
8. `BUILD-CATALOG-008`：本地 `project(...)` 依赖、应用发布版本、Java 工具链版本与
   Gradle Wrapper 版本保持原位置与原值。

## Boundary Cases

1. `coreLibraryDesugaring` 继续使用其专用 Configuration，但依赖参数改用 Catalog Alias。
2. `debugImplementation` 继续保持 Debug Variant 范围，不改变为普通 `implementation`。
3. JUnit、AndroidX Test 与 Espresso 等测试依赖同样属于第三方 Library，必须迁移。
4. `com.android.application` 与 `com.android.library` 共用同一 Android Gradle Plugin
   Version key。
5. Kotlin Coroutines Android 与 Test 共用同一 Coroutines Version key。

## Android Integration

1. 新增 `gradle/libs.versions.toml`。
2. 根 `build.gradle.kts` 使用 `alias(libs.plugins...) apply false`。
3. `app/build.gradle.kts` 与 `feature/family-hub/build.gradle.kts` 使用插件、Library
   Alias 及 Android SDK Version Accessor。
4. 不修改 `settings.gradle.kts`；Gradle 默认自动导入标准位置的 `libs.versions.toml`。
5. 在 `app/src/test` 增加 JVM 结构测试，验证统一入口和脚本中不存在硬编码第三方坐标。

## Out Of Scope

1. 依赖版本升级或兼容性修复。
2. Java、应用发布版本等其他构建参数的集中管理。
3. Convention Plugin、buildSrc 或独立 build-logic。
4. 业务源码、UI 和模块边界调整。

## Open Questions

1. 无阻塞问题。
