package com.lwangpan.liora.nanobanana.data

import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord
import com.lwangpan.liora.nanobanana.domain.ImageGenerationStatus
import com.lwangpan.liora.nanobanana.domain.ImageTaskResult
import kotlinx.coroutines.delay

interface NanoBananaRemoteDataSource {
    suspend fun submit(prompt: String): ImageTaskResult
    suspend fun query(taskId: String): ImageTaskResult
}

interface NanoBananaHistoryDataSource {
    suspend fun load(): List<ImageGenerationRecord>
    suspend fun save(records: List<ImageGenerationRecord>)
}

interface NanoBananaImageDataSource {
    suspend fun download(url: String): ByteArray
}

class NanoBananaRepository(
    private val remote: NanoBananaRemoteDataSource,
    private val history: NanoBananaHistoryDataSource,
    private val pollDelay: suspend () -> Unit = { delay(POLL_INTERVAL_MS) },
    private val maxPolls: Int = MAX_POLLS,
) {
    suspend fun loadHistory(): List<ImageGenerationRecord> = history.load()

    suspend fun generate(record: ImageGenerationRecord): ImageGenerationRecord {
        val records = listOf(record) + history.load()
        history.save(records)
        return try {
            var result = remote.submit(record.prompt)
            var current = record.copy(taskId = result.taskId, status = ImageGenerationStatus.PROCESSING)
            history.save(replace(records, current))
            var polls = 0
            while (result.status in ACTIVE_STATUSES && polls < maxPolls) {
                pollDelay()
                result = remote.query(result.taskId)
                polls++
            }
            current = when (result.status) {
                STATUS_SUCCESS -> {
                    val url = result.outputImages.firstOrNull()
                        ?: throw NanoBananaException("生成成功但没有返回图片")
                    current.copy(status = ImageGenerationStatus.SUCCESS, imageUrl = url)
                }
                STATUS_FAILED -> current.copy(
                    status = ImageGenerationStatus.FAILED,
                    errorMessage = result.message ?: "生成失败",
                )
                else -> current.copy(status = ImageGenerationStatus.FAILED, errorMessage = "生成超时")
            }
            history.save(replace(history.load(), current))
            current
        } catch (error: Exception) {
            val failed = record.copy(
                status = ImageGenerationStatus.FAILED,
                errorMessage = error.message ?: "生成失败",
            )
            history.save(replace(history.load(), failed))
            failed
        }
    }

    private fun replace(records: List<ImageGenerationRecord>, value: ImageGenerationRecord) =
        records.map { if (it.id == value.id) value else it }

    private companion object {
        const val POLL_INTERVAL_MS = 2_000L
        const val MAX_POLLS = 100
        const val STATUS_SUCCESS = "success"
        const val STATUS_FAILED = "failed"
        val ACTIVE_STATUSES = setOf("queuing", "pending", "processing")
    }
}

class NanoBananaException(message: String) : Exception(message)
