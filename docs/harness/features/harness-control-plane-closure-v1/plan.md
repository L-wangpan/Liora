# Harness Control Plane Closure v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` (recommended) or
> `executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for
> tracking.

**Goal:** 将 Liora Harness 的 Feature 状态、Gate Evidence、真实 Git Diff Scope、测试新鲜度
和 Completion 收敛为渐进严格、可由 CI 强制执行的控制面闭环。

**Architecture:** 保留 schema v3 Bundle 和现有纯函数 Scheduler，新增独立的
`scripts/harness_control.py` 管理 Feature Gate、Evidence、Git 与原子 Transition。新建和活动
Feature 使用 strict `control` Contract；历史 `DONE` Feature 以 `LEGACY_FROZEN` 只读兼容。

**Tech Stack:** Python 3 标准库、Bash、`unittest`、Git CLI、Gradle、GitHub Actions、JSON 与
Markdown Evidence。

## Global Constraints

1. 不新增 Python 或 Android 第三方依赖。
2. 不创建 schema v4，不删除 v1/v2 兼容解析。
3. 不修改 Android 产品源码、产品行为、依赖版本或持久数据。
4. 新建和非 `DONE` Feature 必须 strict；历史 `DONE` 缺少 `control` 时只读冻结并产生 Warning。
5. Run/Review Markdown 与 `.meta.json` 必须 append-only、唯一 ID、Bundle 内路径且不经过 symlink。
6. Harness 治理变化继续使用 FULL Profile、RED、Verify 和独立 Review。
7. 所有实现任务遵循先失败测试、最小实现、回归验证、独立 Commit 的顺序。

## Planned File Structure

- Create `.github/workflows/harness.yml`：执行 Harness required checks 和 Base→Head Transition 校验。
- Create `scripts/harness_control.py`：strict Manifest、状态机、Evidence、Git Scope、Verify、Transition、
  Completion、Doctor 与 CLI。
- Create `scripts/tests/test_harness_control.py`：控制面与临时 Git 仓库回归测试。
- Modify `scripts/harness_scheduler.py`：公开安全路径/Scope helper，并扩展 strict Task Output Contract。
- Modify `scripts/harness.sh`：仓库根定位与新命令入口。
- Modify `scripts/tests/test_harness_scheduler.py`：公共 Scope helper 与 Task Commit Contract 回归。
- Modify `docs/harness/{README,workflow,roles,contracts,artifacts,review-checklist}.md`：记录机械边界。
- Modify `docs/harness/templates/{feature-manifest,run-report,review-report}.json|md`：strict Control 与 Sidecar。
- Modify 四个活动 Feature Bundle：迁移 strict 状态，不改产品定义或源码。
- Modify 本 Feature Bundle：RED、Verify、Review Evidence 和最终 Result。

---

## Intent

Liora Harness 已具备明确的 Workflow、Role、Task DAG、截图验证和不可覆盖 Evidence 规则，
但 Feature 状态转换、Run/Review 绑定和真实 Git Diff Scope 仍主要依赖执行者自觉。本 Feature
将这些核心契约收敛为统一、可测试、可由 CI 强制执行的控制面闭环。

Workflow Profile 为 `FULL`。成功标准是：新建和进行中的 Feature 使用 strict Control
Contract；历史 `DONE` Feature 以只读冻结方式兼容；Feature Gate、Evidence、Diff Scope、
测试新鲜度和 Completion 都具有机械 Gate；现有 Task DAG 与 Screenshot Validator 能力保持
兼容。

## Scope

In Scope：

1. 新增独立的 Harness Control 模块，负责 Feature 状态、Gate Evidence、Git Diff Scope、
   Transition、Completion 与 Doctor。
2. schema v3 增加渐进严格的 `control` Contract；新建和非 `DONE` Feature 必须使用，历史
   `DONE` Feature 缺少该字段时按 `LEGACY_FROZEN` 读取。
3. Run/Review Markdown 使用同路径不可覆盖 `.meta.json` Sidecar，提供 Revision、Commit、
   Gate、Status/Verdict 与参与者绑定。
4. `verify` 无条件执行完整目标 Feature 校验、Protocol、Scope Diff、fresh test evidence 和
   适用的 Screenshot Gate。
5. 新增 `validate-feature`、`transition`、`complete`、`doctor` 与 `control-test` 命令。
6. 新增 Harness CI Workflow，在 PR/Push 中执行协议、控制面、Scheduler 和 Screenshot
   Validator 测试，并校验 Git 前后 Manifest 转换。
7. 将当前进行中的 Feature 迁入 strict Contract；无法证明的历史 Gate 不补造 Evidence，
   而是进入明确的 `BLOCKED` 状态。

Out Of Scope：

1. 修改 Android 产品源码、产品行为、依赖版本或持久数据。
2. 全量重写历史 `DONE` Manifest 或 Run/Review 内容。
3. 删除 v1/v2 兼容解析、创建 schema v4，或在本 Feature 中完成 legacy 代码清理。
4. 证明现实世界中的 Agent 身份；本 Feature 只提供可审计参与者契约和一致性校验。
5. 提高 `maxWorkers`、`maxDepth` 或改变 Runtime 的实际并发模型。

## Execution Boundaries

Workflow Coordinator 单写 Feature Manifest 与 Transition 控制字段；Harness Maintainer 修改
协议、模板、控制模块、Shell 入口、测试和 CI；Harness Runner 只生成 Run Evidence；最终
Review Agent 必须未参与实现，并只生成 Review Evidence。

Feature 级允许改动范围由 Manifest `control.writeScopes` 机械限制。Harness 协议与脚本变更
不触达 Android 产品目录。当前活动 Feature 的 Manifest/Evidence 迁移由 Coordinator、Runner
分别在各自 Role Scope 内完成，不能借治理迁移修改其产品定义或实现。

本 Feature 串行实施：Control Contract 与测试共享同一组核心文件，拆成并行写 Task 会引入
冲突。独立 Review 在 Integration Commit 和 Verification Evidence 完成后执行。

## Rules

- `HCC-001`：Control Validator 与 Task Scheduler 分离；Scheduler 只管理 DAG，Control 模块
  管理 Feature Gate、Evidence、Git 和 Transition。
- `HCC-002`：新建和非 `DONE` schema v3 Feature 必须声明 strict `control`；缺少 `control`
  的历史 `DONE` Feature 只能作为 `LEGACY_FROZEN` 读取，不能继续转换状态。
- `HCC-003`：Feature 状态、Profile 转换、`previousStatus`、`currentRole`、Revision、Blocker
  与 Provenance 必须通过类型、枚举、状态不变量和 Git 前后版本校验。
- `HCC-004`：`IMPLEMENTED` 必须绑定有效 Integration Commit；`VERIFIED`、`APPROVED`、
  `DONE` 必须分别绑定适用的当前 Revision/Commit Evidence。
- `HCC-005`：Run/Review Markdown 与 `.meta.json` Sidecar 使用唯一 ID、位于当前 Bundle、
  不经过 symlink、不可覆盖，并具有精确 Feature/Revision/Commit/Gate 绑定。
- `HCC-006`：Reviewer ID 不得出现在 strict Feature 的 Implementer 列表中；该规则提供可审计
  一致性，不声称证明外部身份真实性。
- `HCC-007`：Integration Diff 必须属于 `control.writeScopes`；有 DAG 时，变更 Task 必须记录
  Base/Result Commit，Task Diff 属于自身 `writeScopes`，且 `changedPaths` 与真实 Diff 一致。
- `HCC-008`：strict Verify 不信任 Feature 自报 Task 列表，必须先运行完整目标校验与 Protocol；
  Required Test Class 必须由本次适用 Harness Task 执行并得到零 failure/error 的新报告。
- `HCC-009`：Verify 成功或失败均保存不可覆盖 Run Evidence，但 Verify 不自行推进 Manifest。
- `HCC-010`：只有 `transition`/`complete` 可以推进 strict Feature；命令先完整校验，后原子写入，
  支持 dry-run，并通过 expected source state/revision 防止陈旧覆盖。
- `HCC-011`：Profile、规则或 Scope 语义变化增加 Revision，并清空旧 Revision 的下游 Evidence。
- `HCC-012`：CI 阻塞 strict 违规；legacy-frozen `DONE` 只产生 Warning；Harness 治理 Diff 必须
  具有 FULL Feature 的 RED、Verify 与独立 Review Evidence。
- `HCC-013`：迁移历史活动 Feature 时只使用可由 Git 和现有报告证明的事实；无法证明的 Gate
  进入 `BLOCKED`，不得伪造 Commit、Run 或 Review；历史 Report 的文件 stem 与正文 Run ID
  冲突时只保留未绑定原文，不得合成别名或 Sidecar。
- `HCC-014`：schema v3 UI Feature 仅在 `BLOCKED`、structure-only declaration validation 且
  blocker 以大小写敏感的精确前缀 `MISSING_SCREENSHOT_BINDING:` 开头时，可以保留
  `uiChange=true`。`screenshotPlan` 与 `screenshotRunId` 两个 key 必须显式存在且值严格为 JSON
  null，同时省略 `screenshot-test`；省略 key 不等价于显式 null。非 `BLOCKED`、前缀近似/变体、
  误导或否定文本、部分声明和 runtime evidence validation 均继续 fail closed，不能借此进入
  Verify、Review 或 Completion。

## Architecture And Design

### Components

`scripts/harness_control.py` 是新的控制面内核：

1. `validate-feature`：按 `protocol|verify|review|complete` Phase 校验 Manifest、状态不变量、
   Evidence 与 Git。
2. `transition`：校验合法 Profile 转换、期望源状态/Revision、Evidence 和 Role 后原子更新
   Manifest。
3. `complete`：执行完整 Completion Gate 后进入 `DONE`。
4. `doctor`：以结构化输出报告 strict Error 和 legacy/stale Warning。
5. `verify`：协调现有 Harness Tasks、fresh test evidence、Scope Diff 与 Run Evidence 生成。

`scripts/harness_scheduler.py` 保留 DAG 纯函数和 Scope 算法。Control 模块复用安全路径与 Scope
判定，不复制第二套 Glob 语义。`scripts/harness.sh` 只保留稳定命令入口并在启动时解析仓库根
目录，从任意工作目录调用都具有一致行为。

### Strict Manifest Extension

strict schema v3 Feature 增加：

```json
{
  "control": {
    "contractVersion": 1,
    "writeScopes": ["scripts/**"],
    "reviewRequired": true,
    "implementers": ["agent-id"],
    "evidence": {
      "red": null,
      "verify": null,
      "review": null
    }
  }
}
```

`artifacts.latestRun` 是 `control.evidence.verify` 存在时的 Verify Report，否则可指当前 Revision
的 RED Report；`artifacts.latestReview` 与 `control.evidence.review` 一致。Validator 拒绝两个
来源漂移。`control.evidence.red|verify|review` 始终引用 `.meta.json` Sidecar；`artifacts`
继续引用人类可读 Markdown，Markdown 路径由 Sidecar 的 `report` 字段唯一推导。

### State Machine

FULL：

```text
INTENT -> REQUEST_READY -> SPEC_READY -> TEST_READY -> RED_CONFIRMED
       -> IMPLEMENTED -> VERIFIED -> APPROVED -> DONE
