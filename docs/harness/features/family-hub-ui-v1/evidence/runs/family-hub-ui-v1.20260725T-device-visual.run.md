# Family Hub UI v1 Device Visual Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Implementation Commit: `ea9b17a817a0b6a7d05c015cda027cb4e6474f9f`
- Run ID: `20260725T-device-visual`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

在已连接真机上安装 Debug APK，通过仅存在于 Debug 构建的预览数据分别打开首页、计划页和
成长页，并与用户提供的三屏目标稿进行逐屏比对。

## Visual Results

1. 首页采用暖白底色、植物装饰、进度任务卡和三列家庭空间入口。
2. 计划页补齐任务分类、重要标识、收藏状态以及右侧日期层级。
3. 成长页使用开放式儿童资料头部、竖向时间线、彩色节点和植物缩略卡片。
4. 有成长记录时隐藏新增悬浮按钮，使页面构图与目标稿一致。
5. 预览数据源和可导出的 Activity 仅在 Debug 构建及显式预览参数下生效，不改变正式数据链路。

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
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
