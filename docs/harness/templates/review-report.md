# <Feature> Review Report

## Identity

- Feature ID：
- Review ID：
- Feature Revision：
- Reviewed Commit：
- Planning Artifact：
- Run Report：

## Verdict

APPROVED / CHANGES_REQUIRED

## Findings

无。

每个问题必须包含严重程度，并指向文件、规格规则 ID 或测试 ID。

## Test Gaps

## Visual Layout And Screenshot

- Verdict：PASS / FINDING / N/A
- Reviewed Scenarios：
- Evidence Run ID / Source Commit binding：
- Clipping / truncation：
- Alignment / spacing：
- Overlap / viewport / system bars：
- Automatic check correlation：

## Architecture Notes

## Required Transition

填写 `APPROVED`，或者需要退回的准确状态。

## Metadata Sidecar

在同目录创建同 Stem 的 `<review-id>.meta.json`。Manifest `control.evidence.review` 引用
Sidecar，`artifacts.latestReview` 引用下面 `reportPath` 对应的 Markdown；不得覆盖已有 ID。

```json
{
  "schemaVersion": 2,
  "kind": "review",
  "featureId": "<feature>",
  "revision": 1,
  "reviewId": "<review-id>",
  "verdict": "APPROVED | CHANGES_REQUIRED",
  "reviewerId": "<reviewer-id>",
  "reviewedCommit": "<full-40-character-commit>",
  "implementationParticipants": [
    "<implementer-id>"
  ],
  "collaborationMode": "SOLO | TEAM",
  "reviewContextId": "<independent-review-context-id>",
  "implementationContexts": [
    "<implementation-context-id>"
  ],
  "reportPath": "docs/harness/features/<feature>/evidence/reviews/<review-id>.md"
}
```

Review Agent 必须使用未参与实现的独立 Context，并且是 Review Markdown 与 Sidecar 的唯一
作者。SOLO 允许同一开发者，TEAM 还要求不同 Git 作者。Validator 校验声明一致性；外部
身份与 Context 真实性仍由 Reviewer attestation 承担。
