# Harness Screenshot Verification v1 Independent Review

- Feature revision: 1
- Implementation commit: `ba5176216c9a04a5bb2c8c966f4d94caf1640e3b`
- Diff: `b8f69c8d82edb8bb1117bed5764afe72277df78a..ba5176216c9a04a5bb2c8c966f4d94caf1640e3b`
- Verification Run: `docs/harness/runs/harness-screenshot-verification-v1.20260726T070415Z-verify.run.md`
- Reviewer independence: 本 Reviewer 未参与实现或验证。
- Verdict: `CHANGES_REQUIRED`

## Findings

### P1 — HSV-001/005：`verify` 可通过自删任务绕过整个截图 Gate

- Location: `scripts/harness.sh:110`
- Related location: `scripts/harness.sh:142`
- Impact: `run_verify` 只执行 Manifest 自己列出的 `requiredHarnessTasks`，在进入该循环前不调用
  Screenshot Manifest validator。因此一个 `uiChange: true` 的 Manifest 可以同时设置
  `screenshotPlan: null`、`requiredHarnessTasks: []`，随后 `verify` 不运行 `protocol` 或
  `screenshot-test`，仍输出 `Feature verification passed`。临时 Git 副本已以指定提交重现，
  exit code 为 0。这违反“UI Feature 缺 Plan 时 protocol/verify 失败”，并允许 UI 改动无任何
  截图证据进入 VERIFIED。
- Minimum fix: `run_verify` 在信任 task 列表前必须无条件执行 Screenshot Manifest declaration
  校验；`uiChange: true` 时机械要求 Plan 与 `screenshot-test`，再执行证据校验。增加真实
  `scripts/harness.sh verify` 集成测试，覆盖 UI Feature 删除 protocol/screenshot-test 的场景。

### P2 — HSV-004/006：24 字节截断文件会被当成有效 PNG

- Location: `scripts/screenshot_validator.py:203`
- Related location: `scripts/tests/test_screenshot_validator.py:13`
- Impact: `_png_size` 只读取签名和 IHDR 宽高，不检查完整 chunk、CRC、IDAT 或 IEND。当前测试
  helper 生成的正向“PNG”本身就是不可解码的截断 header。定向探测证明该文件能通过完整
  evidence mode。自动 Gate 因而可能把无法由独立 Reviewer 打开的图片标为通过。
- Minimum fix: 使用可验证完整 PNG 结构的标准库解析逻辑，至少检查 chunk 边界、IHDR 唯一性、
  CRC、IDAT 和 IEND，并将正向 fixture 改成可解码图片；增加 truncated/corrupt PNG 反例。

### P2 — HSV-003/007：不同响应式 Scenario 可复用同一份旧证据

- Location: `scripts/screenshot_validator.py:339`
- Related locations: `scripts/screenshot_validator.py:349`,
  `docs/harness/templates/screenshot-plan.json:31`
- Impact: validator 只检查 Profile 被 Scenario 引用，不要求 Scenario 的 screenshot/hierarchy
  路径唯一，也不把路径中的 run ID 或证据来源绑定当前 Integration Commit。定向探测让
  compact 与 large-font 两个 Profile 指向同一 PNG/XML，完整 evidence validation 仍通过。
  同理 Plan 可以长期引用前一次提交的旧 Run 目录。这使“大字体与紧凑屏均有实际证据”的覆盖
  可被一份截图满足。
- Minimum fix: 拒绝跨 Scenario 重复的 PNG/hierarchy 路径；在 Plan/验证命令中传入不可复用
  run ID 和 implementation commit，并验证证据目录及 Run Report 索引绑定它们。增加重复路径
  与 stale-run 反例。

### P2 — HSV-004/007：符号链接可把证据物理位置移出 Feature 目录

- Location: `scripts/screenshot_validator.py:63`
- Impact: `_repo_path` 只要求解析后仍位于仓库根，没有要求解析后仍位于
  `docs/harness/screenshots/<feature>/`。定向探测把该 Feature 证据目录做成指向仓库内另一目录
  的 symlink，structure 和 evidence validation 均通过。Harness Runner 的词法 Role Scope
  也可能因此把采集写入重定向到其 Role 外文件。
- Minimum fix: 将 resolved path 与 resolved allowed-prefix 比较，并拒绝路径链中的 symlink，
  或在安全创建的真实目录上使用 `openat`/no-follow 语义；为 Plan 与 PNG/XML 增加仓库内
  symlink escape 测试。

## Category Results

- Scope And Architecture: `N/A`，未修改 Android 产品架构。
- Resources And Localization: `N/A`。
- Constants And Literal Values: `N/A`。
- Kotlin: `N/A`。
- MVI And UI State: `N/A`。
- Flow And Coroutines: `N/A`。
- Visual Layout And Screenshot: `N/A`，本 Feature 为 `uiChange: false`；未产生 UI Diff。
- Harness Governance: `FINDING`，见 Verify bypass 与证据完整性/路径 Finding。

## Passed Checks

- bounds 正面积及 viewport 边界比较正确，right/bottom 等于视口边缘允许。
- aligned 使用组内最大最小轴值差；left/right/top/bottom/centerX/centerY 与 tolerance 语义正确。
- noOverlap 使用正面积交集，边缘接触不误报；组内两两组合正确。
- 缺失/重复 resource ID、未知 Check、重复 Profile/Scenario ID 和未使用 Profile 会失败。
- Test Designer、Harness Runner、Harness Maintainer 与 FAST protected path 接线保持 Feature-bound。
- 历史 v1 与非 UI Manifest 保持兼容；本提交没有批量改写历史 Manifest/Run/Review。

## Evidence

- `bash scripts/harness.sh screenshot-validator-test`：8 tests passed。
- `bash scripts/harness.sh scheduler-test`：29 tests passed。
- `bash scripts/harness.sh protocol`：passed。
- `git diff --check b8f69c8d82edb8bb1117bed5764afe72277df78a
  ba5176216c9a04a5bb2c8c966f4d94caf1640e3b`：passed。
- 三个临时探测分别重现 Verify task-list bypass、截断/重复证据通过、symlink prefix escape。

