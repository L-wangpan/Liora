package com.lwangpan.liora.network

import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.flow.toList
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Test

class OkHttpNetworkClientTest {
    private val server = MockWebServer()

    @After fun close() = server.close()

    @Test fun executesPostWithHeadersAndBody() = runTest {
        server.enqueue(MockResponse().setResponseCode(202).setBody("accepted"))
        val client = OkHttpNetworkClient(OkHttpClient(), StandardTestDispatcher(testScheduler))
        val response = client.execute(NetworkRequest(
            url = server.url("/generate").toString(), method = "POST",
            headers = mapOf("Authorization" to "Bearer test"), body = "{\"prompt\":\"hi\"}",
        ))
        val request = server.takeRequest()
        assertEquals("POST", request.method)
        assertEquals("Bearer test", request.getHeader("Authorization"))
        assertEquals("{\"prompt\":\"hi\"}", request.body.readUtf8())
        assertEquals(202, response.statusCode)
        assertEquals("accepted", response.body)
    }

    @Test fun streamsResponseLinesInOrder() = runTest {
        server.enqueue(MockResponse().setResponseCode(200).setBody("data: first\n\ndata: second\n"))
        val client = OkHttpNetworkClient(OkHttpClient(), StandardTestDispatcher(testScheduler))

        val lines = client.executeLineStream(
            NetworkRequest(url = server.url("/chat").toString(), method = "GET"),
        ).toList()

        assertEquals(listOf("data: first", "", "data: second"), lines)
    }
}
