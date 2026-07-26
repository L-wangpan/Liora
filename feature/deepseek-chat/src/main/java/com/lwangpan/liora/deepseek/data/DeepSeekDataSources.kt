package com.lwangpan.liora.deepseek.data

import android.content.ContentResolver
import android.content.SharedPreferences
import android.net.Uri
import com.lwangpan.liora.deepseek.domain.ChatDeliveryStatus
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.deepseek.domain.ChatThread
import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import com.lwangpan.liora.deepseek.domain.PromptMessage
import com.lwangpan.liora.network.NetworkClient
import com.lwangpan.liora.network.NetworkException
import com.lwangpan.liora.network.NetworkRequest
import java.io.File
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

class HttpDeepSeekRemoteDataSource(
    private val apiKey: String,
    private val networkClient: NetworkClient,
) : DeepSeekRemoteDataSource {
    override fun stream(messages: List<PromptMessage>): Flow<DeepSeekStreamEvent> = flow {
        if (apiKey.isBlank()) throw DeepSeekServiceException(DeepSeekErrorCode.MISSING_API_KEY)
        val messageArray = JSONArray().apply {
            messages.forEach { message ->
                put(JSONObject().put("role", message.role.apiValue).put("content", message.text))
            }
        }
        val body = JSONObject()
            .put("model", MODEL)
            .put("messages", messageArray)
            .put("stream", true)
            .put("thinking", JSONObject().put("type", "disabled"))
        val request = NetworkRequest(
            url = CHAT_COMPLETIONS_URL,
            method = "POST",
            headers = mapOf(
                "Authorization" to "Bearer $apiKey",
                "Content-Type" to "application/json",
                "Accept" to "text/event-stream",
            ),
            body = body.toString(),
        )
        var receivedContent = false
        var receivedDone = false
        try {
            networkClient.executeLineStream(request).collect { line ->
                when (val event = DeepSeekSseParser.parse(line)) {
                    is DeepSeekStreamEvent.Content -> {
                        receivedContent = true
                        emit(event)
                    }
                    DeepSeekStreamEvent.Completed -> receivedDone = true
                    null -> Unit
                }
            }
        } catch (error: CancellationException) {
            throw error
        } catch (error: NetworkException) {
            throw DeepSeekServiceException(error.errorCode(), error)
        } catch (error: DeepSeekProtocolException) {
            throw DeepSeekServiceException(DeepSeekErrorCode.PROTOCOL, error)
        }
        if (!receivedContent) throw DeepSeekServiceException(DeepSeekErrorCode.EMPTY_RESPONSE)
        if (!receivedDone) throw DeepSeekServiceException(DeepSeekErrorCode.INTERRUPTED_RESPONSE)
        emit(DeepSeekStreamEvent.Completed)
    }

    private val ChatRole.apiValue: String
        get() = if (this == ChatRole.USER) "user" else "assistant"

    private fun NetworkException.errorCode(): DeepSeekErrorCode = when (statusCode) {
        401 -> DeepSeekErrorCode.INVALID_API_KEY
        402 -> DeepSeekErrorCode.INSUFFICIENT_BALANCE
        422 -> DeepSeekErrorCode.INVALID_CONTENT
        429 -> DeepSeekErrorCode.RATE_LIMITED
        500, 503 -> DeepSeekErrorCode.SERVER_BUSY
        else -> DeepSeekErrorCode.NETWORK
    }

    private companion object {
        const val CHAT_COMPLETIONS_URL = "https://api.deepseek.com/chat/completions"
        const val MODEL = "deepseek-v4-flash"
    }
}

