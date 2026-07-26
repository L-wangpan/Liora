package com.lwangpan.liora.deepseek.presentation

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.lwangpan.liora.deepseek.contract.DeepSeekIntent
import com.lwangpan.liora.deepseek.contract.DeepSeekReducer
import com.lwangpan.liora.deepseek.contract.DeepSeekResult
import com.lwangpan.liora.deepseek.contract.DeepSeekUiState
import com.lwangpan.liora.deepseek.data.ChatAttachmentStore
import com.lwangpan.liora.deepseek.data.DeepSeekChatRepository
import com.lwangpan.liora.deepseek.data.DeepSeekErrorCode
import com.lwangpan.liora.deepseek.data.DeepSeekServiceException
import com.lwangpan.liora.deepseek.domain.ChatDeliveryStatus
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.deepseek.domain.ChatThread
import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

class DeepSeekViewModel(
    private val repository: DeepSeekChatRepository,
    private val attachmentStore: ChatAttachmentStore,
    private val copy: DeepSeekUiCopy,
    private val nowMillis: () -> Long = System::currentTimeMillis,
    private val newId: () -> String = { UUID.randomUUID().toString() },
    private val slowResponseDelay: suspend () -> Unit = { delay(SLOW_RESPONSE_MILLIS) },
) : ViewModel() {
    private val mutableState = MutableStateFlow(DeepSeekUiState())
    val state: StateFlow<DeepSeekUiState> = mutableState.asStateFlow()
    private var requestJob: Job? = null
    private val persistenceQueue = Channel<List<ChatThread>>(Channel.CONFLATED)

    init {
        viewModelScope.launch {
            for (threads in persistenceQueue) repository.saveThreads(threads)
        }
        viewModelScope.launch {
            val loaded = repository.loadThreads().map { thread ->
                thread.copy(messages = thread.messages.map { message ->
                    if (message.status == ChatDeliveryStatus.STREAMING) {
                        message.copy(status = ChatDeliveryStatus.INTERRUPTED)
                    } else message
                })
            }
            val threads = loaded.ifEmpty { listOf(newThread()) }
            reduce(DeepSeekResult.HistoryLoaded(threads, threads.first().id))
            repository.saveThreads(threads)
        }
    }

    fun accept(intent: DeepSeekIntent) {
        when (intent) {
            is DeepSeekIntent.DraftChanged -> reduce(DeepSeekResult.DraftUpdated(intent.value))
            is DeepSeekIntent.AttachmentSelected -> importAttachment(intent.uri)
            DeepSeekIntent.AttachmentRemoved -> reduce(DeepSeekResult.AttachmentRemoved)
            DeepSeekIntent.SendRequested -> sendNewMessage()
            is DeepSeekIntent.RetryRequested -> retry(intent.assistantMessageId)
            DeepSeekIntent.NewThreadRequested -> {
                cancelActiveRequest()
                reduce(DeepSeekResult.ThreadCreated(newThread()))
                persist()
            }
            is DeepSeekIntent.ThreadSelected -> {
                cancelActiveRequest()
                reduce(DeepSeekResult.ThreadActivated(intent.threadId))
            }
            DeepSeekIntent.ClearCurrentRequested -> {
                cancelActiveRequest()
                state.value.activeThreadId?.let { threadId ->
                    reduce(DeepSeekResult.ThreadCleared(threadId, nowMillis()))
                    persist()
                }
            }
        }
    }

    private fun importAttachment(uri: String) {
        viewModelScope.launch {
            try {
                reduce(DeepSeekResult.AttachmentImported(attachmentStore.import(uri)))
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                reduce(DeepSeekResult.InputRejected)
            }
        }
    }

    private fun sendNewMessage() {
        val snapshot = state.value
        val text = snapshot.draft.trim()
        val imagePath = snapshot.pendingImagePath
        if (snapshot.isRequestActive || (text.isEmpty() && imagePath == null)) {
            if (!snapshot.isRequestActive) reduce(DeepSeekResult.InputRejected)
            return
        }
        val createdAt = nowMillis()
        val user = ChatMessage(newId(), ChatRole.USER, text, imagePath, createdAt)
        val assistant = ChatMessage(
            newId(),
            ChatRole.ASSISTANT,
            if (text.isEmpty()) copy.imageOnlyMessage else "",
            createdAtMillis = createdAt + 1,
            status = ChatDeliveryStatus.STREAMING,
        )
        if (text.isEmpty()) {
            reduce(DeepSeekResult.SendStarted(user, assistant))
            reduce(DeepSeekResult.StreamCompleted)
            persist()
            return
        }
        reduce(DeepSeekResult.SendStarted(user, assistant))
        persist()
        startStreaming()
    }

    private fun retry(assistantMessageId: String) {
        val thread = state.value.activeThread ?: return
        val failedIndex = thread.messages.indexOfFirst { it.id == assistantMessageId }
        if (state.value.isRequestActive || failedIndex <= 0) return
        val user = thread.messages[failedIndex - 1]
        if (user.role != ChatRole.USER || user.text.isBlank()) return
        reduce(DeepSeekResult.RetryStarted(ChatMessage(
            id = newId(),
            role = ChatRole.ASSISTANT,
            text = "",
            createdAtMillis = nowMillis(),
            status = ChatDeliveryStatus.STREAMING,
        )))
        persist()
        startStreaming()
    }

    private fun startStreaming() {
        requestJob = viewModelScope.launch {
            val waitingJob = launch {
                delay(WAITING_STATE_DELAY_MILLIS)
                reduce(DeepSeekResult.AwaitingResponse)
            }
            val slowJob = launch {
                slowResponseDelay()
                reduce(DeepSeekResult.ResponseDelayed)
            }
            try {
                val messages = state.value.activeThread?.messages.orEmpty()
                repository.streamReply(messages).collect { event ->
                    when (event) {
                        is DeepSeekStreamEvent.Content -> {
                            waitingJob.cancel()
                            slowJob.cancel()
                            reduce(DeepSeekResult.StreamDelta(event.value))
                        }
                        DeepSeekStreamEvent.Completed -> {
                            waitingJob.cancel()
                            slowJob.cancel()
                            reduce(DeepSeekResult.StreamCompleted)
                            persist()
                        }
                    }
                }
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                waitingJob.cancel()
                slowJob.cancel()
                reduce(DeepSeekResult.StreamFailed(error.toUserMessage()))
                persist()
            }
        }
    }

    private fun cancelActiveRequest() {
        if (state.value.isRequestActive) {
            reduce(DeepSeekResult.StreamInterrupted)
            persist()
        }
        requestJob?.cancel()
        requestJob = null
    }

    private fun persist() {
        persistenceQueue.trySend(state.value.threads)
    }

    private fun reduce(result: DeepSeekResult) {
        mutableState.value = DeepSeekReducer.reduce(mutableState.value, result)
    }

    private fun newThread(): ChatThread {
        val now = nowMillis()
        return ChatThread(newId(), copy.newThreadTitle, now, now)
    }

    class Factory(
        private val repository: DeepSeekChatRepository,
        private val attachmentStore: ChatAttachmentStore,
        private val copy: DeepSeekUiCopy,
    ) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            DeepSeekViewModel(repository, attachmentStore, copy) as T
    }

    private companion object {
        const val WAITING_STATE_DELAY_MILLIS = 400L
        const val SLOW_RESPONSE_MILLIS = 12_000L
    }

    private fun Throwable.toUserMessage(): String {
        val code = (this as? DeepSeekServiceException)?.code
        return copy.errorMessages[code] ?: copy.defaultError
    }
}

data class DeepSeekUiCopy(
    val newThreadTitle: String,
    val imageOnlyMessage: String,
    val defaultError: String,
    val errorMessages: Map<DeepSeekErrorCode, String>,
)
