# Centralized Gradle Dependency Catalog Plan

## Intent

此 Plan 由 schema 1 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
在架构上面我希望项目的各种插件，三方的library的引用和版本声明有统一的入口文件，现在太分散。
```

#### Family Scenario

Liora 将持续扩展家庭任务、孩子成长、工作记录、实用工具箱和家庭知识库等模块。
随着 Gradle Module 和第三方能力增加，维护者需要从一个稳定入口查找、升级和审查构建插件及
第三方 Library，避免各模块形成互相不一致的版本声明。

#### MVP Scope

第一版包含：

1. 为项目建立一个统一的 Gradle 版本、Android SDK 与依赖声明入口。
2. 将现有构建插件的版本声明迁移到统一入口。
3. 将现有第三方 Library 的坐标与版本声明迁移到统一入口。
4. 调整现有 Gradle 构建脚本，通过类型安全的别名引用统一入口中的插件和 Library。
5. 将 `compileSdk`、`minSdk` 和 `targetSdk` 收敛到统一入口。
6. 保持迁移前后的应用行为、模块边界和依赖集合不变。

#### Non-Goals

第一版不包含：

1. 为未来功能预先引入新的插件或第三方 Library。
2. 仅为追求最新版本而升级现有依赖。
3. 拆分或新增业务 Gradle Module。
4. 改写产品功能、UI、领域规则或运行时架构。
5. 引入自定义 convention plugin 或独立 build-logic 工程。
6. 迁移 `versionCode`、`versionName` 或 Java 工具链版本。

#### Success Criteria

1. 插件版本、第三方 Library 坐标和第三方 Library 版本均可从单一入口定位。
2. 现有模块构建脚本不再包含可迁移的第三方依赖硬编码版本。
3. `compileSdk`、`minSdk` 和 `targetSdk` 均可从同一入口定位，模块不再硬编码这些数值。
4. Gradle 单元测试任务与 Android 构建任务均通过。
5. 迁移没有增加新的运行时依赖，也没有改变现有产品行为。

#### Assumptions

1. 优先采用 Gradle 原生 Version Catalog，并以 `gradle/libs.versions.toml` 作为统一入口。
2. Gradle 或 Android Gradle Plugin 规定必须保留在其他位置的配置不强行迁移，但需在规格中说明。
3. 现有工作树中的其他 Harness 修改和运行报告属于用户工作，不纳入本 Feature。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `DONE`，当前 Role 为 `workflow-coordinator`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Source

```text
docs/harness/features/build-dependency-catalog-v1/plan.md
```

#### Domain Model

本 Feature 不新增运行时领域模型。构建配置使用以下概念：

1. Version：插件或 Library 的版本值。
2. Plugin Alias：插件 ID 与 Version 的统一别名。
3. Library Alias：Maven 坐标与 Version 的统一别名。
4. Android SDK Version：`compileSdk`、`minSdk` 与 `targetSdk` 的整数配置来源。
5. Project Dependency：Gradle Module 之间的本地依赖，不属于第三方 Catalog 条目。

#### Rules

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

#### Boundary Cases

1. `coreLibraryDesugaring` 继续使用其专用 Configuration，但依赖参数改用 Catalog Alias。
2. `debugImplementation` 继续保持 Debug Variant 范围，不改变为普通 `implementation`。
3. JUnit、AndroidX Test 与 Espresso 等测试依赖同样属于第三方 Library，必须迁移。
4. `com.android.application` 与 `com.android.library` 共用同一 Android Gradle Plugin
   Version key。
5. Kotlin Coroutines Android 与 Test 共用同一 Coroutines Version key。

#### Android Integration

1. 新增 `gradle/libs.versions.toml`。
2. 根 `build.gradle.kts` 使用 `alias(libs.plugins...) apply false`。
3. `app/build.gradle.kts` 与 `feature/family-hub/build.gradle.kts` 使用插件、Library
   Alias 及 Android SDK Version Accessor。
4. 不修改 `settings.gradle.kts`；Gradle 默认自动导入标准位置的 `libs.versions.toml`。
5. 在 `app/src/test` 增加 JVM 结构测试，验证统一入口和脚本中不存在硬编码第三方坐标。

#### Out Of Scope

1. 依赖版本升级或兼容性修复。
2. Java、应用发布版本等其他构建参数的集中管理。
3. Convention Plugin、buildSrc 或独立 build-logic。
4. 业务源码、UI 和模块边界调整。

#### Open Questions

1. 无阻塞问题。

## Architecture And Design

### Migrated Architecture Note

#### Context

根构建脚本声明插件版本，`:app` 和 `:feature:family-hub` 分别以字符串声明第三方
Library。相同依赖及版本在多个模块重复出现，升级和审查需要跨文件搜索。

#### Module Placement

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

#### Decision

1. 使用 Gradle 原生 Version Catalog。
2. 唯一入口为标准路径 `gradle/libs.versions.toml`，依赖 Gradle 自动导入，不在
   `settings.gradle.kts` 重复声明 Catalog。
3. `[versions]` 保存 Android SDK 与共享版本；`[plugins]` 保存插件 ID；`[libraries]`
   保存 Maven 坐标。
4. Alias 采用按生态和 Artifact 可读命名，生成稳定的 Kotlin 类型安全访问器。
5. 不使用 Bundle：当前依赖数量较少，且不同 Configuration（例如 test、androidTest、
   debug、desugaring）不适合被无差别组合。

#### MVI And Data Flow

```text
Intent: 不适用，构建配置变更
State: 不适用
Effect: 不适用
Flow Ownership: 不适用
Coroutine Scope: 不适用
Error Contract: Gradle 配置、解析、编译或测试失败通过非零退出码报告
```

#### Service Contracts

不新增或修改运行时 Service Contract。

#### Consequences

1. 插件和 Library 的坐标及版本可从一个文件定位。
2. 模块脚本只表达“使用什么”，不再持有版本。
3. Catalog Alias 成为构建配置 API；重命名 Alias 需要同步修改使用处。
4. 应用发布版本、Java 工具链与 Gradle Wrapper 仍保留各自专用配置位置。

#### Rejected Alternatives

1. `buildSrc` 常量：增加额外构建逻辑和编译成本，且 Gradle 已原生提供 Version Catalog。
2. 根脚本 `extra` 属性：缺少类型安全访问器，维护体验较差。
3. Convention Plugin：当前仅两个 Module，超出本次最小迁移范围。

#### Baseline Exceptions

无。此次变更只影响构建配置，不改变 Android Architecture Layer 依赖方向。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

```text
docs/harness/features/build-dependency-catalog-v1/plan.md
```

Required Test Classes：

```text
com.lwangpan.liora.build.DependencyCatalogStructureTest
```

#### Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `CATALOG-TEST-001` | `BUILD-CATALOG-001`, `002`, `003` | 标准 Catalog 文件存在，包含全部现有插件和第三方 Library Alias | JVM |
| `CATALOG-TEST-002` | `BUILD-CATALOG-004` | AGP 与 Coroutines 的相关条目分别复用共享 Version key | JVM |
| `CATALOG-TEST-003` | `BUILD-CATALOG-005` | Catalog 中的插件 ID、Library 坐标和版本与迁移前清单一致 | JVM |
| `CATALOG-TEST-004` | `BUILD-CATALOG-006`, `007`, `008` | 根与模块脚本使用 Alias 和 SDK Version Accessor，且没有遗留第三方坐标、插件版本或 SDK 数值 | JVM |
| `CATALOG-TEST-005` | `BUILD-CATALOG-005` | Harness 单元测试通过 | Gradle / JVM |
| `CATALOG-TEST-006` | `BUILD-CATALOG-005` | Android 构建通过 | Gradle / Android Build |

#### Red Expectation

迁移前运行 `DependencyCatalogStructureTest` 应失败，原因是
`gradle/libs.versions.toml` 尚不存在。该失败证明测试能够检测当前“依赖声明未统一”的状态，
而不是编译或环境错误。

#### Not Tested In This Version

1. 不运行设备测试：迁移不改变运行时产品行为，JVM 结构测试和 Android 构建足以覆盖风险。
2. 不测试依赖升级兼容性：版本升级不在本 Feature 范围。
3. 不测试未来 Module：仅覆盖当前根工程、`:app` 与 `:feature:family-hub`。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `DONE`、Revision `2`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
