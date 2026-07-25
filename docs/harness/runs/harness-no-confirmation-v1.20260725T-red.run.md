# Harness No Confirmation v1 RED Run

- Feature revision: 1
- Base commit: `d282035e90c25c289139ed91615fd906998e043c`
- Command: `bash scripts/harness.sh protocol`
- Exit code: 1
- Result: expected RED

失败信息为 `execution.approval must be an object`，证明当前协议仍强制确认 Envelope，与本
Feature 要移除的行为一致。
