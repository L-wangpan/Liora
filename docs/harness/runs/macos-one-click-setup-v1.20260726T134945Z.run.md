# macOS One-click Setup v1 Run Report

## Identity

- Feature ID：`macos-one-click-setup-v1`
- Run ID：`20260726T134945Z`
- Feature Revision：1
- Source Commit：`f631d412a8b3ec2b378404805a7deefccab2abf8`
- Change Spec：`docs/harness/changes/macos-one-click-setup-v1.change-spec.md`
- 开始时间：2026-07-26 13:49:40 UTC
- 完成时间：2026-07-26 13:49:45 UTC

## Gate

- Gate：VERIFY
- Status：PASSED

## Commands

```bash
bash -n scripts/setup-macos.sh scripts/tests/test_setup_macos.sh
bash scripts/tests/test_setup_macos.sh
scripts/harness.sh verify macos-one-click-setup-v1
```

## Evidence

- Shell 语法检查：PASS。
- `MACSETUP-T001` 至 `MACSETUP-T004`：PASS，输出 `setup-macos tests passed.`。
- 测试使用隔离临时目录与 Fake Homebrew/sdkmanager，不执行真实软件安装；验证非 macOS
  拒绝、SDK 包参数、原属性保留、缺 Key 提示、Key 不回显、`--check` 零写入和跳过构建。
- Harness `protocol`：PASS，11 个 Manifest 与 1 个 UI Feature 结构校验通过。
- Harness `build`：PASS，`BUILD SUCCESSFUL`，208 个 Task（50 executed，158 up-to-date）。
- APK：`app/build/outputs/apk/debug/app-debug.apk`，9,750,614 bytes，SHA-256
  `5f98065613703b1db6fc5ee0c6dda9004c1ee7b396e0b548cd0ba1dea20d948c`。
- Verify 绑定：`Feature verification passed: macos-one-click-setup-v1 @ f631d412...`。

## Screenshot Evidence

- UI Change：`false`
- Screenshot Plan：N/A
- Screenshot Run ID / Source Commit：N/A
- `screenshot-test`：N/A；本变更仅涉及命令行开发工具与文档，不修改 Android UI。

## Failures

无。
