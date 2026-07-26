package com.lwangpan.liora.deepseek.data

import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.deepseek.domain.ChatThread
import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import com.lwangpan.liora.deepseek.domain.PromptMessage
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flowOf

interface DeepSeekHistoryDataSource {
    suspend fun load(): List<ChatThread>
    suspend fun save(threads: List<ChatThread>)
}

interface DeepSeekRemoteDataSource {
    fun stream(messages: List<PromptMessage>): Flow<DeepSeekStreamEvent>
}

class DeepSeekChatRepository(
    private val history: DeepSeekHistoryDataSource,
    private val remote: DeepSeekRemoteDataSource,
) {
    suspend fun loadThreads(): List<ChatThread> = history.load().sortedByDescending { it.updatedAtMillis }

    suspend fun saveThreads(threads: List<ChatThread>) {
        history.save(threads.sortedByDescending { it.updatedAtMillis })
    }

    fun streamReply(messages: List<com.lwangpan.liora.deepseek.domain.ChatMessage>): Flow<DeepSeekStreamEvent> {
        val prompts = messages.mapNotNull { message ->
            message.text.trim().takeIf(String::isNotEmpty)?.let { PromptMessage(message.role, it) }
        }
        if (prompts.lastOrNull()?.role != ChatRole.USER) return flowOf(DeepSeekStreamEvent.Completed)
        return remote.stream(prompts)
    }
}
