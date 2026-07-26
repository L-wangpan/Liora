package com.lwangpan.liora.familyhub.data

import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalDate

internal class PreviewFamilyHubDataSource(
    today: LocalDate,
) : FamilyHubDataSource {
    private var snapshot = FamilyHubSnapshot(
        tasks = listOf(
            FamilyTask(
                id = "preview-task-1",
                title = "准备周末采购清单",
                category = TaskCategory.HOME,
                priority = TaskPriority.HIGH,
                dueDate = today,
                tags = listOf("家庭", "采购"),
            ),
            FamilyTask(
                id = "preview-task-2",
                title = "缴纳水电费",
                category = TaskCategory.HOME,
                dueDate = today.plusDays(1),
            ),
            FamilyTask(
                id = "preview-task-3",
                title = "预约儿童体检",
                category = TaskCategory.CHILD,
                priority = TaskPriority.HIGH,
                dueDate = today.plusDays(2),
                tags = listOf("孩子", "重要"),
            ),
            FamilyTask(
                id = "preview-task-4",
                title = "亲子阅读 20 分钟",
                category = TaskCategory.CHILD,
                status = TaskStatus.DONE,
                dueDate = today,
            ),
            FamilyTask(
                id = "preview-task-5",
                title = "整理家庭资料",
                category = TaskCategory.KNOWLEDGE,
                status = TaskStatus.DONE,
                dueDate = today,
            ),
        ),
        growthRecords = listOf(
            GrowthRecord(
                id = "preview-growth-1",
                title = "第一次独立读完绘本",
                type = GrowthRecordType.MILESTONE,
                date = today.minusDays(1),
                details = "优优今天自己挑了一本最喜欢的绘本，从第一页认真读到了最后一页。",
            ),
            GrowthRecord(
                id = "preview-growth-2",
                title = "连续早睡 7 天",
                type = GrowthRecordType.HABIT,
                date = today.minusDays(4),
                details = "连续一周在约定时间上床，早晨起床也更轻松了。",
            ),
            GrowthRecord(
                id = "preview-growth-3",
                title = "周末自然观察",
                type = GrowthRecordType.FAMILY_ACTIVITY,
                date = today.minusDays(6),
                details = "在公园里观察树叶、昆虫和光影，把发现画进了自然笔记。",
            ),
        ),
        taskTags = listOf("家庭", "孩子", "重要", "采购", "学习"),
    )

    override suspend fun read(): FamilyHubSnapshot = snapshot

    override suspend fun write(snapshot: FamilyHubSnapshot) {
        this.snapshot = snapshot
    }
}
