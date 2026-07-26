package com.lwangpan.liora.familyhub.presentation

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.lwangpan.liora.familyhub.contract.FamilyHubEffect
import com.lwangpan.liora.familyhub.contract.FamilyHubIntent
import com.lwangpan.liora.familyhub.contract.FamilyHubUiState
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskStatus
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import java.time.Clock
import java.time.LocalDate
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class FamilyHubViewModel(
    private val repository: FamilyHubRepository,
    private val clock: Clock,
) : ViewModel() {
    private val mutableState = MutableStateFlow<FamilyHubUiState>(FamilyHubUiState.Loading)
    val state: StateFlow<FamilyHubUiState> = mutableState.asStateFlow()

    private val mutableEffects = MutableSharedFlow<FamilyHubEffect>(extraBufferCapacity = 1)
    val effects: SharedFlow<FamilyHubEffect> = mutableEffects.asSharedFlow()

    private var destination = HubDestination.HOME
    private var filter = TaskFilter.TODAY
    private var selectedCategory: TaskCategory? = null
    private var isTaskDrawerOpen = false
    private var snapshot = FamilyHubSnapshot()

    init {
        viewModelScope.launch {
            try {
                repository.load()
                repository.observe().collect {
                    snapshot = it
                    render()
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                mutableState.value = FamilyHubUiState.Error("暂时无法读取家庭数据")
            }
        }
    }

    fun accept(intent: FamilyHubIntent) {
        when (intent) {
            is FamilyHubIntent.SelectDestination -> {
                destination = intent.destination
                render()
            }
            is FamilyHubIntent.SelectTaskFilter -> {
                destination = HubDestination.PLAN
                filter = intent.filter
                selectedCategory = null
                isTaskDrawerOpen = false
                render()
            }
            is FamilyHubIntent.SelectTaskCategory -> {
                destination = HubDestination.PLAN
                filter = TaskFilter.ALL
                selectedCategory = intent.category
                isTaskDrawerOpen = false
                render()
            }
            FamilyHubIntent.OpenTaskDrawer -> {
                isTaskDrawerOpen = true
                render()
            }
            FamilyHubIntent.CloseTaskDrawer -> {
                isTaskDrawerOpen = false
                render()
            }
            is FamilyHubIntent.AddTask -> addTask(
                intent.title,
                intent.dueDate,
                intent.category,
                intent.details,
                intent.attachments,
                intent.tags,
                intent.reminderAt,
            )
            is FamilyHubIntent.EditTask -> editTask(
                intent.id,
                intent.title,
                intent.dueDate,
                intent.details,
                intent.attachments,
                intent.tags,
                intent.reminderAt,
            )
            is FamilyHubIntent.ToggleTask -> updateSnapshot {
                copy(tasks = tasks.map { task ->
                    if (task.id == intent.id) {
                        task.copy(status = if (task.status == TaskStatus.TODO) TaskStatus.DONE else TaskStatus.TODO)
                    } else task
                })
            }
            is FamilyHubIntent.DeleteTask -> updateSnapshot(
                successMessage = "任务已删除",
            ) { copy(tasks = tasks.filterNot { it.id == intent.id }) }
            is FamilyHubIntent.AddGrowthRecord -> addGrowth(intent)
            is FamilyHubIntent.EditGrowthRecord -> editGrowth(intent)
            is FamilyHubIntent.DeleteGrowthRecord -> updateSnapshot(
                successMessage = "成长记录已删除",
            ) { copy(growthRecords = growthRecords.filterNot { it.id == intent.id }) }
            is FamilyHubIntent.ImportSnapshot -> updateSnapshot("备份已导入") {
                FamilyHubRules.mergeSnapshots(this, intent.snapshot)
            }
        }
    }

    private fun addTask(
        rawTitle: String,
        dueDate: LocalDate,
        category: TaskCategory,
        details: String,
        attachments: List<TaskAttachment>,
        tags: List<String>,
        reminderAt: java.time.LocalDateTime?,
    ) {
        val title = rawTitle.trim()
        if (!FamilyHubRules.isValidTitle(title)) {
            mutableEffects.tryEmit(FamilyHubEffect.Message("请输入任务标题"))
            return
        }
        if (selectedCategory == null) {
            showAllTasks()
        } else {
            destination = HubDestination.PLAN
            filter = TaskFilter.ALL
            isTaskDrawerOpen = false
        }
        updateSnapshot("任务已添加") {
            val cleanTags = FamilyHubRules.normalizedTags(tags)
            copy(tasks = tasks + FamilyTask(
                id = UUID.randomUUID().toString(),
                title = title,
                category = category,
                dueDate = dueDate,
                details = details.trim(),
                attachments = attachments.distinctBy { it.uri },
                tags = cleanTags,
                reminderAt = reminderAt,
            ), taskTags = (taskTags + cleanTags).distinct())
        }
    }

    private fun addGrowth(intent: FamilyHubIntent.AddGrowthRecord) {
        val title = intent.title.trim()
        if (!FamilyHubRules.isValidTitle(title)) {
            mutableEffects.tryEmit(FamilyHubEffect.Message("请输入记录标题"))
            return
        }
        updateSnapshot("成长记录已保存") {
            copy(growthRecords = growthRecords + GrowthRecord(
                id = UUID.randomUUID().toString(),
                title = title,
                date = intent.date,
                type = intent.type,
                details = intent.details.trim(),
                attachments = intent.attachments.distinctBy { it.uri },
            ))
        }
    }

    private fun editTask(
        id: String,
        rawTitle: String,
        dueDate: LocalDate,
        details: String,
        attachments: List<TaskAttachment>,
        tags: List<String>,
        reminderAt: java.time.LocalDateTime?,
    ) {
        val title = rawTitle.trim()
        if (!FamilyHubRules.isValidTitle(title)) {
            mutableEffects.tryEmit(FamilyHubEffect.Message("请输入任务标题"))
            return
        }
        showAllTasks()
        updateSnapshot("任务已更新") {
            val cleanTags = FamilyHubRules.normalizedTags(tags)
            copy(tasks = tasks.map {
                if (it.id == id) {
                    it.copy(
                        title = title,
                        dueDate = dueDate,
                        details = details.trim(),
                        attachments = attachments.distinctBy { attachment -> attachment.uri },
                        tags = cleanTags,
                        reminderAt = reminderAt,
                    )
                } else {
                    it
                }
            }, taskTags = (taskTags + cleanTags).distinct())
        }
    }

    private fun editGrowth(intent: FamilyHubIntent.EditGrowthRecord) {
        val title = intent.title.trim()
        if (!FamilyHubRules.isValidTitle(title)) {
            mutableEffects.tryEmit(FamilyHubEffect.Message("请输入记录标题"))
            return
        }
        updateSnapshot("成长记录已更新") {
            copy(growthRecords = growthRecords.map {
                if (it.id == intent.id) it.copy(
                    title = title,
                    date = intent.date,
                    type = intent.type,
                    details = intent.details.trim(),
                    attachments = intent.attachments.distinctBy { attachment -> attachment.uri },
                ) else it
            })
        }
    }

    private fun updateSnapshot(
        successMessage: String? = null,
        transform: FamilyHubSnapshot.() -> FamilyHubSnapshot,
    ) {
        val next = snapshot.transform()
        viewModelScope.launch {
            try {
                repository.replace(next)
                successMessage?.let { mutableEffects.emit(FamilyHubEffect.Message(it)) }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                mutableEffects.emit(FamilyHubEffect.Message("保存失败，请稍后重试"))
            }
        }
    }

    private fun showAllTasks() {
        destination = HubDestination.PLAN
        filter = TaskFilter.ALL
        selectedCategory = null
        isTaskDrawerOpen = false
    }

    private fun render() {
        mutableState.value = FamilyHubReducer.content(
            snapshot = snapshot,
            destination = destination,
            filter = filter,
            today = LocalDate.now(clock),
            selectedCategory = selectedCategory,
            isTaskDrawerOpen = isTaskDrawerOpen,
        )
    }

    class Factory(
        private val repository: FamilyHubRepository,
        private val clock: Clock = Clock.systemDefaultZone(),
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            FamilyHubViewModel(repository, clock) as T
    }
}
