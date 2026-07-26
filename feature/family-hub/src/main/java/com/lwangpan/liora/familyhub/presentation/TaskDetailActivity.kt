package com.lwangpan.liora.familyhub.presentation

import android.app.DatePickerDialog
import android.app.TimePickerDialog
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.EditText
import android.widget.CheckBox
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import com.lwangpan.liora.familyhub.R
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import com.lwangpan.liora.familyhub.domain.TaskAttachment
import com.lwangpan.liora.familyhub.domain.TaskAttachmentType
import com.lwangpan.liora.familyhub.domain.TaskCategory
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import com.lwangpan.liora.familyhub.system.TaskCalendarIntentFactory
import java.time.format.DateTimeFormatter

class TaskDetailActivity : ComponentActivity() {
    private val attachments = mutableListOf<TaskAttachment>()
    private var selectedDate = LocalDate.now()
    private var editing = false
    private var taskId: String? = null
    private val selectedTags = linkedSetOf<String>()
    private val tagCatalog = linkedSetOf<String>()
    private var isGrowthEditor = false
    private var growthType = GrowthRecordType.MILESTONE
    private var reminderTime = LocalTime.of(9, 0)

    private val mediaPicker = registerForActivityResult(
        ActivityResultContracts.PickMultipleVisualMedia(MAX_MEDIA_ATTACHMENTS),
    ) { uris ->
        uris.forEach { uri ->
            runCatching {
                contentResolver.takePersistableUriPermission(
                    uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION,
                )
            }
            val type = if (contentResolver.getType(uri)?.startsWith("video/") == true) {
                TaskAttachmentType.VIDEO
            } else {
                TaskAttachmentType.IMAGE
            }
            if (attachments.none { it.uri == uri.toString() }) {
                attachments += TaskAttachment(uri.toString(), type)
            }
        }
        renderAttachments()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
                setShowWhenLocked(true)
                setTurnScreenOn(true)
            } else {
                @Suppress("DEPRECATION")
                window.addFlags(
                    WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or
                        WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON,
                )
            }
        }
        setContentView(R.layout.activity_task_detail)

        taskId = intent.getStringExtra(EXTRA_TASK_ID)
        isGrowthEditor = intent.getStringExtra(EXTRA_EDITOR_KIND) == EDITOR_KIND_GROWTH
        growthType = intent.getStringExtra(EXTRA_GROWTH_TYPE)?.let(GrowthRecordType::valueOf)
            ?: GrowthRecordType.MILESTONE
        editing = taskId == null || intent.getBooleanExtra(EXTRA_START_EDITING, false)
        selectedDate = intent.getStringExtra(EXTRA_DUE_DATE)
            ?.let(LocalDate::parse)
            ?: LocalDate.now()
        intent.getStringExtra(EXTRA_REMINDER_AT)?.let(LocalDateTime::parse)?.also {
            reminderTime = it.toLocalTime()
        }
        attachments += decodeAttachments(intent)
        if (!isGrowthEditor) {
            selectedTags += intent.getStringArrayListExtra(EXTRA_TAGS).orEmpty()
            tagCatalog += defaultTags()
            tagCatalog += intent.getStringArrayListExtra(EXTRA_AVAILABLE_TAGS).orEmpty()
            tagCatalog += selectedTags
        }

        findViewById<EditText>(R.id.task_detail_title_input)
            .setText(intent.getStringExtra(EXTRA_TITLE).orEmpty())
        findViewById<EditText>(R.id.task_detail_details_input)
            .setText(intent.getStringExtra(EXTRA_DETAILS).orEmpty())
        if (isGrowthEditor) {
            findViewById<EditText>(R.id.task_detail_title_input).setHint(R.string.hub_growth_title_hint)
            findViewById<EditText>(R.id.task_detail_details_input).setHint(R.string.hub_growth_details_hint)
        }
        findViewById<View>(R.id.task_detail_back).setOnClickListener { finish() }
        findViewById<View>(R.id.task_detail_date_input).setOnClickListener {
            if (editing) showDatePicker()
        }
        findViewById<View>(R.id.task_detail_add_media).setOnClickListener {
            mediaPicker.launch(
                PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo),
            )
        }
        findViewById<View>(R.id.task_detail_add_tag).setOnClickListener { showAddTagDialog() }
        findViewById<CheckBox>(R.id.task_detail_reminder_enabled).apply {
            isChecked = intent.hasExtra(EXTRA_REMINDER_AT)
            setOnCheckedChangeListener { _, _ -> renderReminder() }
        }
        findViewById<View>(R.id.task_detail_reminder_time).setOnClickListener {
            if (editing && findViewById<CheckBox>(R.id.task_detail_reminder_enabled).isChecked) showTimePicker()
        }
        findViewById<View>(R.id.task_detail_add_calendar).setOnClickListener { openCalendarEditor() }
        findViewById<View>(R.id.task_detail_primary_action).setOnClickListener {
            if (editing) save() else {
                editing = true
                renderMode()
            }
        }
        renderDate()
        findViewById<TextView>(R.id.task_detail_title_label).setText(if (isGrowthEditor) R.string.hub_growth_title_label else R.string.hub_task_title_label)
        findViewById<TextView>(R.id.task_detail_details_label).setText(if (isGrowthEditor) R.string.hub_growth_details_label else R.string.hub_task_details_label)
        findViewById<TextView>(R.id.task_detail_tags_label).setText(if (isGrowthEditor) R.string.hub_growth_type_label else R.string.hub_task_tags_label)
        renderMode()
        renderAttachments()
        renderTags()
        renderReminder()
    }

    private fun renderMode() {
        val title = findViewById<EditText>(R.id.task_detail_title_input)
        val details = findViewById<EditText>(R.id.task_detail_details_input)
        title.isEnabled = editing
        details.isEnabled = editing
        findViewById<View>(R.id.task_detail_add_media).visibility =
            if (editing) View.VISIBLE else View.GONE
        findViewById<View>(R.id.task_detail_add_tag).visibility =
            if (editing && !isGrowthEditor) View.VISIBLE else View.GONE
        findViewById<View>(R.id.task_detail_reminder_section).visibility =
            if (isGrowthEditor) View.GONE else View.VISIBLE
        findViewById<CheckBox>(R.id.task_detail_reminder_enabled).isEnabled = editing
        findViewById<TextView>(R.id.task_detail_page_title).setText(
            when {
                isGrowthEditor && taskId == null -> R.string.hub_growth_create_title
                isGrowthEditor && editing -> R.string.hub_growth_edit_title
                isGrowthEditor -> R.string.hub_growth_detail_title
                taskId == null -> R.string.hub_task_create_title
                editing -> R.string.hub_task_edit_title
                else -> R.string.hub_task_detail_title
            },
        )
        findViewById<TextView>(R.id.task_detail_primary_action).setText(
            if (editing) {
                if (isGrowthEditor) R.string.hub_growth_save else R.string.hub_task_save
            } else {
                if (isGrowthEditor) R.string.hub_growth_edit else R.string.hub_task_edit
            },
        )
        renderAttachments()
        renderTags()
        renderReminder()
    }

    private fun renderTags() {
        val list = findViewById<LinearLayout>(R.id.task_detail_tag_list)
        list.removeAllViews()
        val displayTags = if (isGrowthEditor) GrowthRecordType.entries.map(::growthTypeLabel) else tagCatalog.toList()
        displayTags.forEach { tag ->
            val type = if (isGrowthEditor) GrowthRecordType.entries.first { growthTypeLabel(it) == tag } else null
            list.addView(TextView(this).apply {
                text = tag
                isSelected = if (type != null) type == growthType else tag in selectedTags
                setTextColor(ContextCompat.getColor(this@TaskDetailActivity, if (isSelected) R.color.hub_white else R.color.hub_teal))
                background = ContextCompat.getDrawable(this@TaskDetailActivity, if (isSelected) R.drawable.hub_chip_selected else R.drawable.hub_chip_outline)
                gravity = Gravity.CENTER
                setPadding(dp(14), 0, dp(14), 0)
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)).apply { marginEnd = dp(8) }
                setOnClickListener {
                    if (editing) {
                        if (type != null) growthType = type
                        else if (tag in selectedTags) selectedTags.remove(tag) else selectedTags.add(tag)
                        renderTags()
                    }
                }
            })
        }
    }

    private fun growthTypeLabel(type: GrowthRecordType): String = getString(when (type) {
        GrowthRecordType.MILESTONE -> R.string.hub_growth_type_milestone
        GrowthRecordType.HABIT -> R.string.hub_growth_type_habit
        GrowthRecordType.LEARNING -> R.string.hub_growth_type_learning
        GrowthRecordType.FAMILY_ACTIVITY -> R.string.hub_growth_type_family
        GrowthRecordType.REVIEW -> R.string.hub_growth_type_review
    })

    private fun defaultTags(): List<String> = listOf(
        getString(R.string.hub_task_tag_family),
        getString(R.string.hub_task_tag_child),
        getString(R.string.hub_task_tag_important),
        getString(R.string.hub_task_tag_shopping),
        getString(R.string.hub_task_tag_learning),
    )

    private fun showAddTagDialog() {
        if (!editing) return
        val input = EditText(this).apply { hint = getString(R.string.hub_task_tag_hint); setSingleLine() }
        AlertDialog.Builder(this)
            .setTitle(R.string.hub_task_add_tag_title)
            .setView(input)
            .setNegativeButton(R.string.hub_task_cancel, null)
            .setPositiveButton(R.string.hub_task_add_tag_confirm) { _, _ ->
                val tag = input.text.toString().trim()
                if (tag.isNotEmpty()) {
                    val existing = tagCatalog.firstOrNull { it.equals(tag, ignoreCase = true) }
                    selectedTags += existing ?: tag
                    tagCatalog += existing ?: tag
                    renderTags()
                }
            }.show()
    }

    private fun renderDate() {
        findViewById<TextView>(R.id.task_detail_date_input).text =
            selectedDate.format(DATE_FORMATTER)
    }

    private fun showDatePicker() {
        DatePickerDialog(
            this,
            { _, year, month, day ->
                selectedDate = LocalDate.of(year, month + 1, day)
                renderDate()
                renderReminder()
            },
            selectedDate.year,
            selectedDate.monthValue - 1,
            selectedDate.dayOfMonth,
        ).show()
    }

    private fun showTimePicker() {
        TimePickerDialog(
            this,
            { _, hour, minute ->
                reminderTime = LocalTime.of(hour, minute)
                renderReminder()
            },
            reminderTime.hour,
            reminderTime.minute,
            true,
        ).show()
    }

    private fun renderReminder() {
        if (isGrowthEditor) return
        val enabled = findViewById<CheckBox>(R.id.task_detail_reminder_enabled).isChecked
        findViewById<TextView>(R.id.task_detail_reminder_time).apply {
            isEnabled = editing && enabled
            alpha = if (enabled) 1f else 0.55f
            text = if (enabled) getString(
                R.string.hub_task_reminder_format,
                selectedDate.format(DATE_FORMATTER),
                reminderTime.format(TIME_FORMATTER),
            ) else getString(R.string.hub_task_reminder_off)
        }
    }

    private fun openCalendarEditor() {
        val title = findViewById<EditText>(R.id.task_detail_title_input).text.toString().trim()
        if (title.isEmpty()) {
            findViewById<EditText>(R.id.task_detail_title_input).error = getString(R.string.hub_task_title_required)
            return
        }
        val reminderEnabled = findViewById<CheckBox>(R.id.task_detail_reminder_enabled).isChecked
        val intent = TaskCalendarIntentFactory.create(FamilyTask(
            id = taskId.orEmpty(),
            title = title,
            dueDate = selectedDate,
            details = findViewById<EditText>(R.id.task_detail_details_input).text.toString(),
            reminderAt = if (reminderEnabled) LocalDateTime.of(selectedDate, reminderTime) else null,
        ))
        runCatching { startActivity(intent) }.onFailure {
            Toast.makeText(this, R.string.hub_task_calendar_unavailable, Toast.LENGTH_SHORT).show()
        }
    }

    private fun renderAttachments() {
        val list = findViewById<LinearLayout>(R.id.task_detail_media_list)
        list.removeAllViews()
        attachments.forEach { attachment ->
            list.addView(mediaCard(attachment))
        }
        val hasMedia = attachments.isNotEmpty()
        findViewById<TextView>(R.id.task_detail_media_empty).visibility =
            if (hasMedia) View.GONE else View.VISIBLE
        findViewById<HorizontalScrollView>(R.id.task_detail_media_scroll).visibility =
            if (hasMedia) View.VISIBLE else View.GONE
    }

    private fun mediaCard(attachment: TaskAttachment): View =
        FrameLayout(this).apply {
            layoutParams = LinearLayout.LayoutParams(dp(116), dp(116)).apply {
                marginEnd = dp(10)
            }
            background = ContextCompat.getDrawable(this@TaskDetailActivity, R.drawable.hub_card)
            addView(ImageView(this@TaskDetailActivity).apply {
                layoutParams = FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT,
                )
                scaleType = ImageView.ScaleType.CENTER_CROP
                if (attachment.type == TaskAttachmentType.IMAGE) {
                    setImageURI(Uri.parse(attachment.uri))
                } else {
                    setImageResource(R.drawable.ic_hub_record)
                    setPadding(dp(34), dp(34), dp(34), dp(34))
                    setBackgroundColor(ContextCompat.getColor(this@TaskDetailActivity, R.color.hub_sage))
                }
                contentDescription = getString(
                    if (attachment.type == TaskAttachmentType.IMAGE) {
                        R.string.hub_task_image_attachment
                    } else {
                        R.string.hub_task_video_attachment
                    },
                )
                setOnClickListener {
                    if (!editing) openAttachment(attachment)
                }
            })
            if (editing) {
                addView(TextView(this@TaskDetailActivity).apply {
                    text = getString(R.string.hub_close)
                    textSize = 20f
                    gravity = Gravity.CENTER
                    setTextColor(ContextCompat.getColor(this@TaskDetailActivity, R.color.hub_white))
                    setBackgroundColor(ContextCompat.getColor(this@TaskDetailActivity, R.color.hub_ink))
                    setOnClickListener {
                        attachments.remove(attachment)
                        renderAttachments()
                    }
                }, FrameLayout.LayoutParams(dp(32), dp(32), Gravity.TOP or Gravity.END))
            }
        }

    private fun openAttachment(attachment: TaskAttachment) {
        val uri = Uri.parse(attachment.uri)
        val type = if (attachment.type == TaskAttachmentType.VIDEO) "video/*" else "image/*"
        runCatching {
            startActivity(Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, type)
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            })
        }.onFailure {
            Toast.makeText(this, R.string.hub_task_media_unavailable, Toast.LENGTH_SHORT).show()
        }
    }

    private fun save() {
        val title = findViewById<EditText>(R.id.task_detail_title_input).text.toString().trim()
        if (title.isEmpty()) {
            findViewById<EditText>(R.id.task_detail_title_input).error =
                getString(R.string.hub_task_title_required)
            return
        }
        setResult(RESULT_OK, Intent().apply {
            putExtra(EXTRA_TASK_ID, taskId)
            putExtra(EXTRA_TITLE, title)
            putExtra(EXTRA_DUE_DATE, selectedDate.toString())
            intent.getStringExtra(EXTRA_CATEGORY)?.let { putExtra(EXTRA_CATEGORY, it) }
            putExtra(
                EXTRA_DETAILS,
                findViewById<EditText>(R.id.task_detail_details_input).text.toString().trim(),
            )
            putStringArrayListExtra(
                EXTRA_ATTACHMENT_URIS,
                ArrayList(attachments.map { it.uri }),
            )
            putStringArrayListExtra(
                EXTRA_ATTACHMENT_TYPES,
                ArrayList(attachments.map { it.type.name }),
            )
            putStringArrayListExtra(EXTRA_TAGS, ArrayList(selectedTags))
            if (!isGrowthEditor && findViewById<CheckBox>(R.id.task_detail_reminder_enabled).isChecked) {
                putExtra(EXTRA_REMINDER_AT, LocalDateTime.of(selectedDate, reminderTime).toString())
            }
            putExtra(EXTRA_EDITOR_KIND, if (isGrowthEditor) EDITOR_KIND_GROWTH else EDITOR_KIND_TASK)
            if (isGrowthEditor) putExtra(EXTRA_GROWTH_TYPE, growthType.name)
        })
        finish()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    companion object {
        const val EXTRA_TASK_ID = "task.id"
        const val EXTRA_TITLE = "task.title"
        const val EXTRA_DUE_DATE = "task.due_date"
        const val EXTRA_CATEGORY = "task.category"
        const val EXTRA_DETAILS = "task.details"
        const val EXTRA_ATTACHMENT_URIS = "task.attachment_uris"
        const val EXTRA_ATTACHMENT_TYPES = "task.attachment_types"
        const val EXTRA_START_EDITING = "task.start_editing"
        const val EXTRA_TAGS = "task.tags"
        const val EXTRA_AVAILABLE_TAGS = "task.available_tags"
        const val EXTRA_EDITOR_KIND = "editor.kind"
        const val EXTRA_GROWTH_TYPE = "growth.type"
        const val EXTRA_REMINDER_AT = "task.reminder_at"
        const val EDITOR_KIND_TASK = "task"
        const val EDITOR_KIND_GROWTH = "growth"

        private val DATE_FORMATTER = DateTimeFormatter.ofPattern("yyyy年M月d日")
        private val TIME_FORMATTER = DateTimeFormatter.ofPattern("HH:mm")
        private const val MAX_MEDIA_ATTACHMENTS = 20
        fun intent(
            context: Context,
            task: FamilyTask? = null,
            startEditing: Boolean = false,
            availableTags: List<String> = emptyList(),
            category: TaskCategory = TaskCategory.HOME,
        ): Intent =
            Intent(context, TaskDetailActivity::class.java).apply {
                putExtra(EXTRA_CATEGORY, task?.category?.name ?: category.name)
                task?.let {
                    putExtra(EXTRA_TASK_ID, it.id)
                    putExtra(EXTRA_TITLE, it.title)
                    putExtra(EXTRA_DUE_DATE, it.dueDate?.toString())
                    putExtra(EXTRA_DETAILS, it.details)
                    putStringArrayListExtra(
                        EXTRA_ATTACHMENT_URIS,
                        ArrayList(it.attachments.map(TaskAttachment::uri)),
                    )
                    putStringArrayListExtra(
                        EXTRA_ATTACHMENT_TYPES,
                        ArrayList(it.attachments.map { attachment -> attachment.type.name }),
                    )
                    putStringArrayListExtra(EXTRA_TAGS, ArrayList(it.tags))
                    it.reminderAt?.let { reminder -> putExtra(EXTRA_REMINDER_AT, reminder.toString()) }
                }
                putStringArrayListExtra(EXTRA_AVAILABLE_TAGS, ArrayList(availableTags))
                putExtra(EXTRA_START_EDITING, startEditing)
                putExtra(EXTRA_EDITOR_KIND, EDITOR_KIND_TASK)
            }

        fun growthIntent(context: Context, record: GrowthRecord? = null, startEditing: Boolean = false): Intent =
            Intent(context, TaskDetailActivity::class.java).apply {
                record?.let {
                    putExtra(EXTRA_TASK_ID, it.id)
                    putExtra(EXTRA_TITLE, it.title)
                    putExtra(EXTRA_DUE_DATE, it.date.toString())
                    putExtra(EXTRA_DETAILS, it.details)
                    putExtra(EXTRA_GROWTH_TYPE, it.type.name)
                    putStringArrayListExtra(EXTRA_ATTACHMENT_URIS, ArrayList(it.attachments.map(TaskAttachment::uri)))
                    putStringArrayListExtra(EXTRA_ATTACHMENT_TYPES, ArrayList(it.attachments.map { attachment -> attachment.type.name }))
                }
                putExtra(EXTRA_START_EDITING, startEditing)
                putExtra(EXTRA_EDITOR_KIND, EDITOR_KIND_GROWTH)
            }

        fun decodeAttachments(intent: Intent): List<TaskAttachment> {
            val uris = intent.getStringArrayListExtra(EXTRA_ATTACHMENT_URIS).orEmpty()
            val types = intent.getStringArrayListExtra(EXTRA_ATTACHMENT_TYPES).orEmpty()
            return uris.mapIndexedNotNull { index, uri ->
                types.getOrNull(index)?.let {
                    runCatching {
                        TaskAttachment(uri, TaskAttachmentType.valueOf(it))
                    }.getOrNull()
                }
            }
        }
    }
}
