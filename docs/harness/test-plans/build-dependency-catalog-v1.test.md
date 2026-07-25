# Centralized Gradle Dependency Catalog Test Plan

## Source

```text
docs/harness/specs/build-dependency-catalog-v1.spec.md
```

Required Test Classes：

```text
com.lwangpan.liora.build.DependencyCatalogStructureTest
```

## Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `CATALOG-TEST-001` | `BUILD-CATALOG-001`, `002`, `003` | 标准 Catalog 文件存在，包含全部现有插件和第三方 Library Alias | JVM |
| `CATALOG-TEST-002` | `BUILD-CATALOG-004` | AGP 与 Coroutines 的相关条目分别复用共享 Version key | JVM |
| `CATALOG-TEST-003` | `BUILD-CATALOG-005` | Catalog 中的插件 ID、Library 坐标和版本与迁移前清单一致 | JVM |
| `CATALOG-TEST-004` | `BUILD-CATALOG-006`, `007`, `008` | 根与模块脚本使用 Alias 和 SDK Version Accessor，且没有遗留第三方坐标、插件版本或 SDK 数值 | JVM |
| `CATALOG-TEST-005` | `BUILD-CATALOG-005` | Harness 单元测试通过 | Gradle / JVM |
| `CATALOG-TEST-006` | `BUILD-CATALOG-005` | Android 构建通过 | Gradle / Android Build |

## Red Expectation

迁移前运行 `DependencyCatalogStructureTest` 应失败，原因是
`gradle/libs.versions.toml` 尚不存在。该失败证明测试能够检测当前“依赖声明未统一”的状态，
而不是编译或环境错误。

## Not Tested In This Version

1. 不运行设备测试：迁移不改变运行时产品行为，JVM 结构测试和 Android 构建足以覆盖风险。
2. 不测试依赖升级兼容性：版本升级不在本 Feature 范围。
3. 不测试未来 Module：仅覆盖当前根工程、`:app` 与 `:feature:family-hub`。
