package com.lwangpan.liora.familyhub.system

import android.content.Intent
import android.provider.CalendarContract
import com.lwangpan.liora.familyhub.domain.FamilyTask
import java.time.LocalTime
import java.time.ZoneId

object TaskCalendarIntentFactory {
    fun create(task: FamilyTask): Intent {
        val date = requireNotNull(task.dueDate)
        val hasTime = task.reminderAt != null
        val start = (task.reminderAt ?: date.atTime(LocalTime.MIDNIGHT))
            .atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
        return Intent(Intent.ACTION_INSERT).setData(CalendarContract.Events.CONTENT_URI).apply {
            putExtra(CalendarContract.Events.TITLE, task.title)
            putExtra(CalendarContract.Events.DESCRIPTION, task.details)
            putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME, start)
            putExtra(CalendarContract.EXTRA_EVENT_END_TIME, start + if (hasTime) HOUR_MILLIS else DAY_MILLIS)
            putExtra(CalendarContract.EXTRA_EVENT_ALL_DAY, !hasTime)
        }
    }

    private const val HOUR_MILLIS = 3_600_000L
    private const val DAY_MILLIS = 86_400_000L
}
