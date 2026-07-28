# Harness Collaboration Mode v1 Revision 2 RED Run

- Feature revision: 2
- Source commit: `a6707ff3f08054e0cb3b35b8c5086a2ba5acdab6`
- Gate: RED
- Result: PASSED

## Command

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.tests.test_harness_control.CollaborationModeTest scripts.tests.test_harness_control.ControlPlaneHardeningTest.test_review_identity_blocks_self_review_without_exception -v
```

## Observed Failure

Revision 2 新增/收紧的返工测试在实现前出现 3 failures、2 errors：protocol 未强制 policy、
`allowSelfReview` 仍绕过 TEAM/Context 隔离、旧活动 Revision 仍被当前 policy 失效，且显式
policy downgrade validator 尚不存在。其他既有协作模式测试保持通过，故 RED 来自目标行为
缺失而非环境错误。
