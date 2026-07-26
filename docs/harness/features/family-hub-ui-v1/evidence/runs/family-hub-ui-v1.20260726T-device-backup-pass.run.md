# Family Hub UI v1 Device Backup Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `9`
- Implementation Commit: `90fc604a87993a9dd04466750ef4fc6cf18df0bd`
- Run ID: `20260726T-device-backup-pass`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

补齐 Android instrumentation runner，并在真机验证家庭数据与媒体文件的单文件导出和导入恢复。

## Commands

| Command | Result |
| --- | --- |
| 直接安装 `family-hub-debug-androidTest.apk` | PASS |
| `FamilyHubBackupServiceTest.exportAndImportRestoreCompleteSnapshotAndMedia` | PASS |
| `scripts/harness.sh verify family-hub-ui-v1` | PASS |

## Device Result

真机执行 `1` 个测试，`OK (1 test)`。验证内容包括完整快照导出、图片媒体打包、备份导入、
媒体恢复为可访问 `content://` URI，以及任务、成长记录和标签字段保持一致。

## Result

`VERIFIED`
