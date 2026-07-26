package com.lwangpan.liora.network

import java.io.IOException
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody

class OkHttpNetworkClient internal constructor(
    private val client: OkHttpClient = OkHttpClient(),
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
) : NetworkClient {
    constructor() : this(OkHttpClient(), Dispatchers.IO)
    override suspend fun execute(request: NetworkRequest): NetworkResponse = withContext(ioDispatcher) {
        val builder = Request.Builder().url(request.url)
        request.headers.forEach(builder::addHeader)
        val body = request.body?.toRequestBody(JSON_MEDIA_TYPE)
        builder.method(request.method, body)
        try {
            client.newCall(builder.build()).execute().use { response ->
                val bytes = response.body?.bytes() ?: byteArrayOf()
                NetworkResponse(response.code, bytes.toString(Charsets.UTF_8), bytes)
            }
        } catch (error: IOException) {
            throw NetworkException("Network request failed", error)
        }
    }

    private companion object {
        val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()
    }
}
