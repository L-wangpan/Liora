package com.lwangpan.liora.deepseek.data

import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import org.json.JSONObject

object DeepSeekSseParser {
    fun parse(line: String): DeepSeekStreamEvent? {
        if (!line.startsWith(DATA_PREFIX)) return null
        val data = line.removePrefix(DATA_PREFIX).trim()
        if (data == DONE_MARKER) return DeepSeekStreamEvent.Completed
        val root = try {
            JSONObject(data)
        } catch (error: Exception) {
            throw DeepSeekProtocolException("Malformed DeepSeek SSE frame", error)
        }
        val choices = root.optJSONArray("choices") ?: return null
        if (choices.length() == 0) return null
        val content = choices.optJSONObject(0)?.optJSONObject("delta")?.optString("content").orEmpty()
        return content.takeIf(String::isNotEmpty)?.let(DeepSeekStreamEvent::Content)
    }

    private const val DATA_PREFIX = "data:"
    private const val DONE_MARKER = "[DONE]"
}

class DeepSeekProtocolException(message: String, cause: Throwable? = null) : Exception(message, cause)
