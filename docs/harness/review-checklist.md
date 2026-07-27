# Liora Code And Harness Review Checklist

本清单是 `docs/harness/architecture/android-architecture.md` 的审查视图。Architecture
Baseline 是规则事实源；本文件不重新定义规则。Review Report 必须覆盖所有适用类别，
每个问题引用 Rule ID 和精确代码位置；不适用类别记录 `N/A` 及一句理由。

Android 类别适用于产品代码 Diff；Harness Governance 类别适用于 `HARNESS.md`、
`docs/harness/**` 和 Harness 脚本 Diff。一个 Review 可同时覆盖两类。

## Review Result Rules

1. 违反 `Required` 规则且无已批准的 Feature Architecture Note 例外：
   `CHANGES_REQUIRED`。
2. 违反 `Recommended` 规则：记录建议；只有造成明确正确性、安全性、可维护性或架构风险时
   才阻塞。
3. 例外必须同时包含理由、影响范围、风险和退出方案；聊天说明不能替代仓库证据。
4. Review 不要求修复未被本次 Diff 触达的全部历史问题，但本次新增违规必须阻塞。

## Scope And Architecture

- [ ] `ANDROID-001`：Android Component 只承担入口或 UI Host 职责，不拥有应用数据。
- [ ] `ANDROID-002`：下层没有泄漏不必要的 Android UI/Context 类型。
- [ ] `ANDROID-003`：配置变化、进程重建和状态恢复语义明确。
- [ ] `ANDROID-004`：没有无理由重复实现 Jetpack 已提供的生命周期、状态保存或后台任务能力。
- [ ] Module 依赖符合 Dependency Matrix，无 Feature 横向依赖、反向依赖或环。
- [ ] Service API 最小稳定，不泄漏 Entity、DTO 或实现框架类型。
- [ ] 新增 Module 已声明 Responsibility、Public API、依赖、Owner 和测试策略。

## Resources And Localization

- [ ] `RES-001`：新增用户可见文本全部通过 String Resource 获取。
- [ ] `RES-002`：默认 `values/strings.xml` 完整，不只在 Locale 目录声明必需文本。
- [ ] `RES-003`：格式化文本使用 Placeholder，数量文本使用 `plurals`，没有拼接可翻译句子。
- [ ] `RES-004`：不可翻译内容和 Translator Context 标注合理。
- [ ] `RES-005`：Resource Name 表达 Feature 与语义，没有 `text1`、`message` 等模糊名称。
- [ ] `RES-006`：日志、协议键和数据库键没有误放进 String Resource。
- [ ] `RES-007`：新增本地化行为具有默认 Locale、回退、格式化或复数的适当验证。

## Constants And Literal Values

- [ ] `CONST-001`：没有散落的业务阈值、超时、重试数、状态码、协议键或持久化键。
- [ ] `CONST-002`：常量位于拥有语义的最小边界，没有全局杂物式 `Constants` 类。
- [ ] `CONST-003`：真正的 Kotlin Constant 使用 `const val` 与 `UPPER_SNAKE_CASE`。
- [ ] `CONST-004`：有限状态、带单位数值和有不变量的字符串使用合适的强类型。
- [ ] `CONST-005`：文本、颜色、尺寸和样式仍由 Android Resource 或 Design System 管理。
- [ ] `CONST-006`：保留的局部字面量语义显然，不影响可配置业务行为。
- [ ] `CONST-007`：名称说明业务含义和单位，而不是复述字面值或类型。

## Kotlin

- [ ] `KOTLIN-001`：Package、类型、Function、Property 与 Constant 命名符合官方约定。
- [ ] `KOTLIN-002`：文件名表达职责，没有无边界的 Utils/Helpers/Common 文件。
- [ ] `KOTLIN-003`：使用最小可见性，跨 Module API 明确且稳定。
- [ ] `KOTLIN-004`：优先不可变数据；Mutable Collection/Flow 没有越过 Owner 边界。
- [ ] `KOTLIN-005`：Scope Function、Extension 和 Operator 使用保持可读。
- [ ] `KOTLIN-006`：生产代码没有未经局部证明与说明的 `!!`。
- [ ] `KOTLIN-007`：Class 和 Function 职责单一，泛化命名具有清晰边界。
- [ ] `KOTLIN-008`：公共 API 不泄漏平台类型、可变实现类型或其他层的类型。

