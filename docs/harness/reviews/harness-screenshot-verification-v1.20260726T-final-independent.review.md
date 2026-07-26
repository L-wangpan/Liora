# Harness Screenshot Verification v1 Final Independent Review

- Feature revision: 1
- Implementation commit: `a9a4ddd234f7c080bb9e17affdba03cc644bf71f`
- Full diff: `b8f69c8d82edb8bb1117bed5764afe72277df78a..a9a4ddd234f7c080bb9e17affdba03cc644bf71f`
- Verification Run: `docs/harness/runs/harness-screenshot-verification-v1.20260726T073223Z-final-verify.run.md`
- Reviewer independence: 本 Reviewer 未参与实现、修复或验证。
- Verdict: `APPROVED`

## Findings

无未解决 P1、P2 或 P3 Finding。

## Final Fix Verification

| Check | Result |
| --- | --- |
| PNG IHDR 合法组合 | `PASS` |
| PNG 解压扫描线精确长度 | `PASS`，过短/过长均拒绝 |
| 每行 PNG Filter Byte 为 0..4 | `PASS`，非法值拒绝 |
| CRC、IDAT、IEND 与 zlib 完整结束 | `PASS` |
| `validate-plan` final-file symlink | `PASS`，拒绝 |
| `validate-plan` parent-directory symlink | `PASS`，拒绝 |

定向探测构造 2×2 RGBA PNG：仅一个解压字节时返回 `scanline data length is invalid`；
完整长度但首行 Filter 为 5 时返回 `invalid filter byte`。Plan 最终文件和父目录分别做成
symlink 时均返回非零，独立 CLI 与 Manifest 入口的路径规则现已一致。

## Previous Finding Resolution

| Previous Finding | Result |
| --- | --- |
| P1 Feature 自删 task 绕过 `verify` | `CLOSED` |
| P2 截断/损坏/扫描线不完整 PNG | `CLOSED` |
| P2 Scenario 复用或陈旧证据 | `CLOSED` |
| P2 Run/Commit binding | `CLOSED` |
| P2 Plan/证据目录/metadata/PNG/XML symlink | `CLOSED` |

## Regression Review

- `verify` 在信任 Feature task list 前执行 Screenshot declaration/evidence validation。
- Scenario PNG/XML 文件名唯一，`evidence.json` 精确绑定 Feature、Run ID 与 Implementation
  Commit。
- compact 逻辑宽度、large-font scale、PNG 尺寸、hierarchy viewport、aligned 与 noOverlap
  规则保持有效。
- Test Designer、Harness Runner、Harness Maintainer 与 FAST protected path 权限未回归。
- 历史 v1、未声明新字段的 v2 和 `uiChange: false` Feature 保持兼容。
- 本 Feature 不含 Android UI Diff，因此没有待人工查看的 Scenario 图片。

## Category Results

- Android Scope And Architecture: `N/A`，未修改 Android 产品实现。
- Resources And Localization: `N/A`。
- Constants And Literal Values: `N/A`。
- Kotlin: `N/A`。
- MVI And UI State: `N/A`。
- Flow And Coroutines: `N/A`。
- Visual Layout And Screenshot: `N/A`，Manifest 明确 `uiChange: false`。
- Harness Governance: `PASS`。
- Review independence: `PASS`。

## Evidence

- `bash scripts/harness.sh screenshot-validator-test`：17 tests passed。
- `bash scripts/harness.sh scheduler-test`：29 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `git diff --check b8f69c8d82edb8bb1117bed5764afe72277df78a
  a9a4ddd234f7c080bb9e17affdba03cc644bf71f`：passed。
- Final Verification Run 的 Feature revision、Implementation Commit 与本 Review 输入一致。

## Conclusion

两轮 Review 的全部 Finding 已关闭，修复未引入新的阻塞问题。该 Implementation Commit
满足 Screenshot Verification Feature 的独立 Review Gate，结论为 `APPROVED`。

