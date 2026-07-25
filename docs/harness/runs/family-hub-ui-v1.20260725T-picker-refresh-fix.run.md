# Family Hub UI v1 Picker And Refresh Fix Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `3`
- Implementation Commit: `4d966b06ac13a4494d23dad86b42ed077bba89c9`
- Run ID: `20260725T-picker-refresh-fix`
- Device: `2410DPN6CC` (`d571583a`), Android `16`

## Scope

修复媒体选择进入文件列表，以及任务保存后列表没有立即显示新内容的问题。

## Changes

1. 使用 Android Photo Picker 多选图片和视频，打开系统图库缩略图网格。
2. 真机确认 `PICK_IMAGES` 解析到 `com.android.photopicker/.hyper.HyperMainActivity`。
3. Repository 保存时先发布新快照，后台写入失败则恢复旧快照。
4. 新增或编辑任务后进入计划页“全部”筛选，避免日期或分类筛选隐藏刚保存的任务。
5. 新增 Repository 测试覆盖即时发布和写入失败回滚。

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `scripts/harness.sh verify family-hub-ui-v1` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| Photo Picker resolve check | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
