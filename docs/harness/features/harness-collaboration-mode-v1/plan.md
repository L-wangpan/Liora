# Harness Collaboration Mode v1 Plan

## Intent

项目短期由单一开发者维护，长期可能转为多人协作。当前 `contractVersion 2` 把独立 Review
机械等同于不同 Git 作者；单人阶段过去只能使用宽泛的 `allowSelfReview` 例外，无法证明 Review
是否来自独立 Agent/独立上下文，也没有为未来多人阶段提供明确的门禁升级路径。

本 Feature 使用 **FULL** Profile，为 Harness 增加仓库级 `SOLO | TEAM` 协作策略。状态机、
Verify、Evidence 和风险分级保持一致；差异只作用于 Review 身份门禁。初始仓库策略为
`SOLO`，以后切换到 `TEAM` 必须通过新的 FULL Harness 治理 Feature。

## Scope

In Scope：

1. 新增 `docs/harness/policy.json`，声明当前仓库 `collaborationMode`；
   `scripts/harness.sh protocol`、doctor 和 CI Head 都必须无条件验证该文件。
2. 扩展 strict `control.contractVersion: 2`，绑定 Feature 的 `collaborationMode` 和非空
   `implementationContexts`。
3. 扩展 Review Sidecar schema v2，记录 `collaborationMode`、`reviewContextId` 和
   `implementationContexts`。
4. `SOLO` 允许 Review Git 作者与实现作者相同，但要求 Review Context 未参与实现；`TEAM`
   同时要求 Git 作者和 Context 独立。
5. 对模式升级、降级、旧 Feature/Evidence 兼容性和模板进行文档化。

Out Of Scope：修改 Android 产品行为、自动识别现实人员、接入外部身份服务、改写既有
append-only Evidence、自动切换到 TEAM。

## Execution Boundaries

`workflow-coordinator` 单写 Manifest；`plan-integrator` 维护本 Plan；`harness-maintainer`
只修改声明的 Harness 协议、模板、控制脚本和测试；`harness-runner` 生成 RED/Verify Evidence；
最终 Review 使用未参与实现的独立上下文。所有变更串行完成，因为控制 shape、Evidence
shape 与测试共享 `scripts/harness_control.py`。

不执行外部写操作，不修改远程 Branch Protection，不执行破坏性数据操作。

## Rules

- `HCM-001`：仓库必须有精确 schema 的 `docs/harness/policy.json`，模式只能为 `SOLO` 或
  `TEAM`。
- `HCM-002`：新建 contractVersion 2 Feature及增加 Revision 时必须绑定当时的仓库模式，并
  声明非空、去重的 `implementationContexts`；同一 Revision 内不可修改，旧活动 Revision
  不因仓库后续切换模式而失效。
- `HCM-003`：Review Sidecar schema v2 必须精确绑定 Feature 模式、Review Context 和实现
  Context；Reviewer Context 不得出现在实现 Context 中。
- `HCM-004`：SOLO 模式允许相同 Git 作者完成实现和 Review，但不允许相同 Context；不再依赖
  `allowSelfReview`；该兼容字段永远不能跳过独立 Context 或 TEAM 作者审查。
- `HCM-005`：TEAM 模式除 Context 独立外，Reviewer Git 作者仍不得属于实现 Git 作者集合。
- `HCM-006`：contractVersion 1、历史 Review Sidecar schema v1 和已 DONE Feature 保持可读，
  不因策略引入而重写或失效。
- `HCM-007`：`SOLO -> TEAM` 只能由 FULL Harness 治理变更完成；`TEAM -> SOLO` 是门禁降级，
  切换 Feature 必须绑定旧 TEAM 模式、记录原因、风险与恢复条件，并经过 TEAM 规则下的 Review。
- `HCM-008`：模式只约束切换后新建或增加 Revision 的 contractVersion 2 Feature；旧 Revision
  使用自身绑定模式验证。

## Architecture And Design

`policy.json` 是仓库当前协作策略的单一事实来源：

```json
{
  "schemaVersion": 1,
  "collaborationMode": "SOLO"
}
```

Feature Manifest 在 `control` 中持久绑定策略快照：

```json
{
  "contractVersion": 2,
  "collaborationMode": "SOLO",
  "implementationContexts": ["implementation-context-id"]
}
```

新 Review 使用 Sidecar schema v2：

```json
{
  "schemaVersion": 2,
  "collaborationMode": "SOLO",
  "reviewContextId": "independent-review-context-id",
  "implementationContexts": ["implementation-context-id"]
}
```

Git 作者用于人员层机械校验，Context ID 用于审查会话隔离校验。Harness 只能校验声明和 Git
绑定一致，不能证明 Context ID 背后的现实真实性；Review Agent 仍需 attestation。

为避免策略切换使历史或活动 Feature 失效，Manifest 绑定的模式始终是该 Revision 的 Evidence
验证依据；仓库当前策略只在新建 contractVersion 2 Feature或 Revision 增加时要求匹配。

## Risks And Compatibility

主要风险是 Context ID 仍属于声明值，不能替代可信身份系统；通过独立 Review Agent 的
attestation、不可覆盖 Evidence 和 Git 作者绑定降低风险。SOLO 放宽的是“不同人员”要求，
不是 Review、Verify 或 Evidence Gate。

`contractVersion 1` 和 Review schema v1 完全兼容。现有仓库没有 contractVersion 2 Feature，
因此不存在活动迁移。长期进入 TEAM 时只需切换 policy 并让后续 Feature 绑定 TEAM，无需迁移
状态机或重写历史证据。

## Test And Verification

| Test ID | Rules | Scenario |
| --- | --- | --- |
| HCM-T001 | HCM-001 | policy 缺失、未知字段、非法模式拒绝；SOLO/TEAM 接受。 |
| HCM-T002 | HCM-002 | v2 缺模式/Context、重复 Context、与当前策略不符的新 Feature 拒绝。 |
| HCM-T003 | HCM-003 | Review schema v2 缺字段、模式不符、Context 集合不符或自审 Context 拒绝。 |
| HCM-T004 | HCM-004 | SOLO 下相同 Git 作者、不同 Context 通过。 |
| HCM-T005 | HCM-005 | TEAM 下相同 Git 作者即使 Context 不同仍拒绝；不同作者和 Context通过。 |
| HCM-T006 | HCM-006 | contractVersion 1、schema v1 Evidence 和历史 DONE 校验不回归。 |
| HCM-T007 | HCM-007/HCM-008 | policy 变化必须由 FULL 治理范围所有；旧 Revision 按绑定模式验证。 |

RED：先添加上述行为测试，确认因 policy/context 能力尚不存在而失败，再记录 RED Evidence。

最终验证命令：

```bash
scripts/harness.sh protocol
scripts/harness.sh control-test
scripts/harness.sh scheduler-test
scripts/harness.sh screenshot-validator-test
scripts/harness.sh doctor
scripts/harness.sh verify harness-collaboration-mode-v1 --run-id <run-id>
```

本 Feature 不改变 UI，Screenshot Evidence 为 N/A。

## Rollback

回退实现提交即可恢复原 contractVersion 2 语义；新 policy 和 schema v2 Review Evidence 保留在
Git 历史中，不改写旧 Evidence。若已产生依赖新字段的活动 Feature，应先将其置为 BLOCKED 或
完成对应兼容迁移，不能静默删除字段。

## Result

Pending。完成后记录 Integration Commit、RED/Verify/Review Evidence 和测试结果。
