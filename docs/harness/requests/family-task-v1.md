# FamilyTask v1 Product Request

## Human Intent

Liora 需要先支持家庭任务模块。第一版不做完整任务 App，只建立可测试的任务领域模型
和排序规则，为后续 UI、存储、提醒和协作打基础。

## Family Scenario

家庭成员每天会面对家务、孩子相关事项、工作生活协作和临时提醒。用户需要先看到
“最应该处理”的任务。

## MVP Scope

第一版包含：

1. 定义家庭任务领域模型。
2. 支持任务标题、优先级、状态、分类和截止日期。
3. 支持判断任务是否已逾期。
4. 支持首页任务排序策略。
5. 使用 JVM 单元测试验证核心规则。

## Non-Goals

第一版不包含：

1. 数据库。
2. UI 页面。
3. 通知提醒。
4. 账号和多人同步。
5. 复杂重复任务。

## Success Criteria

1. 任务排序规则有单元测试保护。
2. 逾期判断有单元测试保护。
3. `scripts/harness.sh unit` 通过。
4. `scripts/harness.sh build` 通过。

## Assumptions

1. 日期先使用 `java.time.LocalDate`。
2. v1 只考虑日期，不考虑具体时间点。
3. 排序策略先服务家庭任务首页。
