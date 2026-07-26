package com.lwangpan.liora.familyhub

import android.content.Context
import androidx.core.content.FileProvider
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.lwangpan.liora.familyhub.data.FamilyHubBackupService
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.TaskAttachmentType
import java.io.File
import java.time.LocalDate
import java.time.LocalDateTime
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class FamilyHubBackupServiceTest {
    @Test
    fun exportAndImportRestoreCompleteSnapshotAndMedia() = runBlocking {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val root = File(context.filesDir, "family_hub_media/test").apply {
            deleteRecursively()
            mkdirs()
        }
        val image = File(root, "source.jpg").apply { writeBytes(byteArrayOf(1, 2, 3, 4)) }
        val imageUri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.familyhub.files",
            image,
        )
        val backup = File(root, "backup.liora")
        val backupUri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.familyhub.files",
            backup,
        )
        val expected = FamilyHubSnapshot(
            tasks = listOf(FamilyTask(
                "task",
                "收拾行李",
                details = "准备换手机",
                tags = listOf("家庭"),
                reminderAt = LocalDateTime.of(2026, 7, 27, 9, 15),
            )),
            growthRecords = listOf(GrowthRecord(
                "growth",
                "第一次旅行",
                date = LocalDate.of(2026, 7, 26),
                details = "海边",
                attachments = listOf(TaskAttachment(imageUri.toString(), TaskAttachmentType.IMAGE)),
            )),
            taskTags = listOf("家庭"),
        )
        val service = FamilyHubBackupService(context, Dispatchers.IO)

        val summary = service.export(expected, backupUri)
        val restored = service.import(backupUri)

        assertEquals(1, summary.mediaCount)
        assertEquals(expected.tasks, restored.tasks)
        assertEquals(expected.growthRecords.single().copy(
            attachments = restored.growthRecords.single().attachments,
        ), restored.growthRecords.single())
        assertTrue(restored.growthRecords.single().attachments.single().uri.startsWith("content://"))
        assertEquals(expected.taskTags, restored.taskTags)
    }
}
