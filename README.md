# Liora

Liora 是一个本地 Kotlin Android 项目，定位为家庭成长规划应用。

第一阶段覆盖五个日常方向：家庭任务、孩子成长记录和培养计划、工作记录、实用手机
工具，以及家庭知识库。

## Open

使用 Android Studio 打开：

```text
/Users/maktb/AndroidStudioProjects/Liora
```

项目使用 Kotlin、XML 布局、Android Gradle Plugin 8.7.3、Kotlin Android Plugin
2.0.21 和 `compileSdk 35`。

## Harness

所有人类和 AI 编码 Agent 都从 [HARNESS.md](HARNESS.md) 开始。

- 学习流程：[docs/harness-flow.md](docs/harness-flow.md)
- 产品定位：[docs/product-positioning.md](docs/product-positioning.md)
- Agent 中立协议：[docs/harness/README.md](docs/harness/README.md)
- Android Architecture：[docs/harness/architecture/android-architecture.md](docs/harness/architecture/android-architecture.md)

Gradle 同步后可执行：

```bash
scripts/harness.sh protocol
scripts/harness.sh unit
scripts/harness.sh build
scripts/harness.sh verify family-task-v1
```
