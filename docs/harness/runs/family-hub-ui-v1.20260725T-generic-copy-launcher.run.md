# Family Hub UI v1 Generic Copy And Launcher Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Implementation Commit: `37dcf1fe4ef778fdecca8a2b5c4b9961686c1198`
- Run ID: `20260725T-generic-copy-launcher`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

移除界面预览中的家庭和儿童姓名，并将应用启动器图标替换为与现有自然视觉系统一致的小树苗。

## Changes

1. 动态问候改为“早上好/下午好/晚上好，欢迎回家”。
2. 成长资料改为“孩子 · 6岁”，头像描述同步移除姓名。
3. Debug 预览任务改为“亲子阅读 20 分钟”。
4. Launcher 使用浅鼠尾草绿底、深墨绿色双叶树苗，并提供普通、圆形和 Android 自适应图标。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-home.png`
- `docs/harness/screenshots/family-hub-ui-v1-growth.png`
- `docs/harness/screenshots/family-hub-ui-v1-launcher.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `:app:lintDebug` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
