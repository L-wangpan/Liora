# Centralized Gradle Dependency Catalog Product Request

## Human Intent

```text
在架构上面我希望项目的各种插件，三方的library的引用和版本声明有统一的入口文件，现在太分散。
```

## Family Scenario

Liora 将持续扩展家庭任务、孩子成长、工作记录、实用工具箱和家庭知识库等模块。
随着 Gradle Module 和第三方能力增加，维护者需要从一个稳定入口查找、升级和审查构建插件及
第三方 Library，避免各模块形成互相不一致的版本声明。

## MVP Scope

第一版包含：

1. 为项目建立一个统一的 Gradle 版本、Android SDK 与依赖声明入口。
2. 将现有构建插件的版本声明迁移到统一入口。
3. 将现有第三方 Library 的坐标与版本声明迁移到统一入口。
4. 调整现有 Gradle 构建脚本，通过类型安全的别名引用统一入口中的插件和 Library。
5. 将 `compileSdk`、`minSdk` 和 `targetSdk` 收敛到统一入口。
6. 保持迁移前后的应用行为、模块边界和依赖集合不变。

## Non-Goals

第一版不包含：

1. 为未来功能预先引入新的插件或第三方 Library。
2. 仅为追求最新版本而升级现有依赖。
3. 拆分或新增业务 Gradle Module。
4. 改写产品功能、UI、领域规则或运行时架构。
5. 引入自定义 convention plugin 或独立 build-logic 工程。
6. 迁移 `versionCode`、`versionName` 或 Java 工具链版本。

## Success Criteria

1. 插件版本、第三方 Library 坐标和第三方 Library 版本均可从单一入口定位。
2. 现有模块构建脚本不再包含可迁移的第三方依赖硬编码版本。
3. `compileSdk`、`minSdk` 和 `targetSdk` 均可从同一入口定位，模块不再硬编码这些数值。
4. Gradle 单元测试任务与 Android 构建任务均通过。
5. 迁移没有增加新的运行时依赖，也没有改变现有产品行为。

## Assumptions

1. 优先采用 Gradle 原生 Version Catalog，并以 `gradle/libs.versions.toml` 作为统一入口。
2. Gradle 或 Android Gradle Plugin 规定必须保留在其他位置的配置不强行迁移，但需在规格中说明。
3. 现有工作树中的其他 Harness 修改和运行报告属于用户工作，不纳入本 Feature。
