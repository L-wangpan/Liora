# Family Hub UI v1 Visual Gap Review

## Identity

- Feature: `family-hub-ui-v1`
- Revision: `1`
- Reviewed Commit: `1ad9fa9b2959290e26c8278415c7c5413acf3d48`
- Result: `CHANGES_REQUIRED`

## Findings

1. `P1` 首页实机截图仍呈现两列大卡片与字符图标，和参考稿的三列图标卡片、植物装饰及
   紧凑任务卡片存在明显差异，未满足用户确认的视觉基准。
2. `P1` 任务页与成长页缺少参考稿中的标签、日期图标、重点图标、时间线节点、缩略图和
   悬浮添加按钮，页面视觉语言不一致。
3. `P2` 当前空数据首屏无法验证参考稿的主要 Content 状态，需要提供不污染持久化数据的
   设计预览或可重复测试数据方案。
4. `P2` 项目级 Architecture Baseline 已新增 `RES-001`，现有 UI 仍包含大量硬编码用户文本；
   本轮 UI 改动应避免继续扩大违规面，并迁移所触及文本到 String Resource。

## Architecture Review

MVI、StateFlow、Repository、DataSource 和 Module 边界没有发现需要改变的地方。本轮只允许
修改 Feature Presentation 与 Android Resource，不得把演示数据写入 Repository。

## Required Changes

1. 按用户提供的右图逐屏重构首页、任务页、成长页和底部导航。
2. 使用项目内可追踪资源提供植物装饰与成长缩略图。
3. 保持业务数据和单向数据流不变。
4. 在真机重新截图并归档对照证据。
