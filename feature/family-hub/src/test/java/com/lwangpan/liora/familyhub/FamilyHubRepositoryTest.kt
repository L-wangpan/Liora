package com.lwangpan.liora.familyhub

import com.lwangpan.liora.familyhub.data.FamilyHubDataSource
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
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
