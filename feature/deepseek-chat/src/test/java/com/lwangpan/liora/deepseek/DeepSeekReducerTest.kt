package com.lwangpan.liora.deepseek

import com.lwangpan.liora.deepseek.contract.ChatResponseState
import com.lwangpan.liora.deepseek.contract.DeepSeekReducer
import com.lwangpan.liora.deepseek.contract.DeepSeekResult
import com.lwangpan.liora.deepseek.contract.DeepSeekUiState
import com.lwangpan.liora.deepseek.domain.ChatDeliveryStatus
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.deepseek.domain.ChatThread
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DeepSeekReducerTest {
    @Test fun streamDeltaBuildsOneAssistantMessageAndEntersGenerating() {
        val initial = stateWithActiveThread()
        val started = DeepSeekReducer.reduce(
            initial,
            DeepSeekResult.SendStarted(message("user", ChatRole.USER, "你好"), message("ai", ChatRole.ASSISTANT, "")),
        )

        val first = DeepSeekReducer.reduce(started, DeepSeekResult.StreamDelta("你"))
        val second = DeepSeekReducer.reduce(first, DeepSeekResult.StreamDelta("好"))

        assertEquals("你好", second.activeThread?.messages?.last()?.text)
        assertEquals(ChatResponseState.Generating, second.responseState)
        assertEquals(2, second.activeThread?.messages?.size)
    }

    @Test fun slowResponseIsExplicitWithoutEndingRequest() {
        val started = DeepSeekReducer.reduce(
            stateWithActiveThread(),
            DeepSeekResult.SendStarted(message("user", ChatRole.USER, "你好"), message("ai", ChatRole.ASSISTANT, "")),
        )

        val slow = DeepSeekReducer.reduce(started, DeepSeekResult.ResponseDelayed)

        assertEquals(ChatResponseState.TakingLonger, slow.responseState)
        assertTrue(slow.isRequestActive)
    }

    @Test fun failureMarksAssistantMessageRetryable() {
        val started = DeepSeekReducer.reduce(
            stateWithActiveThread(),
            DeepSeekResult.SendStarted(message("user", ChatRole.USER, "你好"), message("ai", ChatRole.ASSISTANT, "")),
        )

        val failed = DeepSeekReducer.reduce(started, DeepSeekResult.StreamFailed("网络连接失败"))

        assertEquals(ChatResponseState.Idle, failed.responseState)
        assertEquals(ChatDeliveryStatus.FAILED, failed.activeThread?.messages?.last()?.status)
        assertEquals("网络连接失败", failed.activeThread?.messages?.last()?.errorMessage)
    }

    private fun stateWithActiveThread() = DeepSeekUiState(
        threads = listOf(ChatThread("thread", "新对话", 1, 1)),
        activeThreadId = "thread",
    )

    private fun message(id: String, role: ChatRole, text: String) =
        ChatMessage(id, role, text, createdAtMillis = 1)
}
