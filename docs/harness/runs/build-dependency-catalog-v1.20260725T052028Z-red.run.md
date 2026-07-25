# Centralized Gradle Dependency Catalog RED Run Report

## Identity

- Feature ID：`build-dependency-catalog-v1`
- Run ID：`20260725T052028Z-red`
- Feature Revision：1
- Source Commit：`8bd224e5e32923e846e48661db3e3ebcbe08ed1b`（工作树包含本 Feature 的测试）
- Feature Spec：`docs/harness/specs/build-dependency-catalog-v1.spec.md`
- Test Plan：`docs/harness/test-plans/build-dependency-catalog-v1.test.md`
- 开始时间：2026-07-25T05:20:17Z
- 完成时间：2026-07-25T05:20:21Z

## Gate

- Gate：RED
- Status：PASSED

## Commands

```bash
JAVA_HOME='/Applications/Android Studio.app/Contents/jbr/Contents/Home' \
  ./gradlew :app:testDebugUnitTest \
  --tests com.lwangpan.liora.build.DependencyCatalogStructureTest
```

## Evidence

- 退出码：1（预期失败）
- 实际执行的测试类：`com.lwangpan.liora.build.DependencyCatalogStructureTest`
- 测试数量：2，失败 2
- 构建产物：JUnit HTML Report `app/build/reports/tests/testDebugUnitTest/index.html`
- 编译与测试任务成功启动；失败来自结构断言，而非编译、依赖解析或环境错误。

## Failures

1. `catalogDeclaresTheExistingPluginsAndLibraries` 在第 19 行失败：标准 Version Catalog
   文件尚不存在。
2. `buildScriptsUseCatalogAliasesWithoutHardcodedThirdPartyCoordinates` 在第 62 行失败：
   根构建脚本尚未使用插件 Alias，模块脚本仍包含硬编码第三方坐标。

以上失败与 Test Plan 的 RED Expectation 一致。
