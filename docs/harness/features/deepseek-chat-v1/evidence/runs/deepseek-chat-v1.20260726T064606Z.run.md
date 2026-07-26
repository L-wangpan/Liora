# DeepSeek Chat v1 Verification Run

- Feature revision: 1
- Integration commit: `b8f69c8d82edb8bb1117bed5764afe72277df78a`
- Run ID: `20260726T064606Z`
- Verdict: PASS

## Automated Evidence

1. `scripts/harness.sh protocol`: passed.
2. `scripts/harness.sh unit`: passed, including DeepSeek reducer, repository, SSE parser and Core Network stream tests.
3. `scripts/harness.sh build`: passed for the app and all library modules.
4. `scripts/harness.sh verify deepseek-chat-v1`: passed and bound to the Integration Commit above.
5. `git diff --check`: passed.
6. Tracked-source secret scan for `sk-` credentials: no matches.

## Device Evidence

Debug APK installed with `adb install -r` on connected Android device `2410DPN6CC`. Navigation from Family Hub → 实用工具 → DeepSeek 助手 succeeded. UIAutomator and screenshot inspection confirmed system-bar Insets, toolbar alignment, welcome content, history affordance, suggestions and bottom composer are visible without overlap on a 1080 × 2400 display.

No live DeepSeek message was sent during verification, avoiding an unrequested billable external API call. Network protocol behavior is covered by the official Contract review and deterministic stream tests.

## Known Constraint

DeepSeek Chat Completion currently accepts text content only. Selected images are copied to private app storage and remain visible in local history, while only accompanying text is sent to DeepSeek; the UI communicates this limitation.
