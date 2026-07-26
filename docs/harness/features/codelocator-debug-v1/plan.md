# CodeLocator Debug v1 Plan

## Intent

此 Plan 由 schema 1 Feature 的规划产物无损聚合而成。原 Workflow
Profile 为 `FULL`，迁移不改变 Feature 行为、状态或历史结论。

### Migrated Product Request

#### Human Intent

```text
在 Liora 项目中集成 bytedance/CodeLocator。
```

#### Developer Scenario

开发者运行 Debug App 后，可以通过 Android Studio 的 CodeLocator 插件查看 Activity、
View 层级、文件和运行时信息，同时 Release 产物不携带调试 SDK。

#### MVP Scope

1. 在 App 装配层接入 CodeLocator AndroidX Core SDK。
2. 依赖仅进入 Debug 变体。
3. 验证 Debug 构建成功且 Release Runtime Classpath 不包含 CodeLocator。

#### Non-Goals

1. 不自动安装 Android Studio IDE 插件。
2. 不集成依赖 Lancet 的代码跳转和字节码插桩能力。
3. 不在业务 Feature 中引用 CodeLocator API。

#### Success Criteria

1. Debug Runtime Classpath 包含 `codelocator-core:2.0.4`。
2. Release Runtime Classpath 不包含任何 CodeLocator 组件。
3. 单元测试和 Debug 构建通过。

#### Assumptions

1. 开发者在 Android Studio 插件市场单独安装 CodeLocator IDE 插件。
2. 官方 Core SDK 的自动初始化足以提供基础能力。

## Scope

范围和非目标以“Intent”中的迁移规划内容及“Rules”中的稳定规则为准。本次结构迁移只将
这些内容收敛到一个 Plan，没有扩大原 Feature Scope。

## Execution Boundaries

原 Feature 状态为 `IMPLEMENTED`，当前 Role 为 `harness-runner`。旧 DAG 是
历史授权快照，不应作为 schema v3 的当前写权限继续生效，因此新 Manifest 使用
`execution: null`，快照完整保留如下：

历史 Manifest 未声明 Execution DAG。

## Rules

### Migrated Feature Spec

#### Source

```text
docs/harness/features/codelocator-debug-v1/plan.md
```

#### Rules

1. `CL-DEBUG-01`：`codelocator-core:2.0.4` 只能声明为 `debugImplementation`。
2. `CL-BOUNDARY-01`：依赖只能位于 `:app`，Feature 不得直接依赖调试 SDK。
3. `CL-RELEASE-01`：Release Runtime Classpath 不得解析出 CodeLocator。
4. `CL-BUILD-01`：集成后 JVM 测试和 Debug 构建必须通过。

#### Android Integration

使用 Maven Central 发布的 AndroidX Core SDK。其 `RestrictionBypass` 传递依赖来自 JitPack，
因此统一依赖管理只允许 JitPack 提供 `com.github.ChickenHook` group，避免扩大仓库解析面。
根据官方文档，基础能力不需要显式初始化。本版本不应用 Lancet 插件，避免在没有
AGP 8.7.3 兼容证据时引入旧式字节码转换链。

#### Out Of Scope

1. IDE 插件安装。
2. Lancet 代码定位模块。
3. Release 调试能力。

## Architecture And Design

### Migrated Architecture Note

#### Decision

1. CodeLocator 是开发期 Foundation Tool，只允许由 App Composition Root 装配。
2. 使用 `debugImplementation` 保证依赖不传播到 Release。
3. 业务 Feature 不感知 CodeLocator，不改变 MVI、Repository 或 Service Contract。
4. 暂不集成 Lancet；如果未来需要代码跳转能力，必须单独验证 AGP 兼容性并建立新 Feature。

#### Consequences

Debug 构建会增加少量体积和依赖解析时间，但 Release 构建与业务模块依赖图保持不变。

#### Baseline Exceptions

无。

## Risks And Compatibility

迁移保持 `featureId`、Profile、Revision、状态、Provenance、Verification 和 Blocker 语义。
所有旧规划内容保存在本 Plan，全部 Gate Evidence 独立搬迁且不覆盖。旧路径可通过 Git
历史追溯。进行中或控制状态异常的 Feature 仍保持原状态，不在迁移中补造证据。

## Test And Verification

### Migrated Test Plan

#### Source

```text
docs/harness/features/codelocator-debug-v1/plan.md
```

#### Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `CL-T01` | `CL-DEBUG-01` | Debug Runtime 解析到 Core SDK | Gradle |
| `CL-T02` | `CL-BOUNDARY-01` | 仅 App Gradle 声明依赖 | 静态检查 |
| `CL-T03` | `CL-RELEASE-01` | Release Runtime 不包含 CodeLocator | Gradle |
| `CL-T04` | `CL-BUILD-01` | 单元测试与 Debug 构建通过 | Harness |

#### Not Tested In This Version

IDE 插件与运行中设备的连接需要用户本机安装插件并连接模拟器或真机，无法通过 JVM 测试验证。

结构迁移额外由 `harness-all-feature-migration-v1` 的守恒检查、Protocol 和适用的 Screenshot
Validator 覆盖。

## Rollback

回退全量迁移 Commit 可恢复原 Manifest、规划和 Evidence 路径；不涉及 Android 数据。

## Result

迁移时保留状态 `IMPLEMENTED`、Revision `1`。最新 Run 和 Review
引用以 Bundle Manifest 为准；本段不改变原 Feature 的完成结论。
