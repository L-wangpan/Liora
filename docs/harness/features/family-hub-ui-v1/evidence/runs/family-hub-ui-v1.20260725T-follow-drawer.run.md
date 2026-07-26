# Family Hub UI v1 Follow Drawer Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Implementation Commit: `87398f0cb2cbb2b7f6b7b5a8f651914e162b1059`
- Run ID: `20260725T-follow-drawer`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

将汉堡菜单恢复到右上角，并让任务抽屉在侧滑过程中实时跟随手指位置。

## Changes

1. 首页、计划页和成长页的汉堡菜单统一放置在标题栏右上角。
2. 抽屉位移、背景遮罩透明度和主内容轻微位移均由实时拖动进度驱动。
3. 屏幕边缘右滑可打开抽屉；抽屉打开时左滑可跟手关闭。
4. 松手后以 `40%` 展开进度判断打开或关闭，并用 `180ms` 减速动画归位。
5. 拖动过程仅属于临时展示状态，动画归位后才向 MVI 层提交最终打开或关闭 Intent。
6. 保留 Android 全面屏系统手势排除区域，降低边缘返回手势冲突。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-home.png`
- `docs/harness/screenshots/family-hub-ui-v1-task-drawer-half.png`
- `docs/harness/screenshots/family-hub-ui-v1-task-drawer.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
