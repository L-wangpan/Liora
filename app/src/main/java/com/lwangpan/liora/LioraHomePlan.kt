package com.lwangpan.liora

data class HomeModule(
    val title: String,
    val description: String,
)

object LioraHomePlan {
    val modules: List<HomeModule> = listOf(
        HomeModule(
            title = "家庭任务",
            description = "安排日常家务、家庭协作和重要提醒。",
        ),
        HomeModule(
            title = "孩子成长",
            description = "记录成长瞬间，规划培养目标和习惯养成。",
        ),
        HomeModule(
            title = "工作记录",
            description = "沉淀工作日志、复盘、项目进展和行动项。",
        ),
        HomeModule(
            title = "实用工具箱",
            description = "收纳手机上高频使用的小工具和家庭计算器。",
        ),
        HomeModule(
            title = "家庭知识库",
            description = "搭建可持续更新的家庭文档、经验和资料库。",
        ),
    )

    fun tagline(familyName: String = "我的家庭"): String {
        val cleanName = familyName.trim().ifEmpty { "我的家庭" }
        return "$cleanName 的成长规划中枢"
    }
}
