# Family Hub UI v1 Profile Top Spacing Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `5`
- Implementation Commit: `24cd8f596e2b11805c15c5685c202b6cda3c3175`
- Run ID: `20260725T-profile-top-spacing`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

将“我的家庭”页面顶部标题基线与首页、任务页、成长页统一。

## Changes

1. 移除个人页独立的 `34dp` 顶部间距。
2. 改为复用所有顶层页面共同的 `hub_page_top_padding`（`50dp`）。
3. 真机重新安装并更新个人页截图。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-profile.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `scripts/harness.sh verify family-hub-ui-v1` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
