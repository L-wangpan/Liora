package com.lwangpan.liora.familyhub

import com.lwangpan.liora.familyhub.data.FamilyHubDataSource
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.TaskAttachmentType
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalDate
import java.time.LocalDateTime
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.async
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Test

class FamilyHubRepositoryTest {
    @Test
    fun replacePersistsAndPublishesSameSnapshot() = runTest {
        val source = FakeDataSource()
        val repository = FamilyHubRepository(source)
        val expected = FamilyHubSnapshot(tasks = listOf(FamilyTask("1", "准备采购清单")))

        repository.replace(expected)

        assertEquals(expected, source.saved)
        assertEquals(expected, repository.observe().first())
    }

    @Test
    fun loadPublishesPersistedSnapshot() = runTest {
        val expected = FamilyHubSnapshot(tasks = listOf(FamilyTask("1", "整理资料")))
        val repository = FamilyHubRepository(FakeDataSource(expected))

        repository.load()

        assertEquals(expected, repository.observe().first())
    }

    @Test
    fun completeTaskFieldsAndMixedMediaSurviveRepositoryRoundTrip() = runTest {
        val expectedTask = FamilyTask(
            id = "detail-task",
            title = "准备周末露营",
            category = TaskCategory.CHILD,
            priority = TaskPriority.HIGH,
            status = TaskStatus.DONE,
            dueDate = LocalDate.of(2026, 8, 2),
            details = "带上帐篷、绘本和驱蚊用品",
            attachments = listOf(
                TaskAttachment("content://gallery/photo/1", TaskAttachmentType.IMAGE),
                TaskAttachment("content://gallery/video/2", TaskAttachmentType.VIDEO),
            ),
            tags = listOf("孩子", "露营"),
            reminderAt = LocalDateTime.of(2026, 8, 2, 8, 30),
        )
        val expectedGrowth = GrowthRecord(
            id = "growth-detail",
            title = "第一次独立读完绘本",
            type = GrowthRecordType.MILESTONE,
            date = LocalDate.of(2026, 7, 24),
            details = "从第一页认真读到了最后一页",
            attachments = listOf(
                TaskAttachment("content://gallery/photo/growth", TaskAttachmentType.IMAGE),
            ),
        )
        val source = FakeDataSource()
        val repository = FamilyHubRepository(source)

        repository.replace(FamilyHubSnapshot(
            tasks = listOf(expectedTask),
            growthRecords = listOf(expectedGrowth),
            taskTags = listOf("孩子", "露营"),
        ))
        val restoredRepository = FamilyHubRepository(source)
        restoredRepository.load()

        assertEquals(expectedTask, restoredRepository.observe().first().tasks.single())
        assertEquals(expectedGrowth, restoredRepository.observe().first().growthRecords.single())
        assertEquals(listOf("孩子", "露营"), restoredRepository.observe().first().taskTags)
    }

    @Test
    fun tagsAreTrimmedAndDeduplicatedCaseInsensitively() {
        assertEquals(
            listOf("家庭", "Study"),
            FamilyHubRules.normalizedTags(listOf(" 家庭 ", "", "Study", "study")),
        )
    }

    @Test
    fun importedSnapshotAddsNewIdsAndKeepsLocalConflicts() {
        val local = FamilyHubSnapshot(
            tasks = listOf(FamilyTask("same", "本机版本")),
            taskTags = listOf("家庭", "Study"),
        )
        val imported = FamilyHubSnapshot(
            tasks = listOf(FamilyTask("same", "备份版本"), FamilyTask("new", "新增任务", tags = listOf("旅行"))),
            growthRecords = listOf(GrowthRecord("growth", "成长", date = LocalDate.of(2026, 7, 26))),
            taskTags = listOf("study", "旅行"),
        )

        val merged = FamilyHubRules.mergeSnapshots(local, imported)

        assertEquals(listOf("本机版本", "新增任务"), merged.tasks.map { it.title })
        assertEquals(listOf("成长"), merged.growthRecords.map { it.title })
        assertEquals(listOf("家庭", "Study", "旅行"), merged.taskTags)
    }

    @Test
    fun futureRemindersExcludePastAndDisabledTasks() {
        val now = LocalDateTime.of(2026, 7, 26, 12, 0)
        val tasks = listOf(
            FamilyTask("future", "未来", reminderAt = now.plusMinutes(10)),
            FamilyTask("past", "过去", reminderAt = now.minusMinutes(1)),
            FamilyTask("off", "关闭"),
        )

        assertEquals(listOf("future"), FamilyHubRules.futureReminderTasks(tasks, now).map { it.id })
    }

    @Test
    fun replacePublishesBeforeDiskWriteCompletes() = runTest {
        val writeGate = CompletableDeferred<Unit>()
        val expected = FamilyHubSnapshot(tasks = listOf(FamilyTask("instant", "立即刷新")))
        val repository = FamilyHubRepository(BlockingDataSource(writeGate))

        val replacement = launch { repository.replace(expected) }
        val published = async { repository.observe().first { it == expected } }

        assertEquals(expected, published.await())
        writeGate.complete(Unit)
        replacement.join()
    }

    @Test
    fun failedWriteRestoresPreviousSnapshot() = runTest {
        val previous = FamilyHubSnapshot(tasks = listOf(FamilyTask("old", "原任务")))
        val repository = FamilyHubRepository(FailingDataSource(previous))
        repository.load()

        runCatching {
            repository.replace(FamilyHubSnapshot(tasks = listOf(FamilyTask("new", "新任务"))))
        }

        assertEquals(previous, repository.observe().first())
    }

    private class FakeDataSource(
        initial: FamilyHubSnapshot = FamilyHubSnapshot(),
    ) : FamilyHubDataSource {
        var saved = initial

        override suspend fun read(): FamilyHubSnapshot = saved

        override suspend fun write(snapshot: FamilyHubSnapshot) {
            saved = snapshot
        }
    }

    private class BlockingDataSource(
        private val writeGate: CompletableDeferred<Unit>,
    ) : FamilyHubDataSource {
        override suspend fun read() = FamilyHubSnapshot()

        override suspend fun write(snapshot: FamilyHubSnapshot) {
            writeGate.await()
        }
    }

    private class FailingDataSource(
        private val initial: FamilyHubSnapshot,
    ) : FamilyHubDataSource {
        override suspend fun read() = initial

        override suspend fun write(snapshot: FamilyHubSnapshot) {
            error("write failed")
        }
    }
}
