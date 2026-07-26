package com.lwangpan.liora.deepseek

import com.lwangpan.liora.deepseek.data.DeepSeekProtocolException
import com.lwangpan.liora.deepseek.data.DeepSeekSseParser
import com.lwangpan.liora.deepseek.domain.DeepSeekStreamEvent
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DeepSeekStreamParserTest {
    @Test fun parsesContentDelta() {
        val event = DeepSeekSseParser.parse(
            "data: {\"choices\":[{\"delta\":{\"content\":\"你好\"},\"finish_reason\":null}]}",
        )

        assertEquals(DeepSeekStreamEvent.Content("你好"), event)
    }

    @Test fun parsesDoneMarker() {
        assertEquals(DeepSeekStreamEvent.Completed, DeepSeekSseParser.parse("data: [DONE]"))
    }

    @Test fun ignoresCommentsEmptyDeltasAndUsageFrames() {
        assertNull(DeepSeekSseParser.parse(": keep-alive"))
        assertNull(DeepSeekSseParser.parse("data: {\"choices\":[]}"))
        assertNull(DeepSeekSseParser.parse(
            "data: {\"choices\":[{\"delta\":{\"content\":\"\"},\"finish_reason\":null}]}",
        ))
    }

    @Test(expected = DeepSeekProtocolException::class)
    fun rejectsMalformedDataFrame() {
        DeepSeekSseParser.parse("data: {broken")
    }
}
