# macOS One-click Setup v1 Final Run Report

## Identity

- Feature ID：`macos-one-click-setup-v1`
- Run ID：`20260726T140108Z-final`
- Feature Revision：1
- Source Commit：`3b26c0ee0ba6cca70409546770987e80dd67e9bb`
- Change Spec：`docs/harness/changes/macos-one-click-setup-v1.change-spec.md`
- Supersedes failed-review source run：`docs/harness/runs/macos-one-click-setup-v1.20260726T134945Z.run.md`
- 完成时间：2026-07-26 14:01:08 UTC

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
- `MACSETUP-T001`：PASS；非 macOS 和未知参数均被拒绝。
- `MACSETUP-T002`：PASS；Fake SDK 安装参数为 `platform-tools`、
  `platforms;android-35`、`build-tools;35.0.0`，且原 `local.properties` 属性被保留。
- `MACSETUP-T003`：PASS；缺 Key 显示“请向仓库维护人索取”，已配置的 sentinel Key
  `sentinel-key-must-not-appear` 被识别但其值不出现在输出中。
- `MACSETUP-T004`：PASS；`--check` 在 brew 不在 PATH 的模拟环境中通过且不改文件、不调用
  安装/构建；`--skip-build` 被实际执行并断言命令日志没有 `gradlew`。
- Harness `protocol`：PASS，11 个 Manifest 与 1 个 UI Feature 结构校验通过。
- Harness `build`：PASS，`BUILD SUCCESSFUL`，208 个 Task up-to-date。
- APK：`app/build/outputs/apk/debug/app-debug.apk`，9,750,614 bytes，SHA-256
  `5f98065613703b1db6fc5ee0c6dda9004c1ee7b396e0b548cd0ba1dea20d948c`。
- Verify 绑定：`Feature verification passed: macos-one-click-setup-v1 @ 3b26c0ee...`。

## Screenshot Evidence

- UI Change：`false`
- Screenshot Plan / Run ID / `screenshot-test`：N/A；本变更没有 Android UI Diff。

## Failures

无。首次独立 Review 的两个 Finding 已由 `3b26c0ee` 修复，本报告只陈述重新执行的证据。