```

LIGHTWEIGHT：

```text
INTENT -> CHANGE_READY -> IMPLEMENTED -> VERIFIED -> APPROVED -> DONE
```

FAST：

```text
INTENT -> CHANGE_READY -> IMPLEMENTED -> VERIFIED -> DONE
```

FAST 在 `reviewRequired=true` 时使用 `VERIFIED -> APPROVED -> DONE`。适用 Profile 都支持
`VERIFIED -> CHANGES_REQUIRED -> IMPLEMENTED`；任意非终态可进入 `BLOCKED`，解除后只返回
记录的 `previousStatus`。Revision 变化使旧 RED/Verify/Review Evidence 全部失效。

Protocol 校验当前状态不变量；`transition` 校验内存中的 source→target；CI 比较 Git Base 和
Head Manifest，防止同时修改 `previousStatus` 与 `status` 绕过转换表。

### Evidence Metadata

Run Metadata 至少包含：schema、kind、Feature ID、Revision、Gate、Run ID、Source Commit、
Status、Report 路径、命令和 Required Test Classes。Review Metadata 至少包含 Reviewed Commit、
Verdict、Reviewer ID 与 Implementation Participants。

Sidecar 与 Markdown 使用相同 Stem，例如：

```text
evidence/runs/{run-id}.md
evidence/runs/{run-id}.meta.json
evidence/reviews/{review-id}.md
evidence/reviews/{review-id}.meta.json
```

Validator 校验文件存在、路径归属、symlink、唯一 ID、元数据字段、Revision/Commit 和 Report
反向引用。Evidence 文件已存在时拒绝覆盖。

### Diff Scope

串行 Feature：

```text
git diff --name-only {baseCommit}..{implementationCommit}
  subset-of control.writeScopes
```

有 DAG 的 Feature 额外要求所有产生改动的终态 Task Output 记录 `baseCommit` 和 `commit`。
Task Commit 必须存在、不是 Merge、可达 Integration Commit；Task Diff 属于自身 writeScopes，
且与 `output.changedPaths` 完全一致。Integration Diff 必须属于 Feature Scope，并由
`SUCCEEDED` Task 已验证的真实 Diff 路径并集覆盖；空 Diff 或仅声明宽 Scope 不产生覆盖。
只读 Task 的 changedPaths 必须为空。

### Verify And Transition Flow

```text
validate strict manifest
  -> protocol
  -> git ancestry and scope diff
  -> screenshot declaration
  -> required harness tasks
  -> fresh test report parsing
  -> append-only run report + metadata
  -> coordinator transition with evidence
  -> independent review
  -> complete gate
