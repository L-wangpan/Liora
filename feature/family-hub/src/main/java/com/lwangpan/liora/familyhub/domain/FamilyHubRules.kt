package com.lwangpan.liora.familyhub.domain

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.TemporalAdjusters

object FamilyHubRules {
    fun isValidTitle(title: String): Boolean = title.trim().isNotEmpty()

    fun normalizedTags(tags: List<String>): List<String> = tags
        .map(String::trim)
        .filter(String::isNotEmpty)
        .distinctBy(String::lowercase)

    fun mergeSnapshots(local: FamilyHubSnapshot, imported: FamilyHubSnapshot): FamilyHubSnapshot =
        FamilyHubSnapshot(
            tasks = local.tasks + imported.tasks.filter { candidate -> local.tasks.none { it.id == candidate.id } },
            growthRecords = local.growthRecords + imported.growthRecords.filter { candidate ->
                local.growthRecords.none { it.id == candidate.id }
            },
            taskTags = normalizedTags(local.taskTags + imported.taskTags + imported.tasks.flatMap { it.tags }),
        )

    fun futureReminderTasks(tasks: List<FamilyTask>, now: LocalDateTime): List<FamilyTask> =
        tasks.filter { it.reminderAt?.isAfter(now) == true }

    fun sortedTasks(tasks: List<FamilyTask>, today: LocalDate): List<FamilyTask> =
        tasks.sortedWith(
            compareBy<FamilyTask> { it.status == TaskStatus.DONE }
                .thenBy { task ->
                    !(task.status == TaskStatus.TODO && task.dueDate?.isBefore(today) == true)
                }
                .thenBy { it.priority.sortOrder }
                .thenBy { it.dueDate == null }
                .thenBy { it.dueDate }
                .thenBy { it.id },
        )

    fun filterTasks(
        tasks: List<FamilyTask>,
        filter: TaskFilter,
        today: LocalDate,
    ): List<FamilyTask> {
        val weekEnd = today.with(TemporalAdjusters.nextOrSame(DayOfWeek.SUNDAY))
        return when (filter) {
            TaskFilter.TODAY -> tasks.filter { it.dueDate == today }
            TaskFilter.WEEK -> tasks.filter {
                it.dueDate != null && !it.dueDate.isBefore(today) && !it.dueDate.isAfter(weekEnd)
            }
            TaskFilter.ALL -> tasks
        }
            .let { sortedTasks(it, today) }
    }

    fun sortedGrowth(records: List<GrowthRecord>): List<GrowthRecord> =
        records.sortedWith(compareByDescending<GrowthRecord> { it.date }.thenBy { it.id })

    private val TaskPriority.sortOrder: Int
        get() = when (this) {
            TaskPriority.HIGH -> 0
            TaskPriority.NORMAL -> 1
            TaskPriority.LOW -> 2
        }
}
