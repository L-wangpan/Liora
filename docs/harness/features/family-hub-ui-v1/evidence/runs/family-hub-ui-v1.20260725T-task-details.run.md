# Family Hub UI v1 Task Details Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `2`
- Implementation Commit: `101b6e293a257f0c2a67618b3aef58299868209a`
- Run ID: `20260725T-task-details`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

为每个家庭任务增加二级详情页，并将新增与编辑升级为包含日期、标题、详情、图片和视频的
完整表单。

## Changes

1. 任务领域模型新增详情及图片/视频附件元数据。
2. 任务卡片进入只读详情页，并可切换到共用编辑表单。
3. 新建任务直接进入完整表单，标题和日期必填。
4. 使用系统文档选择器多选图片和视频，持久保存读取 URI 授权。
5. 表单支持附件预览和移除，详情页支持交给系统查看器打开附件。
6. 旧任务 JSON 缺少新增字段时按空详情、空附件无损读取。
7. 保存结果通过 FamilyHub Intent 进入 ViewModel 和 Repository，页面不直接写业务数据。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-task-create.png`
- `docs/harness/screenshots/family-hub-ui-v1-task-detail.png`

## Commands

| Command | Result |
| --- | --- |
| `scripts/harness.sh unit` | PASS |
| `scripts/harness.sh build` | PASS |
| `scripts/harness.sh verify family-hub-ui-v1` | PASS |
| `:feature:family-hub:lintDebug` | PASS |
| `:app:compileDebugAndroidTestKotlin` | PASS |
| `adb install -r app/build/outputs/apk/debug/app-debug.apk` | PASS |
| `git diff --check` | PASS |

## Result

`VERIFIED`
