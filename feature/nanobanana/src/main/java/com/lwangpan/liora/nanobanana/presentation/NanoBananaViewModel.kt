package com.lwangpan.liora.nanobanana.presentation

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.lwangpan.liora.nanobanana.contract.NanoBananaIntent
import com.lwangpan.liora.nanobanana.contract.NanoBananaUiState
import com.lwangpan.liora.nanobanana.data.NanoBananaRepository
import com.lwangpan.liora.nanobanana.data.NanoBananaImageDataSource
import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord
import com.lwangpan.liora.nanobanana.domain.ImageGenerationStatus
import java.util.UUID
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class NanoBananaViewModel(
    private val repository: NanoBananaRepository,
    private val imageDataSource: NanoBananaImageDataSource,
) : ViewModel() {
    private val mutableState = MutableStateFlow(NanoBananaUiState())
    val state: StateFlow<NanoBananaUiState> = mutableState.asStateFlow()

    init { viewModelScope.launch { mutableState.value = mutableState.value.copy(history = repository.loadHistory()) } }

    fun accept(intent: NanoBananaIntent) {
        when (intent) {
            is NanoBananaIntent.PromptChanged -> mutableState.value = mutableState.value.copy(
                prompt = intent.value, promptError = false,
            )
            NanoBananaIntent.GenerateRequested -> generate(mutableState.value.prompt)
            is NanoBananaIntent.RetryRequested -> generate(intent.record.prompt)
            is NanoBananaIntent.EditPromptRequested -> mutableState.value = mutableState.value.copy(
                prompt = intent.prompt, promptError = false,
            )
            NanoBananaIntent.CreationReset -> mutableState.value = mutableState.value.copy(
                prompt = "", activeRecord = null, promptError = false,
            )
            is NanoBananaIntent.ImageRequested -> loadImage(intent.url)
        }
    }

    private fun loadImage(url: String) {
        if (url in mutableState.value.imageBytes) return
        viewModelScope.launch {
            runCatching { imageDataSource.download(url) }.getOrNull()?.let { bytes ->
                mutableState.value = mutableState.value.copy(
                    imageBytes = mutableState.value.imageBytes + (url to bytes),
                )
            }
        }
    }

    private fun generate(rawPrompt: String) {
        val prompt = rawPrompt.trim()
        if (prompt.isEmpty()) {
            mutableState.value = mutableState.value.copy(promptError = true)
            return
        }
        if (mutableState.value.isGenerating) return
        val record = ImageGenerationRecord(
            id = UUID.randomUUID().toString(), prompt = prompt,
            createdAtMillis = System.currentTimeMillis(), status = ImageGenerationStatus.WAITING,
        )
        mutableState.value = mutableState.value.copy(
            prompt = prompt, isGenerating = true, activeRecord = record,
            history = listOf(record) + mutableState.value.history,
        )
        viewModelScope.launch {
            val result = repository.generate(record)
            val updated = repository.loadHistory().sortedByDescending { it.createdAtMillis }
            mutableState.value = mutableState.value.copy(
                isGenerating = false, activeRecord = result, history = updated,
            )
        }
    }

    class Factory(
        private val repository: NanoBananaRepository,
        private val imageDataSource: NanoBananaImageDataSource,
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            NanoBananaViewModel(repository, imageDataSource) as T
    }
}
