# Family Hub UI v1 Drawer Gesture Fix Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Implementation Commit: `2f743a0ebab159950503f5a6c9179a2fa617184f`
- Run ID: `20260725T-drawer-gesture-fix`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

修正任务抽屉入口位置和全面屏手势冲突，使菜单入口位于左上角并提高右滑打开的可用性。

## Changes

1. 首页、计划页和成长页的汉堡菜单统一移动到标题左侧。
2. 侧滑起始区域从 `24dp` 扩大至 `72dp`，打开距离从 `72dp` 缩短为 `56dp`。
3. Android 10 及以上为最左侧 `32dp` 设置系统手势排除区域。
4. 手势在横向移动达到阈值时触发，不再等待手指抬起。
5. 首页问候精简为“早上好/下午好/晚上好，回家啦”，避免左侧菜单加入后文字截断。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-home.png`
- `docs/harness/screenshots/family-hub-ui-v1-plan.png`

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
