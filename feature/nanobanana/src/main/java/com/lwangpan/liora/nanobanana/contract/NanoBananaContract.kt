package com.lwangpan.liora.nanobanana.contract

import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord

data class NanoBananaUiState(
    val prompt: String = "",
    val history: List<ImageGenerationRecord> = emptyList(),
    val isGenerating: Boolean = false,
    val activeRecord: ImageGenerationRecord? = null,
    val promptError: Boolean = false,
    val imageBytes: Map<String, ByteArray> = emptyMap(),
)

sealed interface NanoBananaIntent {
    data class PromptChanged(val value: String) : NanoBananaIntent
    data object GenerateRequested : NanoBananaIntent
    data class RetryRequested(val record: ImageGenerationRecord) : NanoBananaIntent
    data class EditPromptRequested(val prompt: String) : NanoBananaIntent
    data object CreationReset : NanoBananaIntent
    data class ImageRequested(val url: String) : NanoBananaIntent
}
