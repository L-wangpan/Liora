# Harness Control Plane Closure v1 Revision 2 Scope RED Run Report

## Identity

- Feature ID：`harness-control-plane-closure-v1`
- Run ID：`20260727T-control-scope-red`
- Feature Revision：2
- Source Commit：`03cef7c7ee14ceadc63bb159a3c5c4efe8b9051a`
- Workflow Profile：`FULL`
- Planning Artifact：`docs/harness/features/harness-control-plane-closure-v1/plan.md`

## Gate

- Gate：RED
- Status：PASSED
- Meaning：预期的 Manifest scope 缺口已被聚焦回归准确触发。

## Command

```bash
python3 -m unittest scripts.tests.test_harness_control.RepositoryMigrationTest.test_control_plane_feature_scope_covers_current_repository_diff
```

## Evidence

- 退出码：1
- Required Test Classes：无。
- 预期行为缺口：Revision 2 Manifest 的 `control.writeScopes` 未覆盖已经属于当前完整实现 Diff
  的 `scripts/screenshot_validator.py`。
- 精确错误：`scripts.harness_control.ControlError: 'scripts/screenshot_validator.py' is outside control.writeScopes`

```text
E
======================================================================
ERROR: test_control_plane_feature_scope_covers_current_repository_diff (scripts.tests.test_harness_control.RepositoryMigrationTest)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/wangpan602/code/Liora/.worktrees/harness-control-plane-execution/scripts/tests/test_harness_control.py", line 672, in test_control_plane_feature_scope_covers_current_repository_diff
    harness_control.validate_feature_diff(manifest, self.repo_root)
  File "/Users/wangpan602/code/Liora/.worktrees/harness-control-plane-execution/scripts/harness_control.py", line 518, in validate_feature_diff
    _require_paths_in_scopes(
  File "/Users/wangpan602/code/Liora/.worktrees/harness-control-plane-execution/scripts/harness_control.py", line 506, in _require_paths_in_scopes
    raise ControlError(f"{path!r} is {outside_label}")
scripts.harness_control.ControlError: 'scripts/screenshot_validator.py' is outside control.writeScopes

----------------------------------------------------------------------
Ran 1 test in 0.069s

FAILED (errors=1)
```

## Screenshot Evidence

UI Change 为 `false`，N/A。
