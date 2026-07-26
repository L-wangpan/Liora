package com.lwangpan.liora.familyhub

import com.lwangpan.liora.familyhub.contract.FamilyHubIntent
import com.lwangpan.liora.familyhub.contract.FamilyHubUiState
import com.lwangpan.liora.familyhub.data.FamilyHubDataSource
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.presentation.FamilyHubViewModel
import java.time.Clock
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class FamilyHubViewModelTest {
    private val dispatcher = StandardTestDispatcher()

    @Before
    fun setUp() {
        Dispatchers.setMain(dispatcher)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun taskCreatedFromCategoryKeepsCategoryAndCurrentFilter() = runTest(dispatcher) {
        val source = FakeDataSource()
        val viewModel = FamilyHubViewModel(
            FamilyHubRepository(source),
            Clock.fixed(Instant.parse("2026-07-26T00:00:00Z"), ZoneOffset.UTC),
        )
        advanceUntilIdle()

        viewModel.accept(FamilyHubIntent.SelectTaskCategory(TaskCategory.WORK))
        viewModel.accept(FamilyHubIntent.AddTask(
            title = "整理工作计划",
            dueDate = LocalDate.of(2026, 7, 26),
            category = TaskCategory.WORK,
            details = "",
            attachments = emptyList(),
            tags = emptyList(),
            reminderAt = null,
        ))
        advanceUntilIdle()

        val state = viewModel.state.value as FamilyHubUiState.Content
        assertEquals(TaskCategory.WORK, source.snapshot.tasks.single().category)
        assertEquals(TaskCategory.WORK, state.selectedCategory)
        assertEquals(listOf("整理工作计划"), state.visibleTasks.map { it.title })
    }

    private class FakeDataSource : FamilyHubDataSource {
        var snapshot = FamilyHubSnapshot()

        override suspend fun read(): FamilyHubSnapshot = snapshot

        override suspend fun write(snapshot: FamilyHubSnapshot) {
            this.snapshot = snapshot
        }
    }
}