## MVI And UI State

- [ ] `MVI-001`：UI 只发送 Intent/Event，不直接修改 State 或调用 DataSource。
- [ ] `MVI-002`：Intent 名称表达用户或系统意图，不耦合具体控件。
- [ ] `MVI-003`：UI State 是不可变完整快照，具有唯一 Owner 和只读 `StateFlow`。
- [ ] `MVI-004`：Loading/Empty/Content/Error 没有不可表示或矛盾的 Boolean 组合。
- [ ] `MVI-005`：State 不持有 View、Context、可变集合或 Data Layer 实现类型。
- [ ] `MVI-006`：ViewModel 默认处理事件并更新可恢复、可确认的 State；Effect 仅用于无法
  由持久 State 表达的外部动作。
- [ ] `MVI-007`：Effect 例外具有 Architecture Note，完整记录范围、投递风险、验证证据和
  退出方案；Channel/SharedFlow 没有被当作默认架构。
- [ ] `MVI-008`：Reducer 是确定性的纯状态转换，没有 I/O、时间、随机数或 Coroutine。
- [ ] `MVI-009`：关键 State Transition 覆盖成功、失败、边界和适用的重复触发测试。

## Flow And Coroutines

- [ ] `FLOW-001`：持续数据、UI State 和单次异步结果选择了正确 API。
- [ ] `FLOW-002`：UI 收集绑定 Lifecycle。
- [ ] `FLOW-003`：Mutable Flow 被 Owner 封装。
- [ ] `FLOW-004`：共享 Flow 的 Scope、启动、Replay、初始值和无订阅者语义明确。
- [ ] `FLOW-005`：错误没有静默转空，`CancellationException` 没有被吞。
- [ ] `FLOW-006`：Latest、合并、去重和 Backpressure Operator 的取消语义符合业务。
- [ ] `FLOW-007`：数据组合位于 Repository、UseCase 或 ViewModel，不在 UI。
- [ ] `COROUTINE-001`：没有 `GlobalScope` 或无 Owner Scope。
- [ ] `COROUTINE-002`：工作 Scope 与 UI、Application 或持久任务生命周期匹配。
- [ ] `COROUTINE-003`：Dispatcher 可注入、可替换。
- [ ] `COROUTINE-004`：Suspend API 自身主线程安全。
- [ ] `COROUTINE-005`：父 Scope、并行失败传播与 Supervisor 选择有明确语义。
- [ ] `COROUTINE-006`：取消正常传播，框架异常不会泄漏到 UI。
- [ ] `COROUTINE-007`：Coroutine 测试使用受控 Test Dispatcher 与 Test Scheduler。

## Visual Layout And Screenshot

- [ ] UI Diff 的 Manifest 声明 `uiChange: true`、Screenshot Plan，并要求 `screenshot-test`。
- [ ] Screenshot Scenario 覆盖 `compact` 与 `large-font`，以及 Feature Spec 适用的长文本、
  横竖屏、RTL、深色模式和系统栏模式。
- [ ] 每张 PNG 的设备尺寸、density、font scale 与 locale 和 Profile 一致。
- [ ] 每个 Scenario 使用唯一 PNG/XML；`screenshotRunId` 与 `evidence.json` 绑定当前
  Integration Commit，Plan 和证据路径未经过符号链接。
- [ ] 用户可见文本、图标和交互控件无截断、非预期省略或视口越界。
- [ ] 同组元素的边缘、中心线、文本基线和间距符合设计意图，无肉眼可见错位。
- [ ] 无非预期重叠、滚动容器裁切、键盘遮挡或状态栏/导航栏遮挡。
- [ ] `screenshot-test` 的 bounds/aligned/noOverlap 结果与实际图片一致；自动通过没有替代
  Reviewer 查看原图。
