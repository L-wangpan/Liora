# Android Kotlin MVI Coding Standards RED Run Report

## Identity

- Feature ID：`architecture-coding-standards-v1`
- Run ID：`20260725T053723Z-red`
- Feature Revision：1
- Source Commit：`8bd224e5e32923e846e48661db3e3ebcbe08ed1b`（工作树包含 Feature 产物）
- Feature Spec：`docs/harness/specs/architecture-coding-standards-v1.spec.md`
- Test Plan：`docs/harness/test-plans/architecture-coding-standards-v1.test.md`
- 开始时间：2026-07-25T05:37:20Z
- 完成时间：2026-07-25T05:37:23Z

## Gate

- Gate：RED
- Status：PASSED

## Commands

```bash
test -f docs/harness/review-checklist.md &&
rg -q 'RES-001' docs/harness/architecture/android-architecture.md &&
rg -q 'CONST-001' docs/harness/architecture/android-architecture.md &&
rg -q 'KOTLIN-001' docs/harness/architecture/android-architecture.md
```

## Evidence

- 退出码：1（预期失败）
- 实际执行的测试类：无，文档结构检查
- 测试数量：1 个组合结构检查，失败 1
- 构建产物：无

## Failures

`docs/harness/review-checklist.md` 尚不存在，因此组合检查在第一项失败。该结果与 Test Plan
的 RED Expectation 一致，不是编译或环境错误。
