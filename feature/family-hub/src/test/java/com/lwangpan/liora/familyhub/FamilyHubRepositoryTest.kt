package com.lwangpan.liora.familyhub

import com.lwangpan.liora.familyhub.data.FamilyHubDataSource
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.TaskAttachmentType
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalDate
import kotlinx.coroutines.flow.first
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
        )
        val source = FakeDataSource()
        val repository = FamilyHubRepository(source)

        repository.replace(FamilyHubSnapshot(tasks = listOf(expectedTask)))
        val restoredRepository = FamilyHubRepository(source)
        restoredRepository.load()

        assertEquals(expectedTask, restoredRepository.observe().first().tasks.single())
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
}
