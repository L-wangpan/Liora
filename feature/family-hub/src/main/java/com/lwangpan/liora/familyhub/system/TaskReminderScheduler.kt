package com.lwangpan.liora.familyhub.system

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.lwangpan.liora.familyhub.R
import com.lwangpan.liora.familyhub.data.PreferencesFamilyHubDataSource
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.presentation.TaskDetailActivity
import java.time.LocalDateTime
import java.time.ZoneId
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class TaskReminderScheduler(private val context: Context) {
    private val alarmManager = context.getSystemService(AlarmManager::class.java)
    private val preferences = context.getSharedPreferences(SCHEDULE_PREFERENCES, Context.MODE_PRIVATE)

    fun sync(tasks: List<FamilyTask>, now: LocalDateTime = LocalDateTime.now()) {
        val future = FamilyHubRules.futureReminderTasks(tasks, now).associateBy(FamilyTask::id)
        val previous = preferences.getStringSet(KEY_SCHEDULED_IDS, emptySet()).orEmpty()
        (previous - future.keys).forEach(::cancel)
        future.values.forEach(::schedule)
        preferences.edit().putStringSet(KEY_SCHEDULED_IDS, future.keys).apply()
    }

    private fun schedule(task: FamilyTask) {
        val triggerAt = task.reminderAt?.atZone(ZoneId.systemDefault())?.toInstant()?.toEpochMilli() ?: return
        val operation = reminderPendingIntent(task)
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || alarmManager.canScheduleExactAlarms()) {
            alarmManager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, operation)
        } else {
            alarmManager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, operation)
        }
    }

    private fun cancel(taskId: String) {
        alarmManager.cancel(PendingIntent.getBroadcast(
            context,
            taskId.hashCode(),
            Intent(context, TaskReminderReceiver::class.java).setData(reminderUri(taskId)),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        ))
    }

    private fun reminderPendingIntent(task: FamilyTask): PendingIntent = PendingIntent.getBroadcast(
        context,
        task.id.hashCode(),
        Intent(context, TaskReminderReceiver::class.java).apply {
            data = reminderUri(task.id)
            putExtra(TaskDetailActivity.EXTRA_TASK_ID, task.id)
            putExtra(TaskDetailActivity.EXTRA_TITLE, task.title)
            putExtra(TaskDetailActivity.EXTRA_DUE_DATE, task.dueDate?.toString())
            putExtra(TaskDetailActivity.EXTRA_DETAILS, task.details)
            putExtra(TaskDetailActivity.EXTRA_REMINDER_AT, task.reminderAt?.toString())
            putStringArrayListExtra(TaskDetailActivity.EXTRA_TAGS, ArrayList(task.tags))
        },
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )

    private fun reminderUri(taskId: String): Uri = Uri.parse("liora://task-reminder/$taskId")

    private companion object {
        const val SCHEDULE_PREFERENCES = "family_hub_reminder_schedule"
        const val KEY_SCHEDULED_IDS = "scheduled_ids"
    }
}

class TaskReminderReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        createChannel(context)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) return
        val taskId = intent.getStringExtra(TaskDetailActivity.EXTRA_TASK_ID) ?: return
        val title = intent.getStringExtra(TaskDetailActivity.EXTRA_TITLE).orEmpty()
        val detailIntent = Intent(context, TaskDetailActivity::class.java).apply {
            putExtras(intent)
            putExtra(TaskDetailActivity.EXTRA_EDITOR_KIND, TaskDetailActivity.EDITOR_KIND_TASK)
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val contentIntent = PendingIntent.getActivity(
            context,
            taskId.hashCode(),
            detailIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        NotificationManagerCompat.from(context).notify(
            taskId.hashCode(),
            NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_hub_bell)
                .setContentTitle(context.getString(R.string.hub_reminder_notification_title))
                .setContentText(context.getString(R.string.hub_reminder_notification_text, title))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .setContentIntent(contentIntent)
                .build(),
        )
    }

    private fun createChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            context.getSystemService(NotificationManager::class.java).createNotificationChannel(
                NotificationChannel(
                    CHANNEL_ID,
                    context.getString(R.string.hub_reminder_channel_name),
                    NotificationManager.IMPORTANCE_HIGH,
                ),
            )
        }
    }

    private companion object { const val CHANNEL_ID = "family_task_reminders" }
}

class TaskReminderBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED) return
        val pendingResult = goAsync()
        CoroutineScope(SupervisorJob() + Dispatchers.IO).launch {
            try {
                val snapshot = PreferencesFamilyHubDataSource(
                    context.getSharedPreferences("liora_family_hub", Context.MODE_PRIVATE),
                    Dispatchers.IO,
                ).read()
                TaskReminderScheduler(context).sync(snapshot.tasks)
            } finally {
                pendingResult.finish()
            }
        }
    }
}
