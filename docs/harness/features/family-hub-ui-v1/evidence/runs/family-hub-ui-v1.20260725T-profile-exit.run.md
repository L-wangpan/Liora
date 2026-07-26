# Family Hub UI v1 Profile And Exit Verification

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `4`
- Implementation Commit: `6a073394d42f2971ed32231977e3c82ca6a4abeb`
- Run ID: `20260725T-profile-exit`
- Device: `2410DPN6CC` (`d571583a`)

## Scope

重新设计“我的家庭”页面，并将顶层系统返回和边缘返回调整为连续两次才退出应用。

## Changes

1. 新增家庭小树苗品牌卡和与首页一致的自然渐变视觉。
2. 新增今日完成、全部任务、成长记录三个实时统计。
3. 新增家庭资料、成员管理、通知设置、数据与隐私、关于应用分组入口。
4. 未开放入口提供明确的建设中反馈。
5. 第一次顶层返回提示“再按一次退出应用”，`2000ms` 内第二次返回退出。
6. 抽屉返回优先关闭抽屉并重置退出计数；二级任务页仍优先返回上一级。
7. 退出时间窗口策略由纯 Kotlin 类实现，并覆盖窗口、超时和重置测试。

## Screenshot Evidence

- `docs/harness/screenshots/family-hub-ui-v1-profile.png`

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