```

Required Test Class 按源码位置映射到 unit 或 android task。测试执行记录开始时间并要求本次
Run 产生报告；XML 必须包含目标 Class 至少一个未 skipped 的 testcase，且 tests > 0、
failures = 0、errors = 0，出现的 skipped 计数也必须合法。实现优先使用
定向 Gradle Test 与 `--rerun-tasks`，不通过删除全仓 Build Output 制造新鲜度。

Verify Task 失败时仍生成 FAILED Run Metadata 并返回非零，不修改 Manifest。Transition 在所有
校验通过后使用同目录临时文件和原子 Replace 更新 JSON；失败不产生部分状态。

### Progressive Enforcement

1. 新模板默认 strict。
2. 非 `DONE` Feature 必须迁入 strict；无法满足状态不变量时进入 `BLOCKED`。
3. 缺少 `control` 的历史 `DONE` Feature 由 Doctor 标记 `LEGACY_FROZEN`，Protocol 不阻塞。
4. frozen Feature 需要重新工作时，先显式迁入 strict 并增加 Revision。
5. 本 Feature 不改写历史 DONE Evidence，也不删除 legacy Validator。

## Risks And Compatibility

主要风险是首次 strict 化暴露既有控制状态错误、Git Scope 对账受 Merge Commit 影响、Gradle
缓存导致测试报告时间语义不清，以及 Markdown/Sidecar 双文件引用漂移。

缓解方式：

1. 历史 DONE 冻结兼容；活动 Feature 无法证明时进入 BLOCKED，不以宽松 fallback 放行。
2. Task Commit 禁止 Merge；Integration Commit 可以是普通 Commit，Base 必须为祖先。
3. 测试以本次命令退出状态和解析后的 fresh XML 共同证明，不仅依赖 mtime。
4. Sidecar 反向引用 Report，Manifest 引用 Sidecar 对应 Report，所有路径和值双向校验。
5. 控制模块仅使用 Python 标准库，不新增运行时依赖。

Reviewer independence 只能校验声明的一致性，不能证明外部身份；Profile 是否应升级也包含
语义判断。文档将这两项明确标注为“机械辅助 + 独立 Review”，不会宣称完全自动化。

## Test And Verification

### Test Matrix

| Test ID | Rules | Scenario |
| --- | --- | --- |
| `HCC-T001` | HCC-002/003 | active/new 缺 control 失败；legacy DONE warning。 |
| `HCC-T002` | HCC-003 | 非法状态、Profile、Role、Revision、Blocker、Provenance 失败。 |
| `HCC-T003` | HCC-003/010 | Profile 合法/非法转换、stale source state/revision、dry-run。 |
| `HCC-T004` | HCC-004 | IMPLEMENTED/VERIFIED/APPROVED/DONE 状态不变量。 |
| `HCC-T005` | HCC-005 | Run/Review Sidecar 路径、字段、唯一性、symlink 与反向引用。 |
| `HCC-T006` | HCC-004/005 | Revision/Commit/Gate/Status/Verdict 不匹配失败。 |
| `HCC-T007` | HCC-006 | Reviewer 与 Implementer 重合失败。 |
| `HCC-T008` | HCC-007 | Feature Integration Diff 越过 control.writeScopes 失败。 |
| `HCC-T009` | HCC-007 | Task Commit 越权、Merge、不可达或伪造 changedPaths 失败。 |
| `HCC-T010` | HCC-008 | verify 无条件执行目标校验和 protocol，空 Task 列表不能绕过。 |
| `HCC-T011` | HCC-008 | Required Class 缺适用 Task、陈旧 XML、失败/零测试 XML 失败。 |
| `HCC-T012` | HCC-009 | Verify 成功/失败均生成唯一 Run Evidence，失败返回非零。 |
| `HCC-T013` | HCC-010 | Transition 原子写入，校验失败不改变 Manifest。 |
| `HCC-T014` | HCC-011 | Revision 增加使下游 Evidence 失效。 |
| `HCC-T015` | HCC-012 | Git Base→Head Manifest 非法转换导致 CI 失败。 |
| `HCC-T016` | HCC-013 | 活动 Feature 迁移不伪造历史 Evidence。 |
| `HCC-T017` | HCC-001 | Scheduler、Screenshot Validator 与 v3 Bundle 回归通过。 |
| `HCC-T018` | HCC-012 | Harness 治理 Diff 缺 FULL Gate Evidence 时 CI 失败。 |
| `HCC-T019` | HCC-014 | BLOCKED UI 仅在 blocker 使用精确 `MISSING_SCREENSHOT_BINDING:` 前缀、两个 screenshot key 显式为 null 且无 `screenshot-test` 时允许 structure-only；省略 key、否定/误导文本、大小写或近似前缀、其他状态、部分声明和 runtime validation 均失败。 |

RED Gate：先添加 `test_harness_control.py` 与 Shell 集成测试，确认因 Control 模块和新命令尚不
存在而失败；失败必须来自缺失行为，不得来自 Android 环境或依赖下载。

最终验证：

```text
scripts/harness.sh protocol
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh verify harness-control-plane-closure-v1
git diff --check {baseCommit}..{implementationCommit}
```

本 Feature 不修改 UI，`uiChange=false`，Screenshot Plan 与 Screenshot Evidence 均为 N/A。

## Implementation Tasks

### Task 1: Establish The Control-Plane RED Gate

**Files:**

- Create: `scripts/tests/test_harness_control.py`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-red.md`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-red.meta.json`
- Modify: `docs/harness/features/harness-control-plane-closure-v1/manifest.json`

**Interfaces:**

- Consumes: existing schema v3 Manifest layout and `scripts.harness_scheduler.HarnessError`.
- Produces: shared `strict_manifest()` test fixture and RED evidence bound to the commit containing the
  failing tests.

- [x] **Step 1: Add the strict Manifest fixture and first failing contract tests**

```python
from copy import deepcopy
import unittest

from scripts import harness_control


def strict_manifest() -> dict:
    return {
        "schemaVersion": 3,
        "featureId": "sample-control-v1",
        "displayName": "Sample Control",
        "revision": 1,
        "workflowProfile": "FULL",
        "status": "TEST_READY",
        "previousStatus": "SPEC_READY",
        "currentRole": "implementation",
        "artifacts": {"plan": "docs/harness/features/sample-control-v1/plan.md",
                      "latestRun": None, "latestReview": None},
        "provenance": {"baseCommit": "1" * 40, "implementationCommit": None},
        "verification": {"uiChange": False, "screenshotPlan": None,
                         "screenshotRunId": None, "requiredHarnessTasks": ["unit"],
                         "requiredTestClasses": []},
        "control": {"contractVersion": 1, "writeScopes": ["app/**"],
                    "reviewRequired": True, "implementers": ["implementer-a"],
                    "evidence": {"red": None, "verify": None, "review": None}},
        "execution": None,
        "blockers": [],
    }


class ControlManifestTest(unittest.TestCase):
    def test_active_feature_without_control_is_rejected(self):
        value = strict_manifest()
        value.pop("control")
        with self.assertRaisesRegex(harness_control.ControlError, "active Feature requires control"):
            harness_control.enforcement_mode(value)

    def test_done_feature_without_control_is_legacy_frozen(self):
        value = strict_manifest()
        value["status"] = "DONE"
        value.pop("control")
        self.assertEqual("LEGACY_FROZEN", harness_control.enforcement_mode(value))

    def test_invalid_feature_status_is_rejected(self):
        value = strict_manifest()
        value["status"] = "BANANA"
        with self.assertRaisesRegex(harness_control.ControlError, "invalid Feature status"):
            harness_control.validate_manifest_shape(value)
```

- [x] **Step 2: Commit the failing tests before recording RED**

Run:

```bash
git add scripts/tests/test_harness_control.py
git commit -m "test(harness): define strict control contract"
python3 -m unittest scripts.tests.test_harness_control
```

Expected: `ERROR` with `ImportError` or `ModuleNotFoundError` for `scripts.harness_control`. Record the
full 40-character output of `git rev-parse HEAD`; that exact value is the RED `sourceCommit`.

- [x] **Step 3: Persist RED Run and Sidecar**

The Markdown records Feature Revision 1, Gate RED, the exact unittest command, non-zero exit, and the
missing control module as the expected behavior gap. The Sidecar contains schema 1, kind `run`, Feature
ID `harness-control-plane-closure-v1`, Revision 1, Gate `RED`, Run ID `20260727T-control-red`, Status
`PASSED`, the exact Report path, the unittest command and an empty Required Test Class list. Its
`sourceCommit` is the literal 40-character hash already printed by `git rev-parse HEAD`; copy that value
verbatim into the patch and do not derive or guess it. Update Manifest `status` to `RED_CONFIRMED`, `previousStatus` to
`TEST_READY`, `control.evidence.red` to the Sidecar path, and `artifacts.latestRun` to the Markdown.

- [x] **Step 4: Validate and commit the RED Gate**

Run:

```bash
scripts/harness.sh protocol
git diff --check
```

Expected: current Protocol passes because strict enforcement is not implemented yet; the new control
test remains RED.

Commit:

```bash
git add docs/harness/features/harness-control-plane-closure-v1
git commit -m "docs(harness): record control plane red gate"
```

### Task 2: Implement Strict Manifest Shape And Progressive Enforcement

**Files:**

- Create: `scripts/harness_control.py`
- Modify: `scripts/tests/test_harness_control.py`
- Modify: `scripts/harness_scheduler.py`
- Test: `scripts/tests/test_harness_control.py`

**Interfaces:**

- Consumes: `manifest_paths()`, `load_manifest()`, `validate_manifest()` and Role IDs from
  `scripts.harness_scheduler`.
- Produces:
  - `class ControlError(ValueError)`
  - `class EnforcementMode(str, Enum)` with `STRICT` and `LEGACY_FROZEN`
  - `def enforcement_mode(manifest: dict[str, Any]) -> EnforcementMode`
  - `def validate_manifest_shape(manifest: dict[str, Any], path: Path | None = None) -> None`
  - `def validate_all(directory: Path, root: Path) -> list[dict[str, str]]`

- [x] **Step 1: Extend failing tests for exact strict fields and enums**

Add table-driven tests that reject missing/unknown `control` fields, non-positive Revision, invalid
Profile/status/Role, non-list blockers, abbreviated Commit IDs, duplicate/unsafe write scopes, empty
implementer IDs and non-boolean `reviewRequired`.

```python
def test_strict_control_rejects_unknown_field(self):
    value = strict_manifest()
    value["control"]["unknown"] = True
    with self.assertRaisesRegex(harness_control.ControlError, "control has unknown field"):
        harness_control.validate_manifest_shape(value)

