package com.lwangpan.liora.familyhub.data

import android.content.Context
import android.net.Uri
import androidx.core.content.FileProvider
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import java.io.File
import java.util.UUID
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.withContext
import org.json.JSONObject

class FamilyHubBackupService(
    private val context: Context,
    private val ioDispatcher: CoroutineDispatcher,
) {
    suspend fun export(snapshot: FamilyHubSnapshot, destination: Uri): BackupSummary = withContext(ioDispatcher) {
        val stagingDir = File(context.cacheDir, "family_hub_backup/${UUID.randomUUID()}").apply { mkdirs() }
        val media = linkedMapOf<String, File>()
        var index = 0
        fun packaged(attachment: TaskAttachment): TaskAttachment? {
            val entry = "media/${index++}.${if (attachment.type.name == "IMAGE") "jpg" else "mp4"}"
            return runCatching {
                val staged = File(stagingDir, entry.removePrefix("media/"))
                context.contentResolver.openInputStream(Uri.parse(attachment.uri))?.use { input ->
                    staged.outputStream().use(input::copyTo)
                } ?: error("media unavailable")
                media[entry] = staged
                attachment.copy(uri = "$BACKUP_URI_PREFIX$entry")
            }.getOrNull()
        }
        val portable = snapshot.copy(
            tasks = snapshot.tasks.map { it.copy(attachments = it.attachments.mapNotNull(::packaged)) },
            growthRecords = snapshot.growthRecords.map { it.copy(attachments = it.attachments.mapNotNull(::packaged)) },
        )
        try {
            context.contentResolver.openOutputStream(destination, "w")?.use { output ->
                ZipOutputStream(output).use { zip ->
                    media.forEach { (entryName, staged) ->
                        zip.putNextEntry(ZipEntry(entryName))
                        staged.inputStream().use { it.copyTo(zip) }
                        zip.closeEntry()
                    }
                    zip.putNextEntry(ZipEntry(MANIFEST_ENTRY))
                    zip.write(JSONObject().apply {
                        put("format", FORMAT)
                        put("version", VERSION)
                        put("snapshot", FamilyHubSnapshotJsonCodec.encode(portable))
                    }.toString().toByteArray(Charsets.UTF_8))
                    zip.closeEntry()
                }
            } ?: error("cannot open backup destination")
            BackupSummary(media.size)
        } finally {
            stagingDir.deleteRecursively()
        }
    }

    suspend fun import(source: Uri): FamilyHubSnapshot = withContext(ioDispatcher) {
        val restoreDir = File(context.filesDir, "family_hub_media/${System.currentTimeMillis()}").apply { mkdirs() }
        val mediaUris = mutableMapOf<String, String>()
        var manifest: JSONObject? = null
        try {
            var entryCount = 0
            var extractedBytes = 0L
            context.contentResolver.openInputStream(source)?.use { input ->
                ZipInputStream(input).use { zip ->
                    var entry = zip.nextEntry
                    while (entry != null) {
                        require(++entryCount <= MAX_ARCHIVE_ENTRIES) { "too many backup entries" }
                        when {
                            entry.name == MANIFEST_ENTRY -> manifest = JSONObject(zip.readBytes().toString(Charsets.UTF_8))
                            !entry.isDirectory && entry.name.startsWith("media/") -> {
                                val fileName = entry.name.removePrefix("media/")
                                require(fileName.isNotBlank() && '/' !in fileName && '\\' !in fileName)
                                val file = File(restoreDir, fileName)
                                file.outputStream().use { output ->
                                    val buffer = ByteArray(DEFAULT_BUFFER_SIZE)
                                    var count = zip.read(buffer)
                                    while (count >= 0) {
                                        extractedBytes += count
                                        require(extractedBytes <= MAX_EXTRACTED_BYTES) { "backup is too large" }
                                        output.write(buffer, 0, count)
                                        count = zip.read(buffer)
                                    }
                                }
                                mediaUris[entry.name] = FileProvider.getUriForFile(
                                    context,
                                    "${context.packageName}.familyhub.files",
                                    file,
                                ).toString()
                            }
                        }
                        zip.closeEntry()
                        entry = zip.nextEntry
                    }
                }
            } ?: error("cannot open backup")
            val root = requireNotNull(manifest) { "missing manifest" }
            require(root.optString("format") == FORMAT) { "unsupported backup format" }
            require(root.optInt("version") == VERSION) { "unsupported backup version" }
            FamilyHubSnapshotJsonCodec.decode(root.getJSONObject("snapshot")).rewriteBackupUris(mediaUris)
        } catch (error: Exception) {
            restoreDir.deleteRecursively()
            throw error
        }
    }

    private fun FamilyHubSnapshot.rewriteBackupUris(mediaUris: Map<String, String>): FamilyHubSnapshot {
        fun restored(attachments: List<TaskAttachment>) = attachments.mapNotNull { attachment ->
            val entry = attachment.uri.removePrefix(BACKUP_URI_PREFIX)
            mediaUris[entry]?.let { attachment.copy(uri = it) }
        }
        return copy(
            tasks = tasks.map { it.copy(attachments = restored(it.attachments)) },
            growthRecords = growthRecords.map { it.copy(attachments = restored(it.attachments)) },
        )
    }

    data class BackupSummary(val mediaCount: Int)

    private companion object {
        const val FORMAT = "liora-family-hub"
        const val VERSION = 1
        const val MANIFEST_ENTRY = "manifest.json"
        const val BACKUP_URI_PREFIX = "backup://"
        const val MAX_ARCHIVE_ENTRIES = 500
        const val MAX_EXTRACTED_BYTES = 2_000_000_000L
    }
}
