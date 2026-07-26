package com.lwangpan.liora.familyhub.data

import android.content.SharedPreferences
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.TaskAttachmentType
import java.time.LocalDate
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

class PreferencesFamilyHubDataSource(
    private val preferences: SharedPreferences,
    private val ioDispatcher: CoroutineDispatcher,
) : FamilyHubDataSource {
    override suspend fun read(): FamilyHubSnapshot = withContext(ioDispatcher) {
        val raw = preferences.getString(KEY_SNAPSHOT, null) ?: return@withContext FamilyHubSnapshot()
        FamilyHubSnapshotJsonCodec.decode(JSONObject(raw))
    }

    override suspend fun write(snapshot: FamilyHubSnapshot) = withContext(ioDispatcher) {
        check(preferences.edit().putString(KEY_SNAPSHOT, FamilyHubSnapshotJsonCodec.encode(snapshot).toString()).commit()) {
            "无法保存家庭数据"
        }
    }

    private companion object {
        const val KEY_SNAPSHOT = "family_hub_snapshot"
    }
}

internal object FamilyHubSnapshotJsonCodec {
    fun encode(snapshot: FamilyHubSnapshot): JSONObject = JSONObject().apply {
        put("tasks", JSONArray().apply {
            snapshot.tasks.forEach { task ->
                put(JSONObject().apply {
                    put("id", task.id)
                    put("title", task.title)
                    put("category", task.category.name)
                    put("priority", task.priority.name)
                    put("status", task.status.name)
                    put("dueDate", task.dueDate?.toString())
                    put("details", task.details)
                    put("tags", JSONArray(task.tags))
                    put("reminderAt", task.reminderAt?.toString())
                    put("attachments", JSONArray().apply {
                        task.attachments.forEach { attachment ->
                            put(JSONObject().apply {
                                put("uri", attachment.uri)
                                put("type", attachment.type.name)
                            })
                        }
                    })
                })
            }
        })
        put("growthRecords", JSONArray().apply {
            snapshot.growthRecords.forEach { record ->
                put(JSONObject().apply {
                    put("id", record.id)
                    put("title", record.title)
                    put("type", record.type.name)
                    put("date", record.date.toString())
                    put("details", record.details)
                    put("attachments", encodeAttachments(record.attachments))
                })
            }
        })
        put("taskTags", JSONArray(snapshot.taskTags))
    }

    private fun encodeAttachments(attachments: List<TaskAttachment>) = JSONArray().apply {
        attachments.forEach { attachment ->
            put(JSONObject().apply {
                put("uri", attachment.uri)
                put("type", attachment.type.name)
            })
        }
    }

    fun decode(json: JSONObject): FamilyHubSnapshot {
        val tasksJson = json.optJSONArray("tasks") ?: JSONArray()
        val tasks = buildList {
            for (index in 0 until tasksJson.length()) {
                val item = tasksJson.getJSONObject(index)
                add(
                    FamilyTask(
                        id = item.getString("id"),
                        title = item.getString("title"),
                        category = TaskCategory.valueOf(item.getString("category")),
                        priority = TaskPriority.valueOf(item.getString("priority")),
                        status = TaskStatus.valueOf(item.getString("status")),
                        dueDate = item.optString("dueDate").takeIf { it.isNotBlank() && it != "null" }
                            ?.let(LocalDate::parse),
                        details = item.optString("details", ""),
                        attachments = item.optJSONArray("attachments")?.let { attachmentsJson ->
                            buildList {
                                for (attachmentIndex in 0 until attachmentsJson.length()) {
                                    val attachment = attachmentsJson.getJSONObject(attachmentIndex)
                                    add(
                                        TaskAttachment(
                                            uri = attachment.getString("uri"),
                                            type = TaskAttachmentType.valueOf(attachment.getString("type")),
                                        ),
                                    )
                                }
                            }
                        }.orEmpty(),
                        tags = item.optJSONArray("tags")?.toStringList().orEmpty(),
                        reminderAt = item.optString("reminderAt").takeIf { it.isNotBlank() && it != "null" }
                            ?.let(java.time.LocalDateTime::parse),
                    ),
                )
            }
        }
        val growthJson = json.optJSONArray("growthRecords") ?: JSONArray()
        val growth = buildList {
            for (index in 0 until growthJson.length()) {
                val item = growthJson.getJSONObject(index)
                add(
                    GrowthRecord(
                        id = item.getString("id"),
                        title = item.getString("title"),
                        type = GrowthRecordType.valueOf(item.getString("type")),
                        date = LocalDate.parse(item.getString("date")),
                        details = item.optString("details", ""),
                        attachments = item.optJSONArray("attachments")?.decodeAttachments().orEmpty(),
                    ),
                )
            }
        }
        return FamilyHubSnapshot(tasks, growth, json.optJSONArray("taskTags")?.toStringList().orEmpty())
    }

    private fun JSONArray.toStringList(): List<String> =
        buildList { for (index in 0 until length()) add(getString(index)) }

    private fun JSONArray.decodeAttachments(): List<TaskAttachment> = buildList {
        for (index in 0 until length()) {
            val attachment = getJSONObject(index)
            add(TaskAttachment(attachment.getString("uri"), TaskAttachmentType.valueOf(attachment.getString("type"))))
        }
    }

}