def test_revision_must_be_positive_integer(self):
    for revision in (0, -1, "1", True):
        with self.subTest(revision=revision):
            value = strict_manifest()
            value["revision"] = revision
            with self.assertRaisesRegex(harness_control.ControlError, "revision must be a positive integer"):
                harness_control.validate_manifest_shape(value)
```

- [x] **Step 2: Run the focused tests and confirm behavioral RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.ControlManifestTest`

Expected: import succeeds after the empty module file is introduced, but assertions fail because strict
validation functions are absent.

- [x] **Step 3: Implement the strict shape validator**

Implement exact key sets and progressive enforcement:

```python
class ControlError(ValueError):
    pass


class EnforcementMode(str, Enum):
    STRICT = "STRICT"
    LEGACY_FROZEN = "LEGACY_FROZEN"


def enforcement_mode(manifest: dict[str, Any]) -> EnforcementMode:
    control = manifest.get("control")
    if isinstance(control, dict) and control.get("contractVersion") == 1:
        return EnforcementMode.STRICT
    if control is None and manifest.get("status") == "DONE":
        return EnforcementMode.LEGACY_FROZEN
    raise ControlError("active Feature requires control contractVersion 1")


def validate_manifest_shape(manifest: dict[str, Any], path: Path | None = None) -> None:
    validate_manifest(manifest, path)
    mode = enforcement_mode(manifest)
    if mode is EnforcementMode.LEGACY_FROZEN:
        return
    _validate_exact_keys(manifest["control"], CONTROL_KEYS, "control")
    _validate_positive_revision(manifest["revision"])
    _validate_feature_status(manifest["status"], manifest.get("previousStatus"))
    _validate_role(manifest["currentRole"], manifest["status"])
    _validate_provenance_shape(manifest["provenance"], manifest["status"])
    _validate_verification_shape(manifest["verification"])
    _validate_control_shape(manifest["control"], path)
```

Promote the scheduler's safe Scope predicate to public `validate_scope_value()` and
`scope_is_allowed()` helpers; update existing internal callers without changing semantics.

- [x] **Step 4: Run strict and scheduler regression tests**

Run:

```bash
python3 -m unittest scripts.tests.test_harness_control.ControlManifestTest
scripts/harness.sh scheduler-test
```

Expected: all focused tests pass; existing 36 Scheduler tests remain green.

- [x] **Step 5: Commit strict shape validation**

```bash
git add scripts/harness_control.py scripts/harness_scheduler.py scripts/tests/test_harness_control.py
git commit -m "feat(harness): validate strict feature control"
```

### Task 3: Implement Evidence, State Invariants, Transition And Completion

**Files:**

- Modify: `scripts/harness_control.py`
- Modify: `scripts/tests/test_harness_control.py`
- Test: `scripts/tests/test_harness_control.py`

**Interfaces:**

- Produces:
  - `def load_evidence_metadata(path: Path, root: Path, feature_id: str) -> dict[str, Any]`
  - `def validate_feature(path: Path, root: Path, phase: str) -> list[dict[str, str]]`
  - `def validate_state_invariants(manifest: dict[str, Any], path: Path, root: Path, phase: str) -> None`
  - `def validate_transition(before: dict[str, Any], after: dict[str, Any], root: Path) -> None`
  - `def transition_manifest(path: Path, target: str, expected_status: str,
    expected_revision: int, evidence: Path | None, role: str | None, dry_run: bool) -> dict[str, Any]`
  - `def complete_manifest(path: Path, expected_status: str, expected_revision: int,
    dry_run: bool) -> dict[str, Any]`

- [x] **Step 1: Add failing Evidence and Transition tests**

Cover missing Sidecar/Report, unknown metadata fields, path escape/symlink, Feature/Revision/Commit/Gate
mismatch, reviewer collision, legal FULL/LIGHTWEIGHT/FAST transitions, BLOCKED restore, stale expected
status/revision, revision evidence invalidation, FAILED Review rework and DONE requirements.

```python
def test_done_requires_current_approved_review(self):
    value = strict_manifest()
    value["status"] = "DONE"
    value["previousStatus"] = "APPROVED"
    value["provenance"]["implementationCommit"] = "2" * 40
    with self.assertRaisesRegex(harness_control.ControlError, "DONE requires approved review evidence"):
        harness_control.validate_state_invariants(value, self.manifest_path, self.root, "complete")

def test_reviewer_cannot_be_implementer(self):
    metadata = self.review_metadata(reviewer_id="implementer-a")
    self.write_review(metadata)
    with self.assertRaisesRegex(harness_control.ControlError, "reviewer participated in implementation"):
        harness_control.validate_state_invariants(self.manifest, self.manifest_path, self.root, "review")
```

