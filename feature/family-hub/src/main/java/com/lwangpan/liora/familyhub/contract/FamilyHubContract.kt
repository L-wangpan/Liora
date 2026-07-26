package com.lwangpan.liora.familyhub.contract

import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import java.time.LocalDate
import java.time.LocalDateTime

sealed interface FamilyHubUiState {
    data object Loading : FamilyHubUiState
    data class Empty(val destination: HubDestination) : FamilyHubUiState
    data class Content(
        val destination: HubDestination,
        val filter: TaskFilter,
        val tasks: List<FamilyTask>,
        val taskTags: List<String>,
        val visibleTasks: List<FamilyTask>,
        val homeTasks: List<FamilyTask>,
        val growthRecords: List<GrowthRecord>,
        val todayCompleted: Int,
        val todayTotal: Int,
        val selectedCategory: TaskCategory?,
        val isTaskDrawerOpen: Boolean,
    ) : FamilyHubUiState
    data class Error(val message: String) : FamilyHubUiState
}

sealed interface FamilyHubIntent {
    data class SelectDestination(val destination: HubDestination) : FamilyHubIntent
    data class SelectTaskFilter(val filter: TaskFilter) : FamilyHubIntent
    data class SelectTaskCategory(val category: TaskCategory?) : FamilyHubIntent
    data object OpenTaskDrawer : FamilyHubIntent
    data object CloseTaskDrawer : FamilyHubIntent
    data class AddTask(
        val title: String,
        val dueDate: LocalDate,
        val category: TaskCategory,
        val details: String,
        val attachments: List<TaskAttachment>,
        val tags: List<String>,
        val reminderAt: LocalDateTime?,
    ) : FamilyHubIntent
    data class EditTask(
        val id: String,
        val title: String,
        val dueDate: LocalDate,
        val details: String,
        val attachments: List<TaskAttachment>,
        val tags: List<String>,
        val reminderAt: LocalDateTime?,
    ) : FamilyHubIntent
    data class ToggleTask(val id: String) : FamilyHubIntent
    data class DeleteTask(val id: String) : FamilyHubIntent
    data class AddGrowthRecord(
        val title: String,
        val date: LocalDate,
        val type: GrowthRecordType,
        val details: String,
        val attachments: List<TaskAttachment>,
    ) : FamilyHubIntent
    data class EditGrowthRecord(
        val id: String,
        val title: String,
        val date: LocalDate,
        val type: GrowthRecordType,
        val details: String,
        val attachments: List<TaskAttachment>,
    ) : FamilyHubIntent
    data class DeleteGrowthRecord(val id: String) : FamilyHubIntent
    data class ImportSnapshot(val snapshot: FamilyHubSnapshot) : FamilyHubIntent
}

sealed interface FamilyHubEffect {
    data class Message(val text: String) : FamilyHubEffect
}
