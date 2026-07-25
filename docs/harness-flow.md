# Liora Android Harness Flow

这个项目会作为你学习 Android harness 的第一个工程。这里的 harness 先定义为一套可重复执行的工程验证流：写代码、运行快速测试、构建 APK、再到模拟器或真机上跑 instrumentation 测试。

Liora 的业务定位见 [product-positioning.md](product-positioning.md)。后续每个 harness 练习都尽量围绕真实家庭场景展开，而不是写孤立 demo。

Agent-neutral harness 的唯一入口是根目录 [HARNESS.md](../HARNESS.md)，详细协议见
[harness/README.md](harness/README.md)。协议通过 feature manifest、状态机、角色写入
权限和验证证据完成交接，避免工程绑定某个具体 AI coding agent。

## 0. Project Shape

```text
app/src/main/java/...        Kotlin 应用代码
app/src/test/java/...        JVM 单元测试
app/src/androidTest/java/... Android 设备或模拟器测试
scripts/harness.sh           本地 Harness 命令入口
docs/harness/...             Agent 中立 Harness 协议
docs/harness/features/...    功能工作流状态
```

## 1. First Kotlin App Loop

目标：理解 Android 项目的最小闭环。

1. 打开 `MainActivity.kt`
2. 修改 `activity_main.xml`
3. 在 Android Studio 里运行 app
4. 确认界面可以启动

## 2. Unit Harness

目标：先用最快的 JVM 测试保护纯 Kotlin 逻辑。

```bash
./gradlew testDebugUnitTest
```

当前示例是 `LioraHomePlanTest`，它验证首页模块范围和口号生成规则。以后你写家庭任务排序、孩子计划状态、工作记录筛选、知识库索引时，优先放到这里测。

## 3. Build Harness

目标：确认项目能生成 debug APK。

```bash
./gradlew assembleDebug
```

这一步适合放在每次较大修改之后，保证工程配置没有被改坏。

## 4. Android Harness

目标：在模拟器或真机上验证 Activity 能真实启动。

```bash
./gradlew connectedDebugAndroidTest
```

当前示例是 `MainActivityLaunchTest`，它会启动 `MainActivity` 并确认 Activity 没有立刻关闭。

## 5. Personal Flow

建议你按这个节奏学习：

1. 先写一个很小的 Kotlin 业务模型
2. 给它加一个 `src/test` 单元测试
3. 改 UI 或 Activity
4. 跑 `assembleDebug`
5. 有模拟器时跑 `connectedDebugAndroidTest`

等这个流程熟了，再逐步加入 ViewModel、Repository、Mock、CI、截图测试。

## 6. Feature Gate

`unit` 和 `build` 只能证明项目整体健康，不能证明某个 feature 已完成。Feature
实现进入 `IMPLEMENTED` 后运行：

```bash
scripts/harness.sh verify <feature>
```

它会检查 manifest 状态、implementation commit、必要测试是否实际执行，以及声明的
harness task 是否全部通过。
