package com.lwangpan.liora.nanobanana

import com.lwangpan.liora.nanobanana.data.NanoBananaHistoryDataSource
import com.lwangpan.liora.nanobanana.data.NanoBananaRemoteDataSource
import com.lwangpan.liora.nanobanana.data.NanoBananaRepository
import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord
import com.lwangpan.liora.nanobanana.domain.ImageGenerationStatus
import com.lwangpan.liora.nanobanana.domain.ImageTaskResult
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Test

class NanoBananaRepositoryTest {
    @Test fun processingPollsUntilSuccessAndPersistsResult() = runTest {
        val history = MemoryHistory()
        var queries = 0
        val remote = object : NanoBananaRemoteDataSource {
            override suspend fun submit(prompt: String) = ImageTaskResult("task", "processing")
            override suspend fun query(taskId: String): ImageTaskResult {
                queries++
                return ImageTaskResult(taskId, "success", listOf("https://image"))
            }
        }
        val result = NanoBananaRepository(remote, history, pollDelay = {}).generate(record("one"))
        assertEquals(1, queries)
        assertEquals(ImageGenerationStatus.SUCCESS, result.status)
        assertEquals("https://image", history.values.single().imageUrl)
    }

    @Test fun everyGenerationCreatesIndependentHistoryRecord() = runTest {
        val history = MemoryHistory()
        val remote = object : NanoBananaRemoteDataSource {
            override suspend fun submit(prompt: String) = ImageTaskResult(prompt, "success", listOf("https://image/$prompt"))
            override suspend fun query(taskId: String) = error("not called")
        }
        val repository = NanoBananaRepository(remote, history, pollDelay = {})
        repository.generate(record("first"))
        repository.generate(record("edited"))
        assertEquals(listOf("edited", "first"), history.values.map { it.prompt })
    }

    private fun record(prompt: String) = ImageGenerationRecord(prompt, prompt, 1, ImageGenerationStatus.WAITING)
    private class MemoryHistory : NanoBananaHistoryDataSource {
        var values = emptyList<ImageGenerationRecord>()
        override suspend fun load() = values
        override suspend fun save(records: List<ImageGenerationRecord>) { values = records }
    }
}
