# Harness Screenshot Verification v1 Architecture Note

## Decision

使用“设备证据 + 标准库校验器 + 独立视觉 Review”的两层模型：PNG 提供实际渲染结果，
UIAutomator XML 提供可机械判断的边界与对齐数据，Reviewer 负责机器无法可靠识别的视觉质量。

## Why

Liora 当前 UI 主要是 XML/View；Compose Preview Screenshot Testing 不能覆盖这些页面。
直接引入第三方渲染框架还会增加 Gradle Plugin、基线维护和渲染差异成本。标准证据格式能立即
覆盖真机布局，并为以后按模块接入渲染器保留统一 Gate。

参考：

- [Android Screenshot Testing](https://developer.android.com/training/testing/ui-tests/screenshot)
- [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator)
- [Compose Preview Screenshot Testing](https://developer.android.com/studio/preview/compose-screenshot-testing)
- [Roborazzi](https://github.com/takahirom/roborazzi)

## Components

1. Feature Manifest：声明是否触达 UI 与 Screenshot Plan 路径。
2. Screenshot Plan：声明 Profile、Scenario、唯一证据文件名与几何断言。
3. Evidence Bundle：以 `evidence.json` 把无符号链接的 Run 目录绑定到 Integration Commit。
4. `screenshot_validator.py`：无第三方依赖地校验结构、完整 PNG 和 hierarchy bounds。
5. Harness Runner：执行 `screenshot-test` 并把结果归档到一份 Run Report。
6. Review Agent：查看实际图片并记录 Visual Layout 结论。

## Trade-offs

1. hierarchy 几何检查能稳定发现越界、错位和重叠，但无法判断颜色、字形和视觉层级。
2. 人工视觉 Review 能补足语义判断，但不可完全机械复现，因此必须绑定截图与 Commit。
3. 本版不做像素基线 Diff，避免动画、字体栅格化和系统版本差异产生大量伪失败。

## Exit Strategy

当某 UI 模块具备稳定的离屏渲染环境时，可增加 renderer/baseline adapter；Screenshot Plan 和
Review Gate 保持不变，迁移无需改写 Feature 工作流。
