package com.lwangpan.liora.network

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
}

class NetworkException(message: String, cause: Throwable? = null) : Exception(message, cause)
