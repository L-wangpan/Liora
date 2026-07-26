# Family Hub UI v1 Backup And Growth Cover Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `8`
- Implementation Commit: `e77dd0d27f57f94c96b75b13f6f008e76e5d06ae`
- Run ID: `20260726T-backup-cover`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

成长时间线优先展示记录首张图片，并增加包含领域数据和媒体文件的本机备份导出、导入与
重启恢复能力。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-backup-restore.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh verify family-hub-ui-v1` | PASS |
| `:feature:family-hub:testDebugUnitTest` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `:app:assembleDebug` | PASS |
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| 真机启动“我的家庭”并截图 | PASS |
| `:feature:family-hub:connectedDebugAndroidTest` | ENVIRONMENT BLOCKED |

## Device Test Limitation

备份媒体往返测试 APK 已成功编译，但目标真机两次拒绝安装测试 APK，返回
`INSTALL_FAILED_USER_RESTRICTED: Install canceled by user`。产品 Debug APK 可正常安装和启动；
该限制不伪装为设备测试通过。

## Result

Harness 必需的 unit/build/verify 门禁均通过；产品包已安装。备份媒体端到端设备自动化测试
等待真机允许 USB 安装测试 APK 后补跑。
