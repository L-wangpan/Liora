# Family Hub UI v1 Icon And Label Alignment Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Implementation Commit: `5c07b6a1c0010e1a8462cefe327265ffddb536e9`
- Run ID: `20260725T-icon-label-alignment`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

修正底部导航与首页功能卡片中复合 Drawable 带来的图文间距过大和整体重心偏移。

## Changes

1. 底部导航改为独立 `ImageView + TextView` 垂直布局，图文间距固定为 `3dp`。
2. 首页功能卡片改为独立 `ImageView + TextView` 垂直布局，图文间距固定为 `7dp`。
3. 图文组合由父容器统一垂直居中，导航选中态通过父状态传递给图标和文字。
4. 重新安装 Debug APK，并逐页核对四个导航状态与首页五张功能卡片。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-home.png`
- `docs/harness/screenshots/family-hub-ui-v1-plan.png`
- `docs/harness/screenshots/family-hub-ui-v1-growth.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
