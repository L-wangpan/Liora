# Android Kotlin MVI Coding Standards Test Plan

## Source

```text
docs/harness/specs/architecture-coding-standards-v1.spec.md
```

Required Test Classes：

```text
无。本 Feature 只修改 Harness Markdown，不新增运行时代码。
```

## Rule Matrix

| Test ID | Spec Rule | 场景 | 测试层级 |
| --- | --- | --- | --- |
| `STANDARDS-TEST-001` | `STD-SOURCE-001` | Baseline 包含官方来源章节和 Android/Kotlin 官方链接 | 文档结构 |
| `STANDARDS-TEST-002` | `STD-RES-001`, `002` | Baseline 与 Checklist 均包含资源、本地化和格式化规则映射 | 文档结构 |
| `STANDARDS-TEST-003` | `STD-CONST-001`, `002` | Baseline 与 Checklist 区分魔法值、局部常量、领域类型及资源 | 文档结构 |
| `STANDARDS-TEST-004` | `STD-KOTLIN-001` | Kotlin 规则覆盖命名、文件、可见性和不可变性 | 文档结构 |
| `STANDARDS-TEST-005` | `STD-MVI-001`, `002` | MVI 规则覆盖 UDF、SSOT、State、Intent、Effect 和 Reducer | 文档结构 |
| `STANDARDS-TEST-006` | `STD-FLOW-001`, `STD-COROUTINE-001` | Flow/Coroutine 规则与官方生命周期和并发建议一致 | 文档结构 |
| `STANDARDS-TEST-007` | `STD-REVIEW-001`, `STD-GOV-001` | Checklist 每个类别引用 Rule ID，并定义 N/A 与例外证据 | 文档结构 |
| `STANDARDS-TEST-008` | 全部 | `scripts/harness.sh protocol` 通过 | Harness |

## Red Expectation

实现前，检查 `docs/harness/review-checklist.md` 以及 Baseline 中的 `RES-*`、`CONST-*`、
`KOTLIN-*` 规则应失败，因为这些产物和 Rule ID 尚不存在。

## Verification Commands

```bash
test -f docs/harness/review-checklist.md
rg -q 'RES-001' docs/harness/architecture/android-architecture.md
rg -q 'CONST-001' docs/harness/architecture/android-architecture.md
rg -q 'KOTLIN-001' docs/harness/architecture/android-architecture.md
rg -q 'MVI-001' docs/harness/review-checklist.md
rg -q 'COROUTINE-001' docs/harness/review-checklist.md
scripts/harness.sh protocol
```

## Not Tested In This Version

1. 不编译 Android 产品代码：本 Feature 不修改运行时文件。
2. 不运行设备测试：规范文档没有设备行为。
3. 不验证外部网页长期可用性；只核对当前采用的是官方 HTTPS URL。
