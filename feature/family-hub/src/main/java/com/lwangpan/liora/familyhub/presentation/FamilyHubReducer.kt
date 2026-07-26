package com.lwangpan.liora.familyhub.presentation

import com.lwangpan.liora.familyhub.contract.FamilyHubUiState
import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalDate

object FamilyHubReducer {
    fun content(
        snapshot: FamilyHubSnapshot,
        destination: HubDestination,
        filter: TaskFilter,
        today: LocalDate,
        selectedCategory: TaskCategory? = null,
        isTaskDrawerOpen: Boolean = false,
    ): FamilyHubUiState.Content {
        val todayTasks = snapshot.tasks.filter { it.dueDate == today }
        val dateFilteredTasks = FamilyHubRules.filterTasks(snapshot.tasks, filter, today)
        return FamilyHubUiState.Content(
            destination = destination,
            filter = filter,
            tasks = snapshot.tasks,
            taskTags = snapshot.taskTags,
            visibleTasks = dateFilteredTasks.filter { selectedCategory == null || it.category == selectedCategory },
            homeTasks = FamilyHubRules.sortedTasks(todayTasks, today).take(3),
            growthRecords = FamilyHubRules.sortedGrowth(snapshot.growthRecords),
            todayCompleted = todayTasks.count { it.status == TaskStatus.DONE },
            todayTotal = todayTasks.size,
            selectedCategory = selectedCategory,
            isTaskDrawerOpen = isTaskDrawerOpen,
        )
    }
}
