package com.lwangpan.liora

import org.junit.Assert.assertEquals
import org.junit.Test

class LioraHomePlanTest {
    @Test
    fun modulesDescribeTheFirstProductScope() {
        assertEquals(
            listOf("家庭任务", "孩子成长", "工作记录", "实用工具箱", "家庭知识库"),
            LioraHomePlan.modules.map { it.title },
        )
    }

    @Test
    fun taglineUsesFamilyName() {
        assertEquals("王家 的成长规划中枢", LioraHomePlan.tagline("王家"))
    }

    @Test
    fun taglineFallsBackWhenFamilyNameIsBlank() {
        assertEquals("我的家庭 的成长规划中枢", LioraHomePlan.tagline("   "))
    }
}
