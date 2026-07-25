# CodeLocator Debug v1 Test Plan

## Source

```text
docs/harness/specs/codelocator-debug-v1.spec.md
```

## Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `CL-T01` | `CL-DEBUG-01` | Debug Runtime 解析到 Core SDK | Gradle |
| `CL-T02` | `CL-BOUNDARY-01` | 仅 App Gradle 声明依赖 | 静态检查 |
| `CL-T03` | `CL-RELEASE-01` | Release Runtime 不包含 CodeLocator | Gradle |
| `CL-T04` | `CL-BUILD-01` | 单元测试与 Debug 构建通过 | Harness |

## Not Tested In This Version

IDE 插件与运行中设备的连接需要用户本机安装插件并连接模拟器或真机，无法通过 JVM 测试验证。