- [x] **Step 2: Run the focused tests and confirm RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.EvidenceAndTransitionTest`

Expected: failures for missing metadata/state/transition functions.

- [x] **Step 3: Implement exact metadata schemas and state tables**

Use separate exact key sets for Run and Review Sidecars. `control.evidence.*` references Sidecars;
`artifacts.latestRun/latestReview` references the Sidecar `report` field. Implement Profile transition
tables and state invariants exactly as documented in this Plan.

```python
TRANSITIONS = {
    "FULL": {
        "INTENT": {"REQUEST_READY", "BLOCKED"},
        "REQUEST_READY": {"SPEC_READY", "BLOCKED"},
        "SPEC_READY": {"TEST_READY", "BLOCKED"},
        "TEST_READY": {"RED_CONFIRMED", "BLOCKED"},
        "RED_CONFIRMED": {"IMPLEMENTED", "BLOCKED"},
        "IMPLEMENTED": {"VERIFIED", "BLOCKED"},
        "VERIFIED": {"APPROVED", "CHANGES_REQUIRED", "BLOCKED"},
        "APPROVED": {"DONE", "BLOCKED"},
        "CHANGES_REQUIRED": {"IMPLEMENTED", "SPEC_READY", "TEST_READY", "BLOCKED"},
    },
    "LIGHTWEIGHT": {
        "INTENT": {"CHANGE_READY", "BLOCKED"},
        "CHANGE_READY": {"IMPLEMENTED", "BLOCKED"},
        "IMPLEMENTED": {"VERIFIED", "BLOCKED"},
        "VERIFIED": {"APPROVED", "CHANGES_REQUIRED", "BLOCKED"},
        "APPROVED": {"DONE", "BLOCKED"},
        "CHANGES_REQUIRED": {"IMPLEMENTED", "CHANGE_READY", "BLOCKED"},
    },
}
```

Build FAST from LIGHTWEIGHT with `VERIFIED -> DONE` only when `reviewRequired` is false. BLOCKED
unblock is a special case requiring `target == previousStatus`. Revision increments clear all Evidence,
`implementationCommit` and artifacts latest Run/Review.

Use this exact allowed-role map for strict current states; BLOCKED preserves the role supplied by the
Coordinator and validates it against the global Role catalog:

```python
STATE_ROLES = {
    "INTENT": {"plan-integrator", "product-planner", "change-planner", "change-executor"},
    "REQUEST_READY": {"architecture", "plan-integrator"},
    "SPEC_READY": {"test-designer", "plan-integrator"},
    "CHANGE_READY": {"implementation", "harness-maintainer", "change-executor"},
    "TEST_READY": {"implementation", "harness-maintainer"},
    "RED_CONFIRMED": {"implementation", "harness-maintainer"},
    "IMPLEMENTED": {"harness-runner"},
    "VERIFIED": {"review"},
    "APPROVED": {"workflow-coordinator"},
    "DONE": {"workflow-coordinator"},
    "CHANGES_REQUIRED": {"implementation", "harness-maintainer", "change-executor", "plan-integrator"},
}
```

- [x] **Step 4: Implement atomic Transition**

Serialize with `json.dumps(..., indent=2, ensure_ascii=False) + "\n"`, create a same-directory temporary
file with mode `0o600`, `fsync`, then `os.replace`. In dry-run return the candidate without touching disk.
Refuse if actual status/revision differs from the expected CLI inputs.

- [x] **Step 5: Run tests and commit**

```bash
python3 -m unittest scripts.tests.test_harness_control.EvidenceAndTransitionTest
python3 -m unittest scripts.tests.test_harness_control
git add scripts/harness_control.py scripts/tests/test_harness_control.py
git commit -m "feat(harness): enforce gate evidence transitions"
```

Expected: focused and complete control suites pass.

### Task 4: Reconcile Feature And Task Scopes With Real Git Diffs

**Files:**

- Modify: `scripts/harness_control.py`
- Modify: `scripts/harness_scheduler.py`
- Modify: `scripts/tests/test_harness_control.py`
- Modify: `scripts/tests/test_harness_scheduler.py`

**Interfaces:**

- Produces:
  - `def git_commit_exists(root: Path, commit: str) -> bool`
  - `def git_is_ancestor(root: Path, base: str, head: str) -> bool`
  - `def git_changed_paths(root: Path, base: str, head: str) -> list[str]`
  - `def validate_feature_diff(manifest: dict[str, Any], root: Path) -> None`
  - `def validate_task_diffs(manifest: dict[str, Any], root: Path) -> None`

- [x] **Step 1: Add temporary-Git-repository failing tests**

Create commits with allowed and forbidden files, a Merge Commit, a Task Commit not reachable from the
Integration Commit, and forged `changedPaths`.

```python
def test_feature_diff_outside_control_scope_fails(self):
    base = self.repo.commit({"app/allowed.kt": "one"})
    implementation = self.repo.commit({"HARNESS.md": "unauthorized"})
    value = strict_manifest()
    value["provenance"] = {"baseCommit": base, "implementationCommit": implementation}
    with self.assertRaisesRegex(harness_control.ControlError, "outside control.writeScopes"):
        harness_control.validate_feature_diff(value, self.repo.path)

def test_task_changed_paths_must_equal_commit_diff(self):
    value = self.task_manifest(actual_path="app/allowed.kt", claimed_path="HARNESS.md")
    with self.assertRaisesRegex(harness_control.ControlError, "changedPaths does not match"):
        harness_control.validate_task_diffs(value, self.repo.path)
```

- [x] **Step 2: Run tests and confirm Scope RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.GitScopeTest`

Expected: missing Git validation functions.

- [x] **Step 3: Implement Git helpers with argument arrays**

Use `subprocess.run(["git", "-C", str(root), ...], text=True, capture_output=True)` without Shell.
Normalize `git diff --name-only --diff-filter=ACDMRTUXB base..head` as repository-relative POSIX paths;
the `D` filter explicitly includes deletion-only paths in Feature and Task scope reconciliation. Reject
empty/absolute/parent paths. Use `git cat-file -e`, `git merge-base --is-ancestor`, and
`git rev-list --parents -n 1` for existence, ancestry and Merge detection.

- [x] **Step 4: Extend terminal Task Output Contract**

When `changedPaths` is non-empty, require full `baseCommit` and `commit` fields. Control validation—not
the pure Scheduler—checks Git contents. Scheduler checks their types and requires empty changed paths for
read-only terminal Tasks.

- [x] **Step 5: Run control and scheduler tests, then commit**

```bash
python3 -m unittest scripts.tests.test_harness_control.GitScopeTest
scripts/harness.sh scheduler-test
git add scripts/harness_control.py scripts/harness_scheduler.py scripts/tests
git commit -m "feat(harness): reconcile scopes with git diffs"
```

Expected: Git Scope tests and Scheduler regression suite pass.

### Task 5: Produce Fresh Verify And Test Evidence

**Files:**

- Modify: `scripts/harness_control.py`
- Modify: `scripts/tests/test_harness_control.py`
- Modify: `scripts/harness.sh`

**Interfaces:**

- Produces:
  - `def snapshot_test_results(root: Path) -> dict[str, tuple[int, int]]`
  - `def validate_fresh_test_results(root: Path, before: dict[str, tuple[int, int]],
    required_classes: list[str]) -> list[str]`
  - `@dataclass(frozen=True) class VerifyResult` with `status: str`, `report: Path | None`,
    `metadata: Path | None`, and `commands: list[dict[str, Any]]`
  - `def run_verify(feature_id: str, root: Path, run_id: str | None = None) -> VerifyResult`
  - CLI `verify FEATURE_ID` JSON output containing `report`, `metadata`, `status` and command results.

- [x] **Step 1: Add failing fresh XML and Verify orchestration tests**

Use fixture XML for passing, failed, zero-test and unchanged stale reports. Mock subprocess calls so tests
do not invoke Gradle.

```python
def test_stale_test_xml_does_not_satisfy_required_class(self):
    before = harness_control.snapshot_test_results(self.root)
    self.write_suite(classname="sample.RequiredTest", tests=1, failures=0, errors=0)
    unchanged = harness_control.snapshot_test_results(self.root)
    with self.assertRaisesRegex(harness_control.ControlError, "no fresh execution evidence"):
        harness_control.validate_fresh_test_results(self.root, unchanged, ["sample.RequiredTest"])

def test_failed_suite_is_rejected_even_when_classname_matches(self):
    before = {}
    self.write_suite(classname="sample.RequiredTest", tests=1, failures=1, errors=0)
    with self.assertRaisesRegex(harness_control.ControlError, "failed test suite"):
        harness_control.validate_fresh_test_results(self.root, before, ["sample.RequiredTest"])
```

