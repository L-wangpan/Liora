package com.lwangpan.liora.familyhub.domain

import java.time.LocalDate

enum class TaskCategory { HOME, CHILD, WORK, KNOWLEDGE, TOOL }

enum class TaskPriority { HIGH, NORMAL, LOW }

enum class TaskStatus { TODO, DONE }

enum class TaskAttachmentType { IMAGE, VIDEO }

data class TaskAttachment(
    val uri: String,
    val type: TaskAttachmentType,
)

data class FamilyTask(
    val id: String,
    val title: String,
    val category: TaskCategory = TaskCategory.HOME,
    val priority: TaskPriority = TaskPriority.NORMAL,
    val status: TaskStatus = TaskStatus.TODO,
    val dueDate: LocalDate? = null,
    val details: String = "",
    val attachments: List<TaskAttachment> = emptyList(),
    val tags: List<String> = emptyList(),
)

enum class GrowthRecordType { MILESTONE, HABIT, LEARNING, FAMILY_ACTIVITY, REVIEW }

data class GrowthRecord(
    val id: String,
    val title: String,
    val type: GrowthRecordType = GrowthRecordType.MILESTONE,
    val date: LocalDate,
    val details: String = "",
    val attachments: List<TaskAttachment> = emptyList(),
)

data class FamilyHubSnapshot(
    val tasks: List<FamilyTask> = emptyList(),
    val growthRecords: List<GrowthRecord> = emptyList(),
    val taskTags: List<String> = emptyList(),
)

enum class TaskFilter { TODAY, WEEK, ALL }

enum class HubDestination { HOME, PLAN, RECORDS, PROFILE }