class PreferencesDeepSeekHistoryDataSource(
    private val preferences: SharedPreferences,
    private val ioDispatcher: CoroutineDispatcher,
) : DeepSeekHistoryDataSource {
    override suspend fun load(): List<ChatThread> = withContext(ioDispatcher) {
        runCatching {
            val threads = JSONArray(preferences.getString(KEY_THREADS, "[]"))
            buildList {
                for (threadIndex in 0 until threads.length()) {
                    val item = threads.getJSONObject(threadIndex)
                    val messages = item.optJSONArray("messages") ?: JSONArray()
                    add(ChatThread(
                        id = item.getString("id"),
                        title = item.optString("title"),
                        createdAtMillis = item.getLong("createdAtMillis"),
                        updatedAtMillis = item.getLong("updatedAtMillis"),
                        messages = buildList {
                            for (messageIndex in 0 until messages.length()) {
                                val message = messages.getJSONObject(messageIndex)
                                add(ChatMessage(
                                    id = message.getString("id"),
                                    role = ChatRole.valueOf(message.getString("role")),
                                    text = message.optString("text"),
                                    imagePath = message.optString("imagePath").ifBlank { null },
                                    createdAtMillis = message.getLong("createdAtMillis"),
                                    status = runCatching {
                                        ChatDeliveryStatus.valueOf(message.optString("status"))
                                    }.getOrDefault(ChatDeliveryStatus.COMPLETE),
                                    errorMessage = message.optString("errorMessage").ifBlank { null },
                                ))
                            }
                        },
                    ))
                }
            }
        }.getOrDefault(emptyList())
    }

    override suspend fun save(threads: List<ChatThread>) = withContext(ioDispatcher) {
        val value = JSONArray().apply {
            threads.forEach { thread ->
                put(JSONObject()
                    .put("id", thread.id)
                    .put("title", thread.title)
                    .put("createdAtMillis", thread.createdAtMillis)
                    .put("updatedAtMillis", thread.updatedAtMillis)
                    .put("messages", JSONArray().apply {
                        thread.messages.forEach { message ->
                            put(JSONObject()
                                .put("id", message.id)
                                .put("role", message.role.name)
                                .put("text", message.text)
                                .put("imagePath", message.imagePath.orEmpty())
                                .put("createdAtMillis", message.createdAtMillis)
                                .put("status", message.status.name)
                                .put("errorMessage", message.errorMessage.orEmpty()))
                        }
                    }))
            }
        }
        preferences.edit().putString(KEY_THREADS, value.toString()).apply()
    }

    private companion object {
        const val KEY_THREADS = "deepseek_chat_threads_v1"
    }
}

interface ChatAttachmentStore {
    suspend fun import(uri: String): String
}

class PrivateChatAttachmentStore(
    private val contentResolver: ContentResolver,
    private val filesDirectory: File,
    private val ioDispatcher: CoroutineDispatcher,
) : ChatAttachmentStore {
    override suspend fun import(uri: String): String = withContext(ioDispatcher) {
        val directory = File(filesDirectory, ATTACHMENTS_DIRECTORY).apply { mkdirs() }
        val destination = File(directory, "${UUID.randomUUID()}.$DEFAULT_EXTENSION")
        val input = contentResolver.openInputStream(Uri.parse(uri))
            ?: throw DeepSeekServiceException(DeepSeekErrorCode.ATTACHMENT_READ)
        input.use { source -> destination.outputStream().use(source::copyTo) }
        destination.absolutePath
    }

    private companion object {
        const val ATTACHMENTS_DIRECTORY = "deepseek_attachments"
        const val DEFAULT_EXTENSION = "image"
    }
}

enum class DeepSeekErrorCode {
    MISSING_API_KEY,
    INVALID_API_KEY,
    INSUFFICIENT_BALANCE,
    INVALID_CONTENT,
    RATE_LIMITED,
    SERVER_BUSY,
    NETWORK,
    PROTOCOL,
    EMPTY_RESPONSE,
    INTERRUPTED_RESPONSE,
    ATTACHMENT_READ,
}

class DeepSeekServiceException(
    val code: DeepSeekErrorCode,
    cause: Throwable? = null,
) : Exception(code.name, cause)