- [x] **Step 2: Run focused tests and confirm RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.FreshTestEvidenceTest`

Expected: missing snapshot/XML/Verify functions.

- [x] **Step 3: Implement fresh report parsing**

Snapshot each `build/test-results/**/TEST-*.xml` as `(mtime_ns, size)`. A report is fresh only if absent
from the before snapshot or its tuple changed. Parse every `testsuite`; require numeric tests > 0,
failures = 0, errors = 0, valid optional skipped counts, and at least one fresh, non-skipped
`testcase@classname` equal to each required class.

Map `src/test` classes to `unit` and `src/androidTest` classes to `android`; reject missing or ambiguous
sources and reject a Manifest that omits the mapped Harness Task.

- [x] **Step 4: Implement Verify orchestration and append-only output**

Preflight always runs `validate-feature --phase verify`, Protocol and Screenshot declaration before the
Manifest task list. Run test tasks with `HARNESS_FRESH_TESTS=1`; Bash adds `--rerun-tasks` to Gradle unit
and android invocations when this variable is set. Capture command argv, exit code, stdout/stderr summary
and timestamps.

Generate Run ID in UTC with microseconds when none is supplied. Create Report and Sidecar using
`os.open(..., os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)` so an existing ID cannot be overwritten.
Task failure produces Gate status FAILED and a non-zero CLI exit; structurally invalid preflight produces
no Evidence because the Feature identity/path is not trusted.

- [x] **Step 5: Run mocked tests and Shell regression**

```bash
python3 -m unittest scripts.tests.test_harness_control.FreshTestEvidenceTest
python3 -m unittest scripts.tests.test_harness_control.VerifyCommandTest
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
```

Expected: all suites pass without invoking Android/Gradle from Python unit tests.

- [x] **Step 6: Commit Verify evidence enforcement**

```bash
git add scripts/harness_control.py scripts/harness.sh scripts/tests/test_harness_control.py
git commit -m "feat(harness): generate fresh verify evidence"
```

### Task 6: Wire Commands, Templates And Active Protocol Documentation

**Files:**

- Modify: `HARNESS.md`
- Modify: `scripts/harness.sh`
- Modify: `docs/harness/README.md`
- Modify: `docs/harness/workflow.md`
- Modify: `docs/harness/roles.md`
- Modify: `docs/harness/contracts.md`
- Modify: `docs/harness/artifacts.md`
- Modify: `docs/harness/review-checklist.md`
- Modify: `docs/harness/templates/feature-manifest.json`
- Modify: `docs/harness/templates/run-report.md`
- Modify: `docs/harness/templates/review-report.md`
- Modify: `scripts/tests/test_harness_control.py`

**Interfaces:**

- Produces stable commands `control-test`, `validate-feature`, `transition`, `complete`, `doctor`,
  `ci-validate` and strict templates.

- [x] **Step 1: Add failing Shell command and arbitrary-CWD tests**

```python
def test_harness_commands_work_outside_repository_root(self):
    result = subprocess.run(
        [str(self.repo_root / "scripts/harness.sh"), "doctor"],
        cwd=self.temp_dir,
        text=True,
        capture_output=True,
    )
    self.assertEqual(0, result.returncode, result.stderr)

def test_unknown_control_command_fails(self):
    result = self.run_harness("validate-feature", "missing-feature-v1")
    self.assertNotEqual(0, result.returncode)
    self.assertIn("Feature Manifest not found", result.stderr)
```

- [x] **Step 2: Run tests and confirm Shell RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.ShellCommandTest`

Expected: new command usage or CWD failures.

- [x] **Step 3: Resolve repository root and add command routing**

At the top of `harness.sh`, compute the physical directory containing the script, derive its parent as
repository root, and `cd` there before reading files. Add `control-test` as
`python3 -m unittest scripts.tests.test_harness_control`; route other new commands to
`python3 scripts/harness_control.py` using argument arrays.

- [x] **Step 4: Update templates and contracts**

The Manifest template includes the exact `control` object from this Plan. Run/Review templates document
the matching `.meta.json` fields. Roles grant Harness Maintainer the exact CI Workflow path and new
control script, while Manifest remains Coordinator-only and Evidence remains Runner/Reviewer-only.

Document which guarantees are mechanical and which remain attestations: reviewer identity and semantic
Profile upgrade are mechanically checked for declared consistency but not externally proven.

- [x] **Step 5: Run active protocol tests and commit**

```bash
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh protocol
git diff --check
git add HARNESS.md docs/harness scripts
git commit -m "docs(harness): publish strict control workflow"
```

Expected: all tests and Protocol pass before active Feature migration is enabled as blocking.

### Task 7: Migrate Active Features Without Fabricating Evidence

**Files:**

- Modify: `docs/harness/features/harness-control-plane-closure-v1/plan.md`
- Modify: `docs/harness/features/codelocator-debug-v1/manifest.json`
- Modify: `docs/harness/features/family-hub-ui-v1/manifest.json`
- Modify: `docs/harness/features/family-task-v1/manifest.json`
- Modify: `docs/harness/features/nanobanana-image-v1/manifest.json`
- Modify: `scripts/screenshot_validator.py`
- Modify: `scripts/tests/test_harness_control.py`
- Modify: `scripts/tests/test_screenshot_validator.py`

**Interfaces:**

- Consumes: strict Manifest Validator, Screenshot declaration Validator and Doctor.
- Produces: four active strict Manifests with explicit, evidence-backed status.

- [x] **Step 1: Add the narrow BLOCKED UI declaration RED**

Add schema v3 fixtures proving that structure-only declaration validation accepts a UI Feature with
`status=BLOCKED`, `uiChange=true`, null `screenshotPlan`/`screenshotRunId`, no `screenshot-test`, and a
blocker beginning exactly with the case-sensitive marker `MISSING_SCREENSHOT_BINDING:`. Both screenshot
keys must be explicitly present. The declaration must fail for an omitted key, absent/unrelated blocker,
negated or misleading text, leading whitespace, case mismatch, or a near-match marker; it must also fail
when the status is any non-`BLOCKED` state. Supplying only part of the screenshot declaration must continue
through normal validation and fail. Runtime validation without `--structure-only` must also fail.

Run:

```bash
python3 -m unittest \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_schema_v3_ui_can_declare_missing_screenshot_binding_structure_only \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_ui_exception_rejects_missing_or_unrelated_blocker \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_ui_exception_rejects_misleading_or_inexact_blocker_markers \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_ui_exception_requires_explicit_null_screenshot_keys \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_ui_exception_rejects_non_blocked_states \
  scripts.tests.test_screenshot_validator.ScreenshotValidatorTest.test_blocked_ui_exception_rejects_partial_declarations_and_runtime_validation
```

Expected RED for the conservative correction: six inexact/misleading blocker cases and the two omitted-key
cases are incorrectly accepted by the fuzzy/`.get()` implementation; the valid exact-marker fixture and
the existing non-`BLOCKED`, schema-v2, partial and runtime fail-closed cases retain their intended result.

- [x] **Step 2: Implement the declaration-only BLOCKED UI exception**

In `validate_manifest_declaration`, return the non-evidence UI declaration result only when all of the
following are true: schema v3, `structure_only`, `status == BLOCKED`, `uiChange is True`, screenshot Plan
and Run ID keys are both explicitly present with values exactly null, `screenshot-test` is omitted, and at
least one blocker starts exactly with the case-sensitive prefix `MISSING_SCREENSHOT_BINDING:`. Do not trim,
case-fold, normalize or synthesize any blocker, Plan, Run ID, Task or Evidence. If either key is omitted,
any screenshot field is partially present, or runtime validation is requested, fail closed.

Re-run the focused tests and require GREEN before editing the remaining active Manifests.

- [x] **Step 3: Add migration assertions before editing Manifests**

```python
def test_all_active_repository_features_are_strict(self):
    diagnostics = harness_control.validate_all(
        self.repo_root / "docs/harness/features", self.repo_root
    )
    errors = [item for item in diagnostics if item["severity"] == "ERROR"]
    self.assertEqual([], errors)
```

Run: `python3 -m unittest scripts.tests.test_harness_control.RepositoryMigrationTest`

Expected: four active Features fail because `control` is absent or current state invariants are invalid.

