package com.lwangpan.liora.nanobanana.data

import android.content.SharedPreferences
import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord
import com.lwangpan.liora.nanobanana.domain.ImageGenerationStatus
import com.lwangpan.liora.nanobanana.domain.ImageTaskResult
import com.lwangpan.liora.network.NetworkClient
import com.lwangpan.liora.network.NetworkRequest
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

class HttpNanoBananaDataSource(
    private val apiKey: String,
    private val networkClient: NetworkClient,
) : NanoBananaRemoteDataSource {
    override suspend fun submit(prompt: String): ImageTaskResult = request(
        path = "generate/",
        body = JSONObject().put("mediaType", "image")
            .put("model", "nanobanana-2")
            .put("prompt", prompt)
            .put("scene", "text-to-image")
            .put("options", JSONObject().put("aspectRatio", "1:1")),
    )

    override suspend fun query(taskId: String): ImageTaskResult =
        request("query/", JSONObject().put("taskId", taskId))

    private suspend fun request(path: String, body: JSONObject): ImageTaskResult {
        if (apiKey.isBlank()) throw NanoBananaException("未配置 NanoBanana API Key")
        val response = networkClient.execute(NetworkRequest(
            url = BASE_URL + path,
            method = "POST",
            headers = mapOf("Authorization" to "Bearer $apiKey", "Content-Type" to "application/json"),
            body = body.toString(),
        ))
        if (response.body.isBlank()) throw NanoBananaException("服务响应为空")
        val root = runCatching { JSONObject(response.body) }
            .getOrElse { throw NanoBananaException("服务响应格式错误") }
        if (response.statusCode !in 200..299 || root.optInt("code", -1) != 0) {
            throw NanoBananaException(root.optString("message", "请求失败"))
        }
        val data = root.optJSONObject("data") ?: throw NanoBananaException("服务响应格式错误")
        val images = data.optJSONArray("outputImages")?.let { array ->
            buildList { for (index in 0 until array.length()) add(array.getString(index)) }
        }.orEmpty()
        return ImageTaskResult(
            taskId = data.optString("id"), status = data.optString("status"), outputImages = images,
            message = data.optString("message").ifBlank { root.optString("message").ifBlank { null } },
        )
    }

    private companion object {
        const val BASE_URL = "https://www.nano-banana.cn/api/ai/"
    }
}

class PreferencesNanoBananaHistoryDataSource(
    private val preferences: SharedPreferences,
    private val ioDispatcher: CoroutineDispatcher,
) : NanoBananaHistoryDataSource {
    override suspend fun load(): List<ImageGenerationRecord> = withContext(ioDispatcher) {
        runCatching {
            val array = JSONArray(preferences.getString(KEY_HISTORY, "[]"))
            buildList {
                for (index in 0 until array.length()) {
                    val item = array.getJSONObject(index)
                    add(ImageGenerationRecord(
                        id = item.getString("id"), prompt = item.getString("prompt"),
                        createdAtMillis = item.getLong("createdAtMillis"),
                        status = ImageGenerationStatus.valueOf(item.getString("status")),
                        taskId = item.optString("taskId").ifBlank { null },
                        imageUrl = item.optString("imageUrl").ifBlank { null },
                        errorMessage = item.optString("errorMessage").ifBlank { null },
                    ))
                }
            }
        }.getOrDefault(emptyList())
    }

    override suspend fun save(records: List<ImageGenerationRecord>) = withContext(ioDispatcher) {
        val array = JSONArray()
        records.forEach { value ->
            array.put(JSONObject().put("id", value.id).put("prompt", value.prompt)
                .put("createdAtMillis", value.createdAtMillis).put("status", value.status.name)
                .put("taskId", value.taskId ?: "").put("imageUrl", value.imageUrl ?: "")
                .put("errorMessage", value.errorMessage ?: ""))
        }
        preferences.edit().putString(KEY_HISTORY, array.toString()).apply()
    }

    private companion object { const val KEY_HISTORY = "nano_banana_history_v1" }
}

class NetworkNanoBananaImageDataSource(
    private val networkClient: NetworkClient,
) : NanoBananaImageDataSource {
    override suspend fun download(url: String): ByteArray {
        val response = networkClient.execute(NetworkRequest(url = url, method = "GET"))
        if (response.statusCode !in 200..299) throw NanoBananaException("图片加载失败")
        return response.bodyBytes
    }
}
