# Harness Control Plane Hardening v1 Implementation Plan

**Goal:** 关闭 Liora Harness 控制面复评发现的三处"机械强制打折":CI 不重跑 verify、reviewer 独立性纯自证、ci-validate 强制单边转换。

**Architecture:** 在既有 `scripts/harness_control.py` 上做最小扩展,不新建模块;新增 `contractVersion: 2` 作为 git 身份绑定的 opt-in,`contractVersion: 1` 行为完全不变(不回归、不触碰 append-only 旧证据)。CI 增加 Android SDK 与真跑 verify 步骤。

**Tech Stack:** Python 3 标准库、Bash、`unittest`、Git CLI、Gradle、GitHub Actions。

## Intent

复评 `harness-control-plane-closure-v1`(DONE, rev 3)确认底层 git/原子性/append-only/scope 对账扎实,但三处使强制打折:

1. CI(`.github/workflows/harness.yml`)只读提交的 verify `.meta.json`,从不真跑测试;`sourceTree` 可推导,能手写 PASSED 证据。
2. reviewer 独立性(`harness_control.py:2172-2181`)= `reviewerId ∉ control.implementers`,而三个身份字段全是自填字符串,从不与 git 作者绑定。
3. `validate_ci_range` 对每个变更 manifest 只做一次 `validate_transition`,拒绝一次 PR 推进 >1 状态边,与 squash 冲突。

Profile: **FULL**。成功标准:CI 对变更的严格 feature 真跑 verify;`contractVersion 2` feature 的 implementers/reviewer 与 git 作者绑定且不可伪造,支持 `allowSelfReview` 显式豁免;一次 PR 可含多个合法状态边;既有 `contractVersion 1` feature 与全部 258 项既有测试无回归。

## Scope

In Scope:

1. `changed_strict_features` + `verify-changed` CLI + `harness.sh` 路由 + CI 加 Android SDK 与 `verify-changed` 步骤。
2. `contractVersion 2`:`enforcement_mode` 接受 {1,2};git 派生 implementers 防伪、review commit 作者绑定、`allowSelfReview` 例外;仅对 v2 生效。
3. `validate_ci_range` 改逐 commit 链式转换校验;`docs/harness/{workflow,contracts}.md` 明确禁 squash 合并策略。
4. 可选:修 `test_control_plane_feature_scope_covers_current_repository_diff` 的实时 HEAD 定时炸弹。

Out Of Scope:

1. 修改 Android 产品源码、行为、依赖或持久数据。
2. 迁移 `contractVersion 1` 既有 feature(无需,不回归)。
3. 改写既有 append-only 证据、创建 schema v4。
4. 证明现实世界 Agent 身份;仅提供 git 作者一致性绑定。

## Execution Boundaries

`harness-maintainer` 改协议脚本/模板/CI/测试;`workflow-coordinator` 单写本 manifest 控制面;`harness-runner` 只出 verify 证据;最终 `review` 未参与实现。改动收敛到 `control.writeScopes`,不触达 Android 产品目录。串行实施:三处修改共享 `harness_control.py` 与测试文件,并行写会冲突。

## Rules

- `HCH-001`:CI 对 PR 中变更且 `enforcement_mode==STRICT`、`status ∈ {IMPLEMENTED,VERIFIED,APPROVED,DONE}`、有 `implementationCommit` 的 feature 真跑 `harness.sh verify`(在 sourceCommit 快照执行),非 PASSED 即 CI 失败。
- `HCH-002`:`contractVersion 2` 为 git 身份绑定 opt-in;`contractVersion 1` 行为不变。`enforcement_mode` 对 {1,2} 均返回 STRICT。
- `HCH-003`:v2 feature 的 `control.implementers` 必须 ⊇ `baseCommit..implementationCommit` 的 git 作者集合(不可少报实现者)。
- `HCH-004`:v2 feature 的 review sidecar `reviewerId` 必须等于引入该 review 文件的 commit 作者,且 ∉ 派生 implementers,除非 `control.allowSelfReview` 为 `{reason: <非空>}`。
- `HCH-005`:git 身份绑定仅在 git 可用时(`ci-validate`、本地 `verify`/`transition`)生效;`protocol` phase(doctor)不触发,保证既有仓库校验无回归。
- `HCH-006`:`validate_ci_range` 对每个变更 manifest 逐 commit 链式校验相邻转换;任一非法边即拒;每步 `revision` 仍限 +1。
- `HCH-007`:合并必须保留线性历史(禁 squash);squash 塌缩逐 commit 历史会使链式校验无从恢复。
- `HCH-008`:未知字段仍拒;`allowSelfReview` 仅 v2 允许,变更需 revision 递增。

