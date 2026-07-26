# Harness Screenshot Verification v1 Product Request

## Human Intent

```text
在 Harness 流程的测试环节加入截图验证，避免 UI 元素截断、布局未对齐、重叠和系统栏遮挡。
```

## Scenario

现有 Run Report 可以附带真机截图，但缺少统一场景、设备规格、自动边界断言和独立视觉结论。
截图是否存在、是否覆盖小屏与大字体，以及控件是否越界或错位，都依赖执行者临时判断，不能稳定
阻止 UI 回归进入 Completion Gate。

## MVP Scope

1. UI 变更在 Feature Manifest 中显式声明，并引用 Screenshot Plan。
2. Test Design Gate 强制覆盖紧凑屏和大字体场景。
3. Harness 校验 PNG 尺寸、UIAutomator hierarchy、视口边界、对齐组和重叠组。
4. `screenshot-test` 成为可被 `verify` 调度的标准 Harness Task。
5. Verification Run Report 保存截图证据索引；独立 Review 检查截断、错位、重叠和系统栏遮挡。
6. 非 UI 变更显式声明 `uiChange: false`，不制造截图文件。

## Non-Goals

1. 本版不引入仅适用于 Compose 的 Preview Screenshot Testing。
2. 不自动操作业务流程或替代 UI 自动化用例负责的页面导航。
3. 不把所有临时截图长期保存；只保存 Screenshot Plan 要求的 Gate 证据。
4. 不用像素完全一致替代人工视觉判断。

## Success Criteria

1. 缺截图、缺 hierarchy、尺寸不符、控件越界、未对齐或禁止重叠时，Gate 失败并给出场景定位。
2. UI Feature 缺 Screenshot Plan，或未覆盖紧凑屏与大字体时，protocol/verify 失败。
3. 非 UI Feature 和历史 Manifest 保持兼容。
4. Test Plan、Run Report 与 Review Report 模板都包含截图验证信息。
5. 校验器单元测试、Harness protocol 和独立 Review 通过。

## Assumptions

1. 截图由设备测试、UIAutomator、ADB 或人工导航后采集，Harness 只校验声明的证据。
2. UIAutomator hierarchy 的 `bounds` 是自动边界和对齐检查的稳定输入。
3. 视觉质量仍需独立 Reviewer 查看图片，机器检查不能判断所有排版观感。