- [x] **Step 4: Migrate `codelocator-debug-v1` as BLOCKED**

Use full Base `155991f4696bbfad3ee8a082daac096357dd1b3e` and Git-proven Implementation
`8bd224e5e32923e846e48661db3e3ebcbe08ed1b`. Set `status=BLOCKED`,
`previousStatus=IMPLEMENTED`, Coordinator Role, no Gate Evidence, and blockers explaining that the
current tree no longer contains the App integration and lacks Verify/Review Evidence. Scope covers its
Bundle plus `app/build.gradle.kts` and `settings.gradle.kts` only.

- [x] **Step 5: Migrate `family-hub-ui-v1` as BLOCKED with the legacy Report unbound**

Expand Base to `5b75b43813b230984a679ef052a79b51eb2a408e`; keep Implementation
`14390d281bc3bd0006c0a593ddd96c36835a7bf8`. Preserve the legacy Run Markdown byte-for-byte but leave it
unbound: its human Run ID `20260726T-reminder-calendar` conflicts with the mechanically stem-derived
`family-hub-ui-v1.20260726T-reminder-calendar.run`, so no trustworthy strict Sidecar can be reconstructed.
Do not fabricate an alias or metadata binding. Set `artifacts.latestRun=null`, all `control.evidence` fields
to null, `status=BLOCKED`, and `previousStatus=VERIFIED`. Preserve `verification.uiChange=true`; explicitly
set `screenshotPlan` and `screenshotRunId` to null and omit `screenshot-test` only under HCC-014. Separate
blockers must record the Run-ID conflict, missing screenshot binding using the exact marker, and missing
independent final Review.

- [x] **Step 6: Migrate `family-task-v1` at TEST_READY**

Set Base `95c3f4e6422d38f6a8fbfff33dc4e078552b1bc7`, clear the obsolete initial-Git-baseline blocker,
retain `TEST_READY`, and add strict control scopes for the planned FamilyTask production/test paths and
its Bundle. Evidence remains null.

- [x] **Step 7: Migrate `nanobanana-image-v1` as BLOCKED**

Use Git-proven Base `fe39b4de5f02fc7b310bfe25ea8e43b421766787` and Implementation
`57a07397b0836b194d7ad71a282a2891d10995b0`. Set `status=BLOCKED`,
`previousStatus=SPEC_READY`; clear `artifacts.latestRun` because the retained RED report belongs to
Revision 1, while the Manifest is Revision 2. Preserve the old report file and record a blocker requiring
Revision 2 RED/Verify/Review reconstruction. Scope covers the existing NanoBanana, Network, Navigation,
Gradle entry files and its Bundle.
Preserve `verification.uiChange=true`; set `screenshotPlan` and `screenshotRunId` to null and omit
`screenshot-test` only under the HCC-014 BLOCKED declaration exception. The blocker must explicitly name
the missing schema v3 Screenshot Plan/evidence binding in addition to the stale Revision 1 Gate evidence.

- [x] **Step 8: Run repository migration and Doctor tests**

```bash
scripts/harness.sh control-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh doctor
scripts/harness.sh protocol
```

Expected: no active Feature Error; historical DONE Features appear only as `LEGACY_FROZEN` warnings;
the two unverifiable active implementations are explicitly BLOCKED.

- [x] **Step 9: Commit active migration and the authorized declaration correction**

```bash
git add docs/harness/features/codelocator-debug-v1 \
  docs/harness/features/family-hub-ui-v1 \
  docs/harness/features/family-task-v1 \
  docs/harness/features/nanobanana-image-v1 \
  docs/harness/features/harness-control-plane-closure-v1/plan.md \
  scripts/screenshot_validator.py \
  scripts/tests/test_harness_control.py \
  scripts/tests/test_screenshot_validator.py
git commit -m "refactor(harness): migrate active features to strict control"
```

### Task 8: Add CI Transition Enforcement

**Files:**

- Create: `.github/workflows/harness.yml`
- Modify: `scripts/harness_control.py`
- Modify: `scripts/tests/test_harness_control.py`
- Modify: `scripts/harness_scheduler.py`
- Modify: `docs/harness/roles.md`

**Interfaces:**

- Produces `ci-validate --base BASE_SHA --head HEAD_SHA` and a GitHub Actions required-check candidate.

- [x] **Step 1: Add failing Base→Head transition tests**

Create temporary Git commits where both `previousStatus` and `status` are forged, Revision changes without
evidence invalidation, Harness governance files change without a FULL strict Feature, and a valid
Transition passes.

```python
def test_ci_rejects_forged_manifest_transition(self):
    base, head = self.repo.commit_invalid_transition("TEST_READY", "DONE")
    with self.assertRaisesRegex(harness_control.ControlError, "illegal Git transition"):
        harness_control.validate_ci_range(self.repo.path, base, head)
```

- [x] **Step 2: Run CI tests and confirm RED**

Run: `python3 -m unittest scripts.tests.test_harness_control.CiTransitionTest`

Expected: missing CI range validator.

- [x] **Step 3: Implement changed-Manifest and governance ownership checks**

Use `git diff --name-only base..head` to locate Bundle Manifests. Load each version with
`git show COMMIT_SHA:MANIFEST_PATH` and validate actual old→new Transition. If Harness governance paths changed,
require at least one changed strict FULL Harness Feature whose `control.writeScopes` covers every changed
governance path and whose final PR state contains current RED/Verify/Review bindings as applicable.

- [x] **Step 4: Add the Workflow**

Use `actions/checkout` with `fetch-depth: 0`, set up Python without third-party packages, then run:

```bash
scripts/harness.sh protocol
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh ci-validate "$BASE_SHA" "$GITHUB_SHA"
```

For pull requests, set `BASE_SHA` from the PR base SHA; for push, use the event before SHA. A zero SHA
skips range validation but still runs all repository checks.

- [x] **Step 5: Run tests and commit CI**

```bash
python3 -m unittest scripts.tests.test_harness_control.CiTransitionTest
scripts/harness.sh protocol
git diff --check
git add .github/workflows/harness.yml scripts docs/harness/roles.md
git commit -m "ci(harness): enforce control plane gates"
```

### Task 9: Correct The Declared Scope, Then Integrate And Complete The Feature

**Files:**

- Modify: `docs/harness/features/harness-control-plane-closure-v1/manifest.json`
- Modify: `docs/harness/features/harness-control-plane-closure-v1/plan.md`
- Modify: `scripts/tests/test_harness_control.py`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.md`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-scope-red.meta.json`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-verify.md`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/runs/20260727T-control-verify.meta.json`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/reviews/20260727T-control-review.md`
- Create: `docs/harness/features/harness-control-plane-closure-v1/evidence/reviews/20260727T-control-review.meta.json`

**Interfaces:**

- Consumes: all prior tasks, the Task 9 Phase A scope blocker, and the independent Review Agent.
- Produces: a Revision 2 append-only RED scope regression and corrected `control.writeScopes`, followed in
  a later phase by an Integration Commit, PASSED Verify Evidence, APPROVED Review Evidence and DONE
  Manifest.

- [x] **Step 1: Reset Revision 2 and expose the omitted scope with a repository regression**

As a Coordinator revision reset, increment the Feature to Revision 2 at `TEST_READY` with
`previousStatus=SPEC_READY` and Role `harness-maintainer`. Clear `artifacts.latestRun`, all
`control.evidence` references and `provenance.implementationCommit`. Preserve the Revision 1 RED files
byte-for-byte and leave them unreferenced. Add a `RepositoryMigrationTest` that loads this Manifest,
binds the current full HEAD as the candidate `implementationCommit`, and calls the real
`validate_feature_diff`.

- [x] **Step 2: Commit and confirm the focused scope RED**

Commit only the Plan, revision-reset Manifest and failing regression with subject
`test(harness): expose screenshot validator scope gap`. Then run:

```bash
python3 -m unittest \
  scripts.tests.test_harness_control.RepositoryMigrationTest.test_control_plane_feature_scope_covers_current_repository_diff
