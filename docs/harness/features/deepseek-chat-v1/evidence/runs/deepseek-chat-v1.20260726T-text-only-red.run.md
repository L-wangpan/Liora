# DeepSeek Chat v1 Revision 2 RED Run

- Feature revision: 2
- Base commit: `b8f69c8d82edb8bb1117bed5764afe72277df78a`
- Command: `./gradlew :feature:deepseek-chat:testDebugUnitTest --tests 'com.lwangpan.liora.deepseek.DeepSeekRepositoryTest'`
- Result: expected failure
- Evidence: `chatMessageContractHasNoAttachmentField` failed because Revision 1 production model still exposes `imagePath`. All other repository tests passed, isolating the missing text-only Contract behavior.
