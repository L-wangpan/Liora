package com.lwangpan.liora.familyhub

import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import com.lwangpan.liora.familyhub.presentation.FamilyHubReducer
import com.lwangpan.liora.familyhub.presentation.RepeatBackExitPolicy
import com.lwangpan.liora.familyhub.presentation.ChildAgeCalculator
import java.time.LocalDate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FamilyHubReducerTest {
    private val today = LocalDate.of(2026, 7, 25)

    @Test
    fun blankTitlesAreRejected() {
        assertFalse(FamilyHubRules.isValidTitle("   "))
        assertTrue(FamilyHubRules.isValidTitle(" 整理家庭资料 "))
    }

    @Test
    fun homeUsesFirstThreeSortedTodayTasksAndProgress() {
        val tasks = listOf(
            task("4", today, TaskPriority.LOW),
            task("2", today.minusDays(1), TaskPriority.NORMAL),
            task("3", today, TaskPriority.HIGH),
            task("1", today, TaskPriority.NORMAL, TaskStatus.DONE),
        )

        val state = FamilyHubReducer.content(
            snapshot = FamilyHubSnapshot(tasks = tasks),
            destination = HubDestination.HOME,
            filter = TaskFilter.TODAY,
            today = today,
        )

        assertEquals(listOf("3", "4", "1"), state.homeTasks.map { it.id })
        assertEquals(1, state.todayCompleted)
        assertEquals(3, state.todayTotal)
    }

    @Test
    fun growthRecordsUseDateDescendingThenId() {
        val records = listOf(
            GrowthRecord("b", "B", date = today.minusDays(1)),
            GrowthRecord("c", "C", date = today),
            GrowthRecord("a", "A", date = today),
        )

        assertEquals(listOf("a", "c", "b"), FamilyHubRules.sortedGrowth(records).map { it.id })
    }

    @Test
    fun weekFilterIncludesTodayThroughSunday() {
        val saturday = LocalDate.of(2026, 7, 25)
        val tasks = listOf(
            task("today", saturday),
            task("sunday", saturday.plusDays(1)),
            task("monday", saturday.plusDays(2)),
        )

        assertEquals(
            listOf("today", "sunday"),
            FamilyHubRules.filterTasks(tasks, TaskFilter.WEEK, saturday).map { it.id },
        )
    }

    @Test
    fun taskSortUsesStatusOverduePriorityDateThenId() {
        val tasks = listOf(
            task("done", today.minusDays(4), TaskPriority.HIGH, TaskStatus.DONE),
            task("low-overdue", today.minusDays(1), TaskPriority.LOW),
            task("high-today", today, TaskPriority.HIGH),
            task("high-overdue", today.minusDays(1), TaskPriority.HIGH),
        )

        assertEquals(
            listOf("high-overdue", "low-overdue", "high-today", "done"),
            FamilyHubRules.sortedTasks(tasks, today).map { it.id },
        )
    }

    @Test
    fun categorySelectionNarrowsVisibleTasksWithoutChangingSnapshot() {
        val tasks = listOf(
            FamilyTask("home", "家庭", category = TaskCategory.HOME, dueDate = today),
            FamilyTask("child", "孩子", category = TaskCategory.CHILD, dueDate = today),
        )

        val state = FamilyHubReducer.content(
            snapshot = FamilyHubSnapshot(tasks = tasks),
            destination = HubDestination.PLAN,
            filter = TaskFilter.ALL,
            today = today,
            selectedCategory = TaskCategory.CHILD,
            isTaskDrawerOpen = true,
        )

        assertEquals(listOf("child"), state.visibleTasks.map { it.id })
        assertEquals(tasks, state.tasks)
        assertEquals(TaskCategory.CHILD, state.selectedCategory)
        assertTrue(state.isTaskDrawerOpen)
    }

    @Test
    fun secondBackInsideWindowExitsAndTimeoutStartsAgain() {
        var now = 1_000L
        val policy = RepeatBackExitPolicy(
            nowMillis = { now },
            repeatWindowMillis = 2_000L,
        )

        assertFalse(policy.shouldExit())
        now = 2_500L
        assertTrue(policy.shouldExit())
        now = 5_000L
        assertFalse(policy.shouldExit())
        now = 7_001L
        assertFalse(policy.shouldExit())
    }

    @Test
    fun resetCancelsPendingExit() {
        var now = 1_000L
        val policy = RepeatBackExitPolicy({ now }, 2_000L)

        assertFalse(policy.shouldExit())
        policy.reset()
        now = 1_500L

        assertFalse(policy.shouldExit())
    }

    @Test
    fun childAgeUsesCompletedYearsAndMonths() {
        val age = ChildAgeCalculator.calculate(
            birthDate = LocalDate.of(2022, 8, 26),
            today = LocalDate.of(2026, 7, 25),
        )

        assertEquals(3, age.years)
        assertEquals(10, age.months)
        assertEquals(32, age.daysUntilBirthday)
    }

    @Test
    fun childBirthdayTodayAndAfterBirthdayUseCorrectNextDate() {
        val birthDate = LocalDate.of(2022, 8, 26)

        assertEquals(
            0,
            ChildAgeCalculator.calculate(birthDate, LocalDate.of(2026, 8, 26)).daysUntilBirthday,
        )
        assertEquals(
            364,
            ChildAgeCalculator.calculate(birthDate, LocalDate.of(2026, 8, 27)).daysUntilBirthday,
        )
    }

    private fun task(
        id: String,
        date: LocalDate,
        priority: TaskPriority = TaskPriority.NORMAL,
        status: TaskStatus = TaskStatus.TODO,
    ) = FamilyTask(id = id, title = id, priority = priority, status = status, dueDate = date)
}
