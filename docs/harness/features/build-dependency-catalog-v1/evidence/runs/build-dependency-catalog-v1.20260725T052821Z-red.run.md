# Centralized Gradle Dependency Catalog Revision 2 RED Run Report

## Identity

- Feature ID：`build-dependency-catalog-v1`
- Run ID：`20260725T052821Z-red`
- Feature Revision：2
- Source Commit：`8bd224e5e32923e846e48661db3e3ebcbe08ed1b`（工作树包含本 Feature 的测试）
- Feature Spec：`docs/harness/specs/build-dependency-catalog-v1.spec.md`
- Test Plan：`docs/harness/test-plans/build-dependency-catalog-v1.test.md`
- 开始时间：2026-07-25T05:27:45Z
- 完成时间：2026-07-25T05:28:20Z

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
- 测试数量：2，失败 1
- 构建产物：JUnit HTML Report `app/build/reports/tests/testDebugUnitTest/index.html`
- Catalog 与依赖 Alias 相关断言通过；失败仅来自新增的 Android SDK Accessor 断言。

## Failures

1. `buildScriptsUseCatalogAliasesWithoutHardcodedThirdPartyCoordinates` 在第 71 行失败：
   `app/build.gradle.kts` 仍使用原始 `compileSdk = 35`，未通过 Catalog Version Accessor
   获取 SDK 数值。

该失败与 Revision 2 Test Plan 的 SDK 集中管理规则一致。