## Architecture And Design

### 组件

均在 `scripts/harness_control.py` 内扩展,复用既有 helper(`_git_scope_paths`、`_git_json_object`、`_run_git`、`_require_git_commit`、`git_is_ancestor`、`_validate_red_git_identity` 的 gate 范式)。

### Fix 1 — CI 真跑 verify

`run_verify`(`:1663`)已在 `_verify_execution_snapshot(sourceCommit)` 的 tree 快照执行 gate,与 HEAD 无关。新增 `changed_strict_features(root, base, head)` 与 `verify-changed` 子命令;CI 加 `setup-java`(temurin 17)、`setup-android`、gradle 缓存,`ci-validate` 后追加 `verify-changed`。

### Fix 2 — git 身份绑定(contractVersion 2)

`enforcement_mode` 接受 {1,2};v2 时 `_validate_control_shape` 允许可选 `allowSelfReview`(对象含非空 `reason`)。新增 `_git_commit_authors`、`_review_evidence_author`、`_validate_review_git_identity`,在 `validate_state_invariants`(phase≠protocol 且 verify_git_root 可用)与 `validate_ci_range` 生效。v1 保留原自证检查(`:2172-2181`)。

### Fix 3 — 链式转换

`validate_ci_range` 中把单次 `validate_transition(before,after)` 改为:用 `git rev-list --reverse base..head -- <manifest>` 取版本序列,`_git_json_object` 载入,逐相邻对 `validate_transition`。保留新建/预控制迁移分支不变。

### contractVersion 2 的 shape

```json
{ "control": { "contractVersion": 2, "writeScopes": [...], "reviewRequired": true,
  "implementers": ["author@example.com"], "allowSelfReview": {"reason": "..."} 或省略,
  "evidence": {"red": null, "verify": null, "review": null} } }
```

## Risks And Compatibility

- CI 变慢(Android SDK + Gradle);gradle 缓存缓解。
- 链式校验依赖线性历史,squash 会破坏——由禁 squash 的 branch protection 兜底(需手动配置)。
- 单一 git 身份下 v2 严格独立性需 `allowSelfReview` 豁免,属已知边界;文档标注"机械辅助 + 人工独立",不宣称证明外部身份。
- 本 feature 自身用 `contractVersion 1`(避免自举死锁与旧证据冲突),v2 能力由测试证明。

## Test And Verification

### Test Matrix

| Test ID | Rules | Scenario |
| --- | --- | --- |
| `HCH-T001` | HCH-001 | `changed_strict_features` 只返回被 diff 触及的 STRICT 已实现 feature;legacy/规划态不返回。 |
| `HCH-T002` | HCH-001 | `verify-changed`:任一 feature FAILED→非零;全 PASSED→零(mock run_verify)。 |
| `HCH-T003` | HCH-002 | `enforcement_mode` 对 contractVersion 2 返回 STRICT;未知 contractVersion 拒。 |
| `HCH-T004` | HCH-003 | v2 implementers 少报 git 作者→拒;⊇ 时过。 |
| `HCH-T005` | HCH-004 | reviewerId≠review 引入 commit 作者→拒;reviewer∈implementers 无豁免→拒;有 `allowSelfReview`→过。 |
| `HCH-T006` | HCH-005 | protocol phase 不触发 git 绑定;v1 feature 无回归。 |
| `HCH-T007` | HCH-006 | 多合法边 PR→过;链中夹非法边→拒;revision 单步 +2→拒。 |
| `HCH-T008` | HCH-008 | `allowSelfReview` 结构非法→拒;v1 出现该字段→拒。 |
| `HCH-T009` | HCH-001 | 既有 258 测试 + doctor 全仓 0 ERROR 无回归。 |

RED Gate:先加以上失败测试,`control-test` 因新行为缺失而失败(非环境错误)。

最终验证:

```bash
scripts/harness.sh protocol
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh doctor
scripts/harness.sh verify harness-control-plane-hardening-v1 --run-id <id>
scripts/harness.sh ci-validate <baseCommit> HEAD
```

本 feature 不改 UI,`uiChange=false`,Screenshot Plan/Evidence 均 N/A。

## Rollback

回退本 feature Integration Commit 即恢复原 `harness_control.py`/`harness.sh`/CI。`contractVersion 2` 为纯增量,回退不影响 `contractVersion 1` feature。新生成 Run/Review 证据保留为未引用历史。

## Result

设计与实施计划已由用户确认。实施进行中:此处将记录 Integration Commit、RED/Verify/Review 证据与测试计数。
