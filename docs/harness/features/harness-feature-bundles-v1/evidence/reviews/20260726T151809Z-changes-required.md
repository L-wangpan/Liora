# Harness Feature Bundles v1 Independent Review

## Identity

- Review ID：`20260726T151809Z-changes-required`
- Feature Revision：1
- Reviewed Commit：`80dd3e35208e8cec0805886409876f0c21d91dfb`
- Planning Artifact：`docs/harness/features/harness-feature-bundles-v1/plan.md`
- Run Report：`evidence/runs/20260726T151039Z.md`
- Reviewer：独立 Review Agent（未参与实现）

## Verdict

`CHANGES_REQUIRED`

## Findings

1. P1 / HFB-003：schema v3 Harness Runner/Review Scope 接受整个 Evidence 子目录，可能覆盖
   append-only 历史；限制为单个 Run/Review 文件与单个 Screenshot Run 目录。
2. P2 / HFB-001/002/003：Bundle Manifest/Plan Locator 未拒绝路径链中的 symlink；增加
   canonical containment、逐级 symlink 拒绝和回归测试。
3. P2 / HFB-003/007：Contracts/Roles 仍有 schema v2 旧路径和 Change Spec/Record 表述；
   区分 schema v3 与 legacy Contract。

## Test Gaps

补充宽 Evidence Scope 拒绝测试，以及 Bundle Manifest/Plan symlink 拒绝测试。

## Visual Layout And Screenshot

N/A；本 Feature 不修改 UI。

## Required Transition

退回 `CHANGES_REQUIRED`；修复后进入 `IMPLEMENTED` 并重新执行 Verify 和独立 Review。
