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
            ),
            FamilyTask(
                id = "preview-task-4",
                title = "陪安安阅读 20 分钟",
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
            ),
            GrowthRecord(
                id = "preview-growth-2",
                title = "连续早睡 7 天",
                type = GrowthRecordType.HABIT,
                date = today.minusDays(4),
            ),
            GrowthRecord(
                id = "preview-growth-3",
                title = "周末自然观察",
                type = GrowthRecordType.FAMILY_ACTIVITY,
                date = today.minusDays(6),
            ),
        ),
    )

    override suspend fun read(): FamilyHubSnapshot = snapshot

    override suspend fun write(snapshot: FamilyHubSnapshot) {
        this.snapshot = snapshot
    }
}
