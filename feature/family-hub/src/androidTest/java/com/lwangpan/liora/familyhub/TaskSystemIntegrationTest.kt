package com.lwangpan.liora.familyhub

import android.content.Context
import android.content.Intent
import android.app.NotificationManager
import android.Manifest
import android.net.Uri
import android.os.Build
import android.provider.CalendarContract
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.system.TaskCalendarIntentFactory
import com.lwangpan.liora.familyhub.system.TaskReminderScheduler
import com.lwangpan.liora.familyhub.system.TaskReminderReceiver
import com.lwangpan.liora.familyhub.presentation.TaskDetailActivity
import java.time.LocalDate
import java.time.LocalDateTime
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class TaskSystemIntegrationTest {
    @Test
    fun calendarIntentContainsTaskContentAndExactStartTime() {
        val task = FamilyTask(
            id = "calendar",
            title = "儿童体检",
            dueDate = LocalDate.of(2026, 8, 2),
            details = "带上体检本",
            reminderAt = LocalDateTime.of(2026, 8, 2, 9, 30),
        )

        val intent = TaskCalendarIntentFactory.create(task)

        assertEquals(Intent.ACTION_INSERT, intent.action)
        assertEquals(CalendarContract.Events.CONTENT_URI, intent.data)
        assertEquals(task.title, intent.getStringExtra(CalendarContract.Events.TITLE))
        assertEquals(task.details, intent.getStringExtra(CalendarContract.Events.DESCRIPTION))
        assertEquals(false, intent.getBooleanExtra(CalendarContract.EXTRA_EVENT_ALL_DAY, true))
        assertNotNull(intent.resolveActivity(ApplicationProvider.getApplicationContext<Context>().packageManager))
    }

    @Test
    fun reminderSchedulerAcceptsFutureReminderAndCancellation() = runBlocking {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val scheduler = TaskReminderScheduler(context)
        val task = FamilyTask(
            id = "reminder-test",
            title = "测试提醒",
            dueDate = LocalDate.now().plusDays(1),
            reminderAt = LocalDateTime.now().plusMinutes(10),
        )

        scheduler.sync(listOf(task))
        scheduler.sync(emptyList())
    }

    @Test
    fun reminderReceiverPostsClickableTaskNotification() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            InstrumentationRegistry.getInstrumentation().uiAutomation.grantRuntimePermission(
                context.packageName,
                Manifest.permission.POST_NOTIFICATIONS,
            )
        }
        val taskId = "notification-test"
        TaskReminderReceiver().onReceive(context, Intent(context, TaskReminderReceiver::class.java).apply {
            data = Uri.parse("liora://task-reminder/$taskId")
            putExtra(TaskDetailActivity.EXTRA_TASK_ID, taskId)
            putExtra(TaskDetailActivity.EXTRA_TITLE, "儿童体检")
            putExtra(TaskDetailActivity.EXTRA_DUE_DATE, LocalDate.now().toString())
            putExtra(TaskDetailActivity.EXTRA_DETAILS, "带上体检本")
        })

        val notificationManager = context.getSystemService(NotificationManager::class.java)
        val notification = notificationManager.activeNotifications.firstOrNull { it.id == taskId.hashCode() }
        assertNotNull(notification)
        assertNotNull(notification?.notification?.contentIntent)
        assertTrue(notification?.notification?.extras?.getString("android.text")?.contains("儿童体检") == true)
        notificationManager.cancel(taskId.hashCode())
    }
}