```

Expected: exit 1 with `scripts/screenshot_validator.py` reported outside `control.writeScopes`. Record
the literal full source commit printed by `git rev-parse HEAD`.

- [x] **Step 3: Record Revision 2 RED and apply the minimal scope correction**

Create the append-only `20260727T-control-scope-red` Markdown and Sidecar with Feature Revision 2, Gate
RED, Status PASSED, the exact focused command/exit/error, and `sourceCommit` equal to the literal failing
test commit. Add the exact canonical `scripts/screenshot_validator.py` path to
`control.writeScopes`; transition the Manifest to `RED_CONFIRMED` with `previousStatus=TEST_READY`, bind
only the new RED Sidecar/Markdown, and keep Verify/Review Evidence and `implementationCommit` null.

- [x] **Step 4: Prove GREEN and commit the scope gate**

Run the focused test, complete Control/Scheduler/Screenshot/Protocol suites, strict target validation and
the Base-to-HEAD diff check. Commit only the new Revision 2 RED files and Manifest with subject
`docs(harness): record revision two scope red gate`. Confirm the two Revision 1 RED files retain their
original SHA-256 hashes.

- [x] **Step 5: Run the complete local regression suite**

```bash
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh protocol
git diff --check 6999153aec63bc3dcf641621451fe892142151cd..HEAD
```

Expected: all Control/Scheduler/Screenshot tests and Protocol pass; diff check emits no output.

- [x] **Step 6: Create the Integration Commit and bind it**

Commit any final integration-only corrections, record the resulting full `git rev-parse HEAD` as
`provenance.implementationCommit`, and transition the Feature from `RED_CONFIRMED` to `IMPLEMENTED`
using the new command with expected Revision 2 and Role `harness-runner`. Commit only the Manifest update.

- [x] **Step 7: Run strict Verify and transition to VERIFIED**

Run:

```bash
scripts/harness.sh verify harness-control-plane-closure-v1 --run-id 20260727T-control-verify
```

Invoke Verify with Run ID `20260727T-control-verify`. Expected: JSON reports PASSED plus the exact Run
Markdown/Sidecar paths listed above. Stage the append-only Evidence,
then run `transition` from IMPLEMENTED to VERIFIED with the printed Sidecar and Role `review`. Commit the
Evidence and Manifest reference without changing `implementationCommit`.

- [x] **Step 8: Request independent Review**

The Reviewer reads Manifest, Plan, Integration Diff, Run Evidence, Control/Scheduler tests and all
applicable Harness Governance checklist items. The Reviewer must use a reviewer ID absent from
`control.implementers`, write only the Review Markdown/Sidecar, and return `APPROVED` or
`CHANGES_REQUIRED` without editing implementation.

- [x] **Step 9: Address findings through the state machine**

If Review returns `CHANGES_REQUIRED`, transition VERIFIED→CHANGES_REQUIRED, fix with new failing tests,
create a new Integration Commit, re-run Verify and request a new independent Review. Do not overwrite the
prior Run or Review files. Repeat until no P1/P2/P3 finding remains.

- [x] **Step 10: Complete and verify final repository state**

With APPROVED Review Metadata, transition VERIFIED→APPROVED and run `complete` from APPROVED→DONE.
Update the Result section with concrete Integration Commit, test counts, Run/Review paths, active migration
summary and remaining legacy warnings.

Run:

```bash
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh protocol
scripts/harness.sh doctor
git diff --check
git status --short --branch
```

Expected: all test suites pass, Protocol has no Error, Doctor contains only documented legacy-frozen
Warnings, diff check is silent, and the worktree contains only the final planned Evidence/Manifest update
before its completion commit.

## Review Rework Implementation

Revision 2 的首次独立 Review 产生 append-only `20260727T-control-review`，Verdict 为
`CHANGES_REQUIRED`。返工不覆盖该 Review 或既有 Run，按以下收敛实现：

1. 从声明 Base 建立 clean integration history，移除历史中曾新增后删除的合成 Sidecar；
   append-only 历史校验本身不放宽。
2. CI 仅为 pre-control active schema-v3 Base 增加一次性迁移分支：Head 必须 strict，保持
   Profile/Revision/Plan/测试选择器，只能保持合法原状态或保守进入 `BLOCKED`，清空 Evidence，
   并对 UI Blocker 使用精确缺截图例外；一般 active 缺 control 继续失败。
3. Verify 在任何 Gate 命令前对账声明 Scope 内的 tracked、dirty 和相关 untracked 内容；只
   允许目标 Manifest 的合法控制转换、持久 CAS 锁和目标 Bundle 新增 Evidence。新 Verify
   Sidecar 使用 schema v2 记录 Commit Tree、检查 Scope 与精确命令条目。
4. Transition 使用持久 per-Manifest 文件锁，在锁内重新读取 expected status/revision，原子
   replace 后 fsync 父目录。首次 `RED_CONFIRMED -> IMPLEMENTED` 和返工
   `CHANGES_REQUIRED -> IMPLEMENTED` 都必须同次绑定当前 HEAD；返工同时清空旧 Verify/Review。
5. Scheduler 的 canonical Role Catalog 同时提供 Stable ID 与 display name；strict validator
   拒绝已声明字段漂移，transition 同步更新二者，legacy 缺 display 仍渐进兼容。

返工完成后使用新的 Run/Review ID 重新 Verify 和独立 Review，由 Coordinator 继续状态机；
本节不预先声明 Gate 通过。

## Revision 3 Final Integrity Rework

最终整分支 Review 暴露的六个 Important gap 已进入本 Revision 的测试先行闭环：required
test class 不再接受全 skipped XML；RED Commit 具有 Base/Implementation ancestry；活动
schema v1/v2 使用原 Legacy Contract；CI 只接受 canonical INTENT 或完整 strict import；Plan
与 Screenshot Plan 成为 Revision-bound Bundle Artifact；Task 覆盖只来自真实 Diff 路径并集。
首次 Implementation 绑定、显式 Manifest 的 `--root` 边界和 Evidence kind 目录也已机械化。

以下 defense-in-depth 项明确保留为后续 hardening debt，不影响本 Revision 的 Gate 语义：

1. Transition 对 Manifest 保留完整 dirfd/inode chain，但 Evidence Sidecar 尚未以同一 descriptor
   生命周期持有；append-only Git history 与 CI Head validation 仍会阻止坏状态进入受保护历史。
2. GitHub Actions 仍使用 reviewed major tags，尚未锁定完整 SHA；若威胁模型包含恶意贡献者，
   还需使用 base-pinned reusable workflow / external required check，避免 proposed branch 自证。

## Rollback

回退本 Feature Integration Commit 和活动 Manifest strict 迁移即可恢复原 Validator、Shell 和
控制状态。新生成的 Run/Review Evidence 不删除；回退后作为未引用历史证据保留。CI Workflow
可与控制模块一并回退，不涉及 Android 数据、依赖或产品行为。

## Result

Revision 1/2 的 scope omission、返工和全部旧 Run/Review 保持 append-only 历史；原执行清单已
按实际完成情况回填。Revision 3 已完成上述 final-integrity 生产实现、回归测试和契约同步，未
覆盖任何历史 Evidence，也未在 Plan 中复制将来的 Run/Review ID 或 Commit hash。当前 Gate、
Integration Commit 以及最新 Run/Review 的唯一权威值始终是 Feature Manifest；后续 Coordinator
状态转换只更新 Manifest 与新增 Evidence，不再回写本 Result 制造第二状态源。
