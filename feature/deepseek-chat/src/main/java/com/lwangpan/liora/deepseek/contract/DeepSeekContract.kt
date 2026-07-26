package com.lwangpan.liora.deepseek.contract

import com.lwangpan.liora.deepseek.domain.ChatDeliveryStatus
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatThread

enum class ChatResponseState { Idle, Connecting, Waiting, Generating, TakingLonger }

data class DeepSeekUiState(
    val threads: List<ChatThread> = emptyList(),
    val activeThreadId: String? = null,
    val draft: String = "",
    val pendingImagePath: String? = null,
    val responseState: ChatResponseState = ChatResponseState.Idle,
    val attachmentNoticeVisible: Boolean = false,
    val inputError: Boolean = false,
) {
    val activeThread: ChatThread?
        get() = threads.firstOrNull { it.id == activeThreadId }
    val isRequestActive: Boolean
        get() = responseState != ChatResponseState.Idle
}

sealed interface DeepSeekIntent {
    data class DraftChanged(val value: String) : DeepSeekIntent
    data class AttachmentSelected(val uri: String) : DeepSeekIntent
    data object AttachmentRemoved : DeepSeekIntent
    data object SendRequested : DeepSeekIntent
    data class RetryRequested(val assistantMessageId: String) : DeepSeekIntent
    data object NewThreadRequested : DeepSeekIntent
    data class ThreadSelected(val threadId: String) : DeepSeekIntent
    data object ClearCurrentRequested : DeepSeekIntent
}

sealed interface DeepSeekResult {
    data class DraftUpdated(val value: String) : DeepSeekResult
    data class AttachmentImported(val path: String) : DeepSeekResult
    data object AttachmentRemoved : DeepSeekResult
    data object InputRejected : DeepSeekResult
    data class HistoryLoaded(val threads: List<ChatThread>, val activeThreadId: String) : DeepSeekResult
    data class SendStarted(val user: ChatMessage, val assistant: ChatMessage) : DeepSeekResult
    data class RetryStarted(val assistant: ChatMessage) : DeepSeekResult
    data object AwaitingResponse : DeepSeekResult
    data object ResponseDelayed : DeepSeekResult
    data class StreamDelta(val value: String) : DeepSeekResult
    data object StreamCompleted : DeepSeekResult
    data class StreamFailed(val message: String) : DeepSeekResult
    data object StreamInterrupted : DeepSeekResult
    data class ThreadCreated(val thread: ChatThread) : DeepSeekResult
    data class ThreadActivated(val threadId: String) : DeepSeekResult
    data class ThreadCleared(val threadId: String, val updatedAtMillis: Long) : DeepSeekResult
}

object DeepSeekReducer {
    fun reduce(state: DeepSeekUiState, result: DeepSeekResult): DeepSeekUiState = when (result) {
        is DeepSeekResult.DraftUpdated -> state.copy(draft = result.value, inputError = false)
        is DeepSeekResult.AttachmentImported -> state.copy(
            pendingImagePath = result.path,
            attachmentNoticeVisible = true,
            inputError = false,
        )
        DeepSeekResult.AttachmentRemoved -> state.copy(
            pendingImagePath = null,
            attachmentNoticeVisible = false,
        )
        DeepSeekResult.InputRejected -> state.copy(inputError = true)
        is DeepSeekResult.HistoryLoaded -> state.copy(
            threads = result.threads,
            activeThreadId = result.activeThreadId,
        )
        is DeepSeekResult.SendStarted -> state.updateActiveThread { thread ->
            val title = result.user.text.take(TITLE_MAX_LENGTH)
            thread.copy(
                title = if (thread.messages.isEmpty()) title else thread.title,
                updatedAtMillis = result.user.createdAtMillis,
                messages = thread.messages + result.user + result.assistant,
            )
        }.copy(
            draft = "",
            pendingImagePath = null,
            attachmentNoticeVisible = false,
            responseState = ChatResponseState.Connecting,
            inputError = false,
        )
        is DeepSeekResult.RetryStarted -> state.updateActiveThread { thread ->
            thread.copy(messages = thread.messages.dropLastWhile { it.status == ChatDeliveryStatus.FAILED } + result.assistant)
        }.copy(responseState = ChatResponseState.Connecting)
        DeepSeekResult.AwaitingResponse -> state.copy(responseState = ChatResponseState.Waiting)
        DeepSeekResult.ResponseDelayed -> if (state.isRequestActive) {
            state.copy(responseState = ChatResponseState.TakingLonger)
        } else state
        is DeepSeekResult.StreamDelta -> state.updateLastAssistant { message ->
            message.copy(text = message.text + result.value, status = ChatDeliveryStatus.STREAMING)
        }.copy(responseState = ChatResponseState.Generating)
        DeepSeekResult.StreamCompleted -> state.updateLastAssistant { message ->
            message.copy(status = ChatDeliveryStatus.COMPLETE, errorMessage = null)
        }.copy(responseState = ChatResponseState.Idle)
        is DeepSeekResult.StreamFailed -> state.updateLastAssistant { message ->
            message.copy(status = ChatDeliveryStatus.FAILED, errorMessage = result.message)
        }.copy(responseState = ChatResponseState.Idle)
        DeepSeekResult.StreamInterrupted -> state.updateLastAssistant { message ->
            message.copy(status = ChatDeliveryStatus.INTERRUPTED, errorMessage = null)
        }.copy(responseState = ChatResponseState.Idle)
        is DeepSeekResult.ThreadCreated -> state.copy(
            threads = listOf(result.thread) + state.threads,
            activeThreadId = result.thread.id,
            draft = "",
            pendingImagePath = null,
            attachmentNoticeVisible = false,
            responseState = ChatResponseState.Idle,
        )
        is DeepSeekResult.ThreadActivated -> state.copy(
            activeThreadId = result.threadId,
            draft = "",
            pendingImagePath = null,
            attachmentNoticeVisible = false,
            responseState = ChatResponseState.Idle,
        )
        is DeepSeekResult.ThreadCleared -> state.copy(
            threads = state.threads.map { thread ->
                if (thread.id == result.threadId) thread.copy(
                    messages = emptyList(),
                    title = "",
                    updatedAtMillis = result.updatedAtMillis,
                ) else thread
            }.sortedByDescending(ChatThread::updatedAtMillis),
            responseState = ChatResponseState.Idle,
        )
    }

    private fun DeepSeekUiState.updateActiveThread(transform: (ChatThread) -> ChatThread): DeepSeekUiState =
        copy(threads = threads.map { if (it.id == activeThreadId) transform(it) else it }
            .sortedByDescending(ChatThread::updatedAtMillis))

    private fun DeepSeekUiState.updateLastAssistant(transform: (ChatMessage) -> ChatMessage): DeepSeekUiState =
        updateActiveThread { thread ->
            val index = thread.messages.indexOfLast { it.role == com.lwangpan.liora.deepseek.domain.ChatRole.ASSISTANT }
            if (index < 0) thread else thread.copy(messages = thread.messages.mapIndexed { messageIndex, message ->
                if (messageIndex == index) transform(message) else message
            })
        }

    private const val TITLE_MAX_LENGTH = 20
}
