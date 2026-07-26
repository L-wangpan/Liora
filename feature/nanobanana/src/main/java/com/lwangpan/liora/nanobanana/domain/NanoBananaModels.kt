package com.lwangpan.liora.nanobanana.domain

enum class ImageGenerationStatus { WAITING, PROCESSING, SUCCESS, FAILED }

data class ImageGenerationRecord(
    val id: String,
    val prompt: String,
    val createdAtMillis: Long,
    val status: ImageGenerationStatus,
    val taskId: String? = null,
    val imageUrl: String? = null,
    val errorMessage: String? = null,
)

data class ImageTaskResult(
    val taskId: String,
    val status: String,
    val outputImages: List<String> = emptyList(),
    val message: String? = null,
)
