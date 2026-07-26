# Harness Screenshot Verification v1 Fix Independent Review

- Feature revision: 1
- Implementation commit: `faa13d31f5619326d9b9468aefdb7eb5b6221050`
- Full diff: `b8f69c8d82edb8bb1117bed5764afe72277df78a..faa13d31f5619326d9b9468aefdb7eb5b6221050`
- Reverification Run: `docs/harness/runs/harness-screenshot-verification-v1.20260726T072411Z-reverify.run.md`
- Previous Review: `docs/harness/reviews/harness-screenshot-verification-v1.20260726T-independent.review.md`
- Reviewer independence: 本 Reviewer 未参与实现、修复或验证。
- Verdict: `CHANGES_REQUIRED`

## Findings

### P2 — HSV-004：可解压但扫描线不完整的 PNG 仍被接受

- Location: `scripts/screenshot_validator.py:299`
- Status: 前次 truncated PNG Finding 仅部分关闭。
- Impact: 新解析器已检查 Chunk 边界、CRC、IHDR/IDAT/IEND 与 zlib 解压，但只要求解压结果
  非空，没有依据 IHDR 的宽高、bit depth、color type 和 interlace 校验扫描线长度、filter byte
  或像素布局。最小探测构造 320×480 RGBA IHDR、CRC 正确的 chunks，但 IDAT 解压后只有一个
  `0x00` 字节；`_png_size` 仍返回 `(320, 480)`。该文件不是可显示的完整截图，仍能越过自动
  Gate，无法供独立 Reviewer 查看。
- Minimum fix: 完整校验 IHDR 合法组合与解压后的 scanline/filter 布局（含 interlace 语义），
  或使用稳定 PNG decoder 进行实际 decode；增加“CRC 正确且可解压、但像素数据不足/过多、
  filter 非法、IHDR 参数非法”的反例。

### P2 — HSV-007：独立 `validate-plan` 入口仍接受 symlink Plan

- Location: `scripts/screenshot_validator.py:554`
- Related location: `scripts/screenshot_validator.py:66`
- Status: 证据目录和文件 symlink Finding 部分关闭。
- Impact: Manifest 路径通过 `_repo_path`，证据目录、metadata、PNG/XML 也会检查 symlink；但
  `validate-plan` 子命令直接把用户提供的 `args.plan` 传给 `validate_plan/_load_json`，没有调用
  `_repo_path` 或检查 Plan 及其父路径。最小探测把
  `docs/harness/screenshot-plans/x-v1.json` 做成指向仓库内其他位置的 symlink，structure mode
  仍返回成功。这与新 Contract“Plan 与证据路径不得包含或经过符号链接”不一致，也造成
  Manifest 入口和独立 Plan 入口行为漂移。
- Minimum fix: 所有 CLI 入口先用同一安全路径解析器验证 Plan 位于
  `docs/harness/screenshot-plans/` 且整条路径无 symlink；增加 final-file、parent-directory
  symlink 的 `validate-plan` 集成测试。

## Previous Finding Resolution

| Previous Finding | Result | Evidence |
| --- | --- | --- |
| P1 `verify` task-list bypass | `CLOSED` | `verify` 在读取 Feature task 列表前无条件执行 declaration/evidence validation；真实 Shell 集成测试通过 |
| P2 truncated/header-only PNG | `PARTIAL` | 截断、CRC、缺 IDAT/IEND 已拒绝；扫描线完整性仍见 Finding |
| P2 reused/stale evidence | `CLOSED` | Scenario 文件名唯一；`screenshotRunId` 与 `evidence.json` 的 Feature/Run/Commit 机械匹配 |
| P2 symlink prefix escape | `PARTIAL` | Manifest Plan、证据目录、metadata、PNG/XML 已拒绝 symlink；独立 `validate-plan` 仍见 Finding |

## Regression Review

- bounds、aligned、noOverlap 几何语义未改变且现有反例继续通过。
- compact 逻辑宽度与 large-font 最低 font scale 新增机械约束，未发现边界错误。
- 非 UI 与历史 Manifest 兼容保持不变。
- Screenshot Plan 文件名收敛为目录内单文件名，Scenario 重复 PNG/XML 会失败。
- Test Designer、Harness Runner、Harness Maintainer 和 FAST governance Role Scope 未回归。
- Reverification Run 的 Feature revision 与 Implementation Commit 一致。

## Category Results

- Android Scope And Architecture: `N/A`。
- Resources And Localization: `N/A`。
- Constants And Literal Values: `N/A`。
- Kotlin: `N/A`。
- MVI And UI State: `N/A`。
- Flow And Coroutines: `N/A`。
- Visual Layout And Screenshot: `N/A`，本 Feature 为非 UI Harness 变更。
- Harness Governance: `FINDING`，PNG decode 完整性和 Plan symlink 契约仍未完全实施。

## Evidence

- `bash scripts/harness.sh screenshot-validator-test`：15 tests passed。
- `bash scripts/harness.sh scheduler-test`：29 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `git diff --check b8f69c8d82edb8bb1117bed5764afe72277df78a
  faa13d31f5619326d9b9468aefdb7eb5b6221050`：passed。
- 两个只读临时探测分别重现 malformed scanline PNG 和 `validate-plan` symlink Plan 被接受。

