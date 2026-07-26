package com.lwangpan.liora.deepseek

import com.lwangpan.liora.deepseek.data.DeepSeekChatRepository
import com.lwangpan.liora.deepseek.data.DeepSeekHistoryDataSource
import com.lwangpan.liora.deepseek.data.DeepSeekRemoteDataSource
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.deepseek.domain.ChatThread
import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import com.lwangpan.liora.deepseek.domain.PromptMessage
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class DeepSeekRepositoryTest {
    @Test fun loadsThreadsMostRecentlyUpdatedFirst() = runTest {
        val history = FakeHistory(listOf(thread("old", 10), thread("new", 20)))
        val repository = DeepSeekChatRepository(history, FakeRemote())

        assertEquals(listOf("new", "old"), repository.loadThreads().map { it.id })
    }

    @Test fun excludesImageOnlyMessagesFromRemoteContext() = runTest {
        val remote = FakeRemote(flowOf(DeepSeekStreamEvent.Content("回答"), DeepSeekStreamEvent.Completed))
        val repository = DeepSeekChatRepository(FakeHistory(), remote)
        val messages = listOf(
            message("u1", ChatRole.USER, "问题"),
            message("a1", ChatRole.ASSISTANT, "回答"),
            message("u2", ChatRole.USER, "", imagePath = "photo.jpg"),
            message("u3", ChatRole.USER, "继续"),
        )

        assertEquals(2, repository.streamReply(messages).toList().size)
        assertEquals(
            listOf(
                PromptMessage(ChatRole.USER, "问题"),
                PromptMessage(ChatRole.ASSISTANT, "回答"),
                PromptMessage(ChatRole.USER, "继续"),
            ),
            remote.received,
        )
    }

    @Test fun pureImageLatestMessageCompletesLocally() = runTest {
        val remote = FakeRemote()
        val repository = DeepSeekChatRepository(FakeHistory(), remote)

        val events = repository.streamReply(
            listOf(message("photo", ChatRole.USER, "", imagePath = "photo.jpg")),
        ).toList()

        assertEquals(listOf(DeepSeekStreamEvent.Completed), events)
        assertFalse(remote.called)
    }

    private fun thread(id: String, updatedAt: Long) = ChatThread(
        id = id,
        title = id,
        createdAtMillis = updatedAt,
        updatedAtMillis = updatedAt,
    )

    private fun message(
        id: String,
        role: ChatRole,
        text: String,
        imagePath: String? = null,
    ) = ChatMessage(id, role, text, imagePath, createdAtMillis = 1)

    private class FakeHistory(
        private var value: List<ChatThread> = emptyList(),
    ) : DeepSeekHistoryDataSource {
        override suspend fun load(): List<ChatThread> = value
        override suspend fun save(threads: List<ChatThread>) { value = threads }
    }

    private class FakeRemote(
        private val events: Flow<DeepSeekStreamEvent> = flowOf(DeepSeekStreamEvent.Completed),
    ) : DeepSeekRemoteDataSource {
        var called = false
        var received: List<PromptMessage> = emptyList()
        override fun stream(messages: List<PromptMessage>): Flow<DeepSeekStreamEvent> {
            called = true
            received = messages
            return events
        }
    }
}
