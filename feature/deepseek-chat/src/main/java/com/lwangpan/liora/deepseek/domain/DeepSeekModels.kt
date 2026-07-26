package com.lwangpan.liora.deepseek.domain

enum class ChatRole { USER, ASSISTANT }

enum class ChatDeliveryStatus { COMPLETE, STREAMING, FAILED, INTERRUPTED }

data class ChatMessage(
    val id: String,
    val role: ChatRole,
    val text: String,
    val imagePath: String? = null,
    val createdAtMillis: Long,
    val status: ChatDeliveryStatus = ChatDeliveryStatus.COMPLETE,
    val errorMessage: String? = null,
)

data class ChatThread(
    val id: String,
    val title: String,
    val createdAtMillis: Long,
    val updatedAtMillis: Long,
    val messages: List<ChatMessage> = emptyList(),
)

data class PromptMessage(
    val role: ChatRole,
    val text: String,
)

sealed interface DeepSeekStreamEvent {
    data class Content(val value: String) : DeepSeekStreamEvent
    data object Completed : DeepSeekStreamEvent
}
