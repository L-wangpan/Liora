package com.lwangpan.liora.network

import kotlinx.coroutines.flow.Flow

data class NetworkRequest(
    val url: String,
    val method: String,
    val headers: Map<String, String> = emptyMap(),
    val body: String? = null,
)

data class NetworkResponse(
    val statusCode: Int,
    val body: String,
    val bodyBytes: ByteArray = body.toByteArray(),
)

interface NetworkClient {
    suspend fun execute(request: NetworkRequest): NetworkResponse
    fun executeLineStream(request: NetworkRequest): Flow<String>
}

class NetworkException(
    message: String,
    cause: Throwable? = null,
    val statusCode: Int? = null,
) : Exception(message, cause)