- [ ] Screenshot Plan 之外的临时截图未作为冗余 Harness 产物提交。

## Harness Governance

- [ ] Manifest Schema 与 Profile 匹配；schema v3 位于 Feature Bundle 且只引用一个 Plan，
  历史 v1/v2 没有被无理由批量迁移。
- [ ] 新建和活动 schema v3 Manifest 具有 exact strict `control` 字段；历史缺少 `control` 的
  `DONE` Feature 只作为 `LEGACY_FROZEN`，没有继续转换。
- [ ] Root Coordinator 是 Manifest 控制字段的唯一写者；Harness Maintainer、Runner、Reviewer
  和其他 Worker 没有借编排关系越过各自 Role 与 Task Scope。
- [ ] Harness Maintainer 的实现 Scope 精确覆盖 `scripts/harness_control.py` 与
  `.github/workflows/harness.yml`，没有扩张到其他 workflow、任意脚本或 Feature Manifest。
- [ ] Run/Review Markdown 具有同 Stem `.meta.json`，Sidecar 字段、路径、Revision、Commit、
  Gate/Status/Verdict 与 Manifest 引用双向一致，并由 Runner/Reviewer 对应角色生成。
- [ ] schema v3 Plan 章节完整；Manifest、Run、Review、Screenshot Evidence 没有被合入 Plan。
- [ ] 同一 Feature 不同时存在平铺与 Bundle Manifest，Evidence 路径属于当前 Bundle。
- [ ] `FAST` 没有承载源码行为、依赖/版本、权限/安全、持久数据、协议或治理变化。
- [ ] Worker 写权限是 Role 与 Task Scope 的交集；后代 Task 没有越过父 Scope；Scope 使用
  canonical POSIX 拼写，没有通过重复 `/`、`.` 组件或尾随 `/` 绕过受保护路径。
- [ ] `riskLevel`、`externalActions` 和 `destructive` 元数据完整，危险操作遵守运行环境限制。
- [ ] DAG 无未知依赖、重复 ID、dependency/parent cycle 或超深递归。
- [ ] 无依赖可达关系的 Task 不存在 write/write 或 write/read Scope 冲突。
- [ ] `maxWorkers` 是全树共享限制，调度顺序确定，未制造假并行。
- [ ] Join 覆盖所有直接子 Task；Required 失败没有被包装成成功。
- [ ] Retry 只重跑失败分支，已成功独立分支没有被重复执行。
- [ ] Task 结果已 fan-in 为 Gate 聚合证据，没有为每个 Agent 生成低价值文件。
- [ ] Verify 和 Review 绑定唯一 Integration Commit；最终 Reviewer 未参与实现。
- [ ] Reviewer/Implementer 的声明一致性已机械通过；独立 Reviewer 的外部身份真实性已由
  Review attestation 明确承担，没有被写成自动证明。
- [ ] Profile 转换和 Evidence 失效满足机械规则；实际 Diff 是否触发 Profile 升级已进行语义
  Review，没有只依赖 Manifest 自报字段。
- [ ] 多 Reviewer 的 P1/P2 Finding 没有被 Coordinator 降级或遗漏。

## Review Report Minimum Evidence

Review Report 至少记录：

1. 被审查 Feature Revision、Commit 和 Diff 范围。
2. 上述 Android 六个类别与 Harness Governance 类别的 `PASS`、`FINDING` 或 `N/A`。
   UI Diff 还必须记录 Visual Layout And Screenshot 类别。
3. 每个 Finding 的 Severity、Rule ID、文件与行号、影响和最小修复方向。
4. 已批准例外所引用的 Feature Architecture Note。
5. Review Sidecar 的 Reviewer ID、Implementation Participants、Reviewed Commit 与 Report 路径。
6. 最终结论 `APPROVED` 或 `CHANGES_REQUIRED`。
