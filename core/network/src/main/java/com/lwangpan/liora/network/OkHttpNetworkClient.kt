package com.lwangpan.liora.network

import java.io.IOException
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.withContext
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.RequestBody.Companion.toRequestBody

class OkHttpNetworkClient internal constructor(
    private val client: OkHttpClient = OkHttpClient(),
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
) : NetworkClient {
    constructor() : this(OkHttpClient(), Dispatchers.IO)
    override suspend fun execute(request: NetworkRequest): NetworkResponse = withContext(ioDispatcher) {
        try {
            client.newCall(request.toOkHttpRequest()).execute().use { response ->
                val bytes = response.body?.bytes() ?: byteArrayOf()
                NetworkResponse(response.code, bytes.toString(Charsets.UTF_8), bytes)
            }
        } catch (error: IOException) {
            throw NetworkException("Network request failed", error)
        }
    }

    override fun executeLineStream(request: NetworkRequest): Flow<String> = callbackFlow {
        val call = client.newCall(request.toOkHttpRequest())
        call.enqueue(object : Callback {
            override fun onFailure(call: Call, error: IOException) {
                if (!call.isCanceled()) close(NetworkException("Network request failed", error))
            }

            override fun onResponse(call: Call, response: Response) {
                response.use {
                if (!response.isSuccessful) {
                    val body = response.body?.string().orEmpty()
                        close(NetworkException(
                        message = body.ifBlank { "HTTP ${response.code}" },
                        statusCode = response.code,
                        ))
                        return
                }
                    val source = response.body?.source() ?: run {
                        close(NetworkException("Network response body is empty"))
                        return
                    }
                while (!source.exhausted()) {
                        val line = source.readUtf8Line() ?: break
                        if (trySend(line).isFailure) break
                    }
                    close()
                }
            }
        })
        awaitClose { call.cancel() }
    }

    private fun NetworkRequest.toOkHttpRequest(): Request {
        val builder = Request.Builder().url(url)
        headers.forEach(builder::addHeader)
        val requestBody = body?.toRequestBody(JSON_MEDIA_TYPE)
        return builder.method(method, requestBody).build()
    }

    private companion object {
        val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()
    }
}
