package com.lwangpan.liora.familyhub.presentation

import android.app.AlertDialog
import android.Manifest
import android.animation.ValueAnimator
import android.content.pm.ApplicationInfo
import android.content.Intent
import android.app.Activity
import android.graphics.Rect
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.text.InputType
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.animation.DecelerateInterpolator
import android.widget.CheckBox
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.viewModels
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.lwangpan.liora.familyhub.R
import com.lwangpan.liora.familyhub.contract.FamilyHubEffect
import com.lwangpan.liora.familyhub.contract.FamilyHubIntent
import com.lwangpan.liora.familyhub.contract.FamilyHubUiState
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.data.FamilyHubBackupService
import com.lwangpan.liora.familyhub.data.PreferencesFamilyHubDataSource
import com.lwangpan.liora.familyhub.data.PreviewFamilyHubDataSource
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import com.lwangpan.liora.familyhub.domain.FamilyHubRules
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.GrowthRecordType
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskCategory
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalTime
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import com.lwangpan.liora.familyhub.system.TaskReminderScheduler
import com.lwangpan.liora.utilitynavigation.UtilityNavigationContract

class FamilyHubActivity : ComponentActivity() {
    private var renderedDestination: HubDestination? = null
    private var drawerOpen = false
    private var touchDownX = 0f
    private var touchDownY = 0f
    private var drawerDragging = false
    private var drawerDragProgress = 0f
    private var drawerAnimator: ValueAnimator? = null
    private var latestTaskTags: List<String> = emptyList()
    private var latestSnapshot = FamilyHubSnapshot()
    private var reminderSignature: List<Pair<String, LocalDateTime?>> = emptyList()
    private val reminderScheduler by lazy { TaskReminderScheduler(this) }
    private val notificationPermission = registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { }
    private val backupService by lazy { FamilyHubBackupService(this, Dispatchers.IO) }
    private val exportBackup = registerForActivityResult(
        ActivityResultContracts.CreateDocument("application/zip"),
    ) { uri -> uri?.let(::writeBackup) }
    private val importBackup = registerForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri -> uri?.let(::readBackup) }
    private val exitPolicy = RepeatBackExitPolicy(
        nowMillis = SystemClock::elapsedRealtime,
        repeatWindowMillis = EXIT_REPEAT_WINDOW_MS,
    )
    private val taskEditor = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult(),
    ) { result ->
        if (result.resultCode != Activity.RESULT_OK) return@registerForActivityResult
        val data = result.data ?: return@registerForActivityResult
        val title = data.getStringExtra(TaskDetailActivity.EXTRA_TITLE).orEmpty()
        val dueDate = data.getStringExtra(TaskDetailActivity.EXTRA_DUE_DATE)
            ?.let(LocalDate::parse)
            ?: return@registerForActivityResult
        val details = data.getStringExtra(TaskDetailActivity.EXTRA_DETAILS).orEmpty()
        val attachments = TaskDetailActivity.decodeAttachments(data)
        val taskId = data.getStringExtra(TaskDetailActivity.EXTRA_TASK_ID)
        if (data.getStringExtra(TaskDetailActivity.EXTRA_EDITOR_KIND) == TaskDetailActivity.EDITOR_KIND_GROWTH) {
            val type = data.getStringExtra(TaskDetailActivity.EXTRA_GROWTH_TYPE)
                ?.let(GrowthRecordType::valueOf) ?: GrowthRecordType.MILESTONE
            viewModel.accept(if (taskId == null) {
                FamilyHubIntent.AddGrowthRecord(title, dueDate, type, details, attachments)
            } else {
                FamilyHubIntent.EditGrowthRecord(taskId, title, dueDate, type, details, attachments)
            })
            return@registerForActivityResult
        }
        val tags = data.getStringArrayListExtra(TaskDetailActivity.EXTRA_TAGS).orEmpty()
        val category = data.getStringExtra(TaskDetailActivity.EXTRA_CATEGORY)
            ?.let { runCatching { TaskCategory.valueOf(it) }.getOrNull() }
            ?: TaskCategory.HOME
        val reminderAt = data.getStringExtra(TaskDetailActivity.EXTRA_REMINDER_AT)?.let(LocalDateTime::parse)
        if (reminderAt != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        viewModel.accept(
            if (taskId == null) {
                FamilyHubIntent.AddTask(title, dueDate, category, details, attachments, tags, reminderAt)
            } else {
                FamilyHubIntent.EditTask(taskId, title, dueDate, details, attachments, tags, reminderAt)
            },
        )
    }
    private val viewModel: FamilyHubViewModel by viewModels {
        val dataSource = if (isDebugPreview()) {
            PreviewFamilyHubDataSource(LocalDate.now())
        } else {
            PreferencesFamilyHubDataSource(
                getSharedPreferences("liora_family_hub", MODE_PRIVATE),
                Dispatchers.IO,
            )
        }
        FamilyHubViewModel.Factory(
            FamilyHubRepository(dataSource),
        )
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_family_hub)
        configureDrawerGestureExclusion()
        findViewById<TextView>(R.id.home_greeting).text =
            getString(R.string.hub_greeting_format, greeting())
        bindStaticActions()
        previewDestination()?.let { viewModel.accept(FamilyHubIntent.SelectDestination(it)) }
        previewCategory()?.let { viewModel.accept(FamilyHubIntent.SelectTaskCategory(it)) }
        if (isDebugPreview() && intent.getBooleanExtra(EXTRA_PREVIEW_DRAWER, false)) {
            viewModel.accept(FamilyHubIntent.OpenTaskDrawer)
        }
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (drawerOpen) {
                    exitPolicy.reset()
                    viewModel.accept(FamilyHubIntent.CloseTaskDrawer)
                } else if (exitPolicy.shouldExit()) {
                    finish()
                } else {
                    Toast.makeText(
                        this@FamilyHubActivity,
                        R.string.hub_exit_repeat_hint,
                        Toast.LENGTH_SHORT,
                    ).show()
                }
            }
        })
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch { viewModel.state.collect(::render) }
                launch {
                    viewModel.effects.collect { effect ->
                        when (effect) {
                            is FamilyHubEffect.Message ->
                                Toast.makeText(this@FamilyHubActivity, effect.text, Toast.LENGTH_SHORT).show()
                        }
                    }
                }
            }
        }
    }

    private fun bindStaticActions() {
        findViewById<View>(R.id.nav_home).setOnClickListener { select(HubDestination.HOME) }
        findViewById<View>(R.id.nav_plan).setOnClickListener { select(HubDestination.PLAN) }
        findViewById<View>(R.id.nav_records).setOnClickListener { select(HubDestination.RECORDS) }
        findViewById<View>(R.id.nav_profile).setOnClickListener { select(HubDestination.PROFILE) }
        findViewById<View>(R.id.module_tasks).setOnClickListener {
            viewModel.accept(FamilyHubIntent.SelectTaskCategory(TaskCategory.HOME))
        }
        findViewById<View>(R.id.module_growth).setOnClickListener { select(HubDestination.RECORDS) }
        findViewById<View>(R.id.module_work).setOnClickListener {
            viewModel.accept(FamilyHubIntent.SelectTaskCategory(TaskCategory.WORK))
        }
        findViewById<View>(R.id.module_knowledge).setOnClickListener {
            viewModel.accept(FamilyHubIntent.SelectTaskCategory(TaskCategory.KNOWLEDGE))
        }
        listOf(
            R.id.drawer_menu_home,
            R.id.drawer_menu_tasks,
            R.id.drawer_menu_growth,
        ).forEach { id ->
            findViewById<View>(id).setOnClickListener {
                viewModel.accept(FamilyHubIntent.OpenTaskDrawer)
            }
        }
        findViewById<View>(R.id.task_drawer_close).setOnClickListener {
            viewModel.accept(FamilyHubIntent.CloseTaskDrawer)
        }
        findViewById<View>(R.id.task_drawer_scrim).setOnClickListener {
            viewModel.accept(FamilyHubIntent.CloseTaskDrawer)
        }

        findViewById<View>(R.id.module_tools).setOnClickListener {
            startActivity(Intent(UtilityNavigationContract.ACTION_OPEN_UTILITY_TOOLS).setPackage(packageName))
        }
        findViewById<View>(R.id.filter_today).setOnClickListener { filter(TaskFilter.TODAY) }
        findViewById<View>(R.id.filter_week).setOnClickListener { filter(TaskFilter.WEEK) }
        findViewById<View>(R.id.filter_all).setOnClickListener { filter(TaskFilter.ALL) }
        findViewById<View>(R.id.add_task).setOnClickListener {
            val category = (viewModel.state.value as? FamilyHubUiState.Content)
                ?.selectedCategory
                ?: TaskCategory.HOME
            taskEditor.launch(TaskDetailActivity.intent(
                this,
                startEditing = true,
                availableTags = latestTaskTags,
                category = category,
            ))
        }
        findViewById<View>(R.id.add_growth).setOnClickListener {
            taskEditor.launch(TaskDetailActivity.growthIntent(this, startEditing = true))
        }
        findViewById<View>(R.id.profile_export).setOnClickListener {
            exportBackup.launch(getString(
                R.string.hub_backup_file_name,
                LocalDate.now().format(DateTimeFormatter.BASIC_ISO_DATE),
            ))
        }
        findViewById<View>(R.id.profile_import).setOnClickListener {
            importBackup.launch(arrayOf("application/zip", "application/octet-stream", "*/*"))
        }
        listOf(
            R.id.profile_family_info,
            R.id.profile_members,
            R.id.profile_notifications,
            R.id.profile_privacy,
            R.id.profile_about,
        ).forEach { id ->
            findViewById<View>(id).setOnClickListener {
                Toast.makeText(this, R.string.hub_profile_feature_building, Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun render(state: FamilyHubUiState) {
        when (state) {
            FamilyHubUiState.Loading -> Unit
            is FamilyHubUiState.Error ->
                Toast.makeText(this, state.message, Toast.LENGTH_LONG).show()
            is FamilyHubUiState.Empty -> showDestination(state.destination)
            is FamilyHubUiState.Content -> {
                showDestination(state.destination)
                updateNavigation(state.destination)
                updateFilters(state.filter)
                renderHome(state)
                latestTaskTags = (state.taskTags + state.tasks.flatMap { it.tags }).distinct()
                latestSnapshot = FamilyHubSnapshot(state.tasks, state.growthRecords, latestTaskTags)
                val nextReminderSignature = state.tasks.map { it.id to it.reminderAt }
                if (nextReminderSignature != reminderSignature) {
                    reminderSignature = nextReminderSignature
                    reminderScheduler.sync(state.tasks)
                }
                renderTasks(state.visibleTasks)
                renderGrowth(state.growthRecords)
                renderProfile(state)
                renderTaskDrawer(state)
            }
        }
    }

    override fun dispatchTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                drawerAnimator?.cancel()
                touchDownX = event.x
                touchDownY = event.y
                drawerDragging = false
            }
            MotionEvent.ACTION_MOVE -> {
                val horizontalDistance = event.x - touchDownX
                val verticalDistance = kotlin.math.abs(event.y - touchDownY)
                val canStartOpening = !drawerOpen && touchDownX <= dp(DRAWER_EDGE_WIDTH_DP)
                val canStartClosing = drawerOpen
                if (!drawerDragging &&
                    (canStartOpening || canStartClosing) &&
                    kotlin.math.abs(horizontalDistance) >= dp(DRAWER_DRAG_START_DP) &&
                    kotlin.math.abs(horizontalDistance) > verticalDistance
                ) {
                    drawerDragging = true
                    val cancel = MotionEvent.obtain(event).apply { action = MotionEvent.ACTION_CANCEL }
                    super.dispatchTouchEvent(cancel)
                    cancel.recycle()
                    prepareDrawerForDrag()
                }
                if (drawerDragging) {
                    val drawerWidth = drawerWidth().toFloat()
                    val startOffset = if (drawerOpen) drawerWidth else 0f
                    drawerDragProgress = ((startOffset + horizontalDistance) / drawerWidth)
                        .coerceIn(0f, 1f)
                    applyDrawerProgress(drawerDragProgress)
                    return true
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> if (drawerDragging) {
                val open = drawerDragProgress >= DRAWER_SETTLE_THRESHOLD
                settleDrawer(open)
                drawerDragging = false
                return true
            }
        }
        return super.dispatchTouchEvent(event)
    }

    private fun configureDrawerGestureExclusion() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return
        findViewById<View>(R.id.hub_root).post {
            val root = findViewById<View>(R.id.hub_root)
            root.systemGestureExclusionRects = listOf(
                Rect(0, 0, dp(DRAWER_SYSTEM_GESTURE_EXCLUSION_DP), root.height),
            )
        }
    }

    private fun renderTaskDrawer(state: FamilyHubUiState.Content) {
        drawerOpen = state.isTaskDrawerOpen
        val previewProgress = if (isDebugPreview()) {
            intent.getFloatExtra(EXTRA_PREVIEW_DRAWER_PROGRESS, -1f)
        } else {
            -1f
        }
        if (!drawerDragging && drawerAnimator?.isRunning != true) {
            applyDrawerProgress(
                if (previewProgress >= 0f) previewProgress.coerceIn(0f, 1f)
                else if (drawerOpen) 1f else 0f,
            )
        }

        findViewById<TextView>(R.id.task_drawer_progress).text =
            getString(R.string.hub_task_drawer_progress, state.todayCompleted, state.todayTotal)
        findViewById<ProgressBar>(R.id.task_drawer_progress_bar).progress =
            if (state.todayTotal == 0) 0 else state.todayCompleted * 100 / state.todayTotal

        val today = LocalDate.now()
        findViewById<TextView>(R.id.task_page_title).text = state.selectedCategory
            ?.let { getString(categoryLabelResource(it)) }
            ?: getString(R.string.hub_family_tasks)
        val scheduleItems = findViewById<LinearLayout>(R.id.task_drawer_schedule_items)
        scheduleItems.removeAllViews()
        listOf(
            Triple(TaskFilter.TODAY, R.string.hub_filter_today, state.tasks.count { it.dueDate == today }),
            Triple(
                TaskFilter.WEEK,
                R.string.hub_filter_week,
                FamilyHubRules.filterTasks(state.tasks, TaskFilter.WEEK, today).size,
            ),
            Triple(TaskFilter.ALL, R.string.hub_filter_all, state.tasks.size),
        ).forEach { (item, label, count) ->
            scheduleItems.addView(drawerRow(
                label = getString(label),
                count = count,
                selected = state.selectedCategory == null && state.filter == item,
            ) { viewModel.accept(FamilyHubIntent.SelectTaskFilter(item)) })
        }

        val categoryItems = findViewById<LinearLayout>(R.id.task_drawer_category_items)
        categoryItems.removeAllViews()
        listOf(
            TaskCategory.HOME to R.string.hub_category_home,
            TaskCategory.CHILD to R.string.hub_category_child,
            TaskCategory.WORK to R.string.hub_category_work,
            TaskCategory.KNOWLEDGE to R.string.hub_category_knowledge,
        ).forEach { (category, label) ->
            categoryItems.addView(drawerRow(
                label = getString(label),
                count = state.tasks.count { it.category == category },
                selected = state.selectedCategory == category,
            ) { viewModel.accept(FamilyHubIntent.SelectTaskCategory(category)) })
        }
        categoryItems.addView(drawerRow(
            label = getString(R.string.hub_category_tool),
            count = null,
            selected = false,
        ) {
            viewModel.accept(FamilyHubIntent.CloseTaskDrawer)
            startActivity(Intent(UtilityNavigationContract.ACTION_OPEN_UTILITY_TOOLS).setPackage(packageName))
        })
    }

    private fun prepareDrawerForDrag() {
        val drawer = findViewById<View>(R.id.task_drawer)
        val scrim = findViewById<View>(R.id.task_drawer_scrim)
        drawer.visibility = View.VISIBLE
        scrim.visibility = View.VISIBLE
        drawerDragProgress = if (drawerOpen) 1f else 0f
        applyDrawerProgress(drawerDragProgress)
    }

    private fun applyDrawerProgress(progress: Float) {
        val boundedProgress = progress.coerceIn(0f, 1f)
        val drawer = findViewById<View>(R.id.task_drawer)
        val scrim = findViewById<View>(R.id.task_drawer_scrim)
        val content = findViewById<View>(R.id.hub_content)
        val drawerWidth = drawerWidth().toFloat()
        if (boundedProgress > 0f) {
            drawer.visibility = View.VISIBLE
            scrim.visibility = View.VISIBLE
        }
        drawer.translationX = -drawerWidth * (1f - boundedProgress)
        content.translationX = dp(DRAWER_CONTENT_SHIFT_DP) * boundedProgress
        scrim.alpha = DRAWER_SCRIM_MAX_ALPHA * boundedProgress
        if (boundedProgress == 0f && !drawerDragging) {
            drawer.visibility = View.GONE
            scrim.visibility = View.GONE
        }
    }

    private fun settleDrawer(open: Boolean) {
        drawerAnimator?.cancel()
        val target = if (open) 1f else 0f
        drawerAnimator = ValueAnimator.ofFloat(drawerDragProgress, target).apply {
            duration = DRAWER_SETTLE_DURATION_MS
            interpolator = DecelerateInterpolator()
            addUpdateListener {
                drawerDragProgress = it.animatedValue as Float
                applyDrawerProgress(drawerDragProgress)
            }
            doOnEnd {
                drawerAnimator = null
                drawerOpen = open
                viewModel.accept(
                    if (open) FamilyHubIntent.OpenTaskDrawer else FamilyHubIntent.CloseTaskDrawer,
                )
            }
            start()
        }
    }

    private fun ValueAnimator.doOnEnd(action: () -> Unit) {
        addListener(object : android.animation.AnimatorListenerAdapter() {
            private var cancelled = false

            override fun onAnimationCancel(animation: android.animation.Animator) {
                cancelled = true
            }

            override fun onAnimationEnd(animation: android.animation.Animator) {
                if (!cancelled) action()
            }
        })
    }

    private fun drawerWidth(): Int = dp(DRAWER_WIDTH_DP)

    private fun drawerRow(
        label: String,
        count: Int?,
        selected: Boolean,
        onClick: () -> Unit,
    ): View = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        isSelected = selected
        background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_drawer_row)
        setPadding(dp(14), 0, dp(12), 0)
        setOnClickListener { onClick() }
        addView(TextView(this@FamilyHubActivity).apply {
            text = label
            textSize = 15f
            gravity = Gravity.CENTER_VERTICAL
            setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_ink))
        }, LinearLayout.LayoutParams(0, dp(52), 1f).apply {
            gravity = Gravity.CENTER_VERTICAL
        })
        addView(TextView(this@FamilyHubActivity).apply {
            text = count?.toString().orEmpty()
            textSize = 13f
            gravity = Gravity.CENTER
            setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_muted))
        }, LinearLayout.LayoutParams(dp(36), dp(36)))
    }

    private fun renderHome(state: FamilyHubUiState.Content) {
        findViewById<TextView>(R.id.home_progress_text).text =
            getString(R.string.hub_progress_format, state.todayCompleted, state.todayTotal)
        findViewById<ProgressBar>(R.id.home_progress).progress =
            if (state.todayTotal == 0) 0 else state.todayCompleted * 100 / state.todayTotal

        val container = findViewById<LinearLayout>(R.id.home_task_list)
        container.removeAllViews()
        state.homeTasks.forEach { container.addView(taskRow(it, compact = true)) }
        findViewById<View>(R.id.home_empty).visibility =
            if (state.homeTasks.isEmpty()) View.VISIBLE else View.GONE
    }

    private fun renderTasks(tasks: List<FamilyTask>) {
        val container = findViewById<LinearLayout>(R.id.task_list)
        container.removeAllViews()
        tasks.forEach { container.addView(taskRow(it, compact = false)) }
        findViewById<View>(R.id.task_empty).visibility =
            if (tasks.isEmpty()) View.VISIBLE else View.GONE
    }

    private fun renderGrowth(records: List<GrowthRecord>) {
        val age = ChildAgeCalculator.calculate(CHILD_BIRTH_DATE, LocalDate.now())
        val ageText = if (age.years == 0) {
            getString(R.string.hub_child_age_month, age.months)
        } else {
            getString(R.string.hub_child_age_year_month, age.years, age.months)
        }
        findViewById<TextView>(R.id.growth_child_age).text = ageText
        findViewById<TextView>(R.id.growth_child_age_badge).text =
            getString(R.string.hub_child_age_badge, ageText)
        findViewById<TextView>(R.id.growth_next_birthday).text =
            if (age.daysUntilBirthday == 0L) {
                getString(R.string.hub_child_birthday_today)
            } else {
                getString(R.string.hub_child_birthday_days, age.daysUntilBirthday)
            }
        findViewById<TextView>(R.id.growth_record_count).text =
            getString(R.string.hub_growth_record_count, records.size)
        val container = findViewById<LinearLayout>(R.id.growth_list)
        container.removeAllViews()
        records.forEach { container.addView(growthCard(it)) }
        findViewById<View>(R.id.growth_empty).visibility =
            if (records.isEmpty()) View.VISIBLE else View.GONE
        findViewById<View>(R.id.add_growth).visibility = View.VISIBLE
    }

    private fun renderProfile(state: FamilyHubUiState.Content) {
        findViewById<TextView>(R.id.profile_today_count).text =
            getString(R.string.hub_progress_format, state.todayCompleted, state.todayTotal)
        findViewById<TextView>(R.id.profile_task_count).text = state.tasks.size.toString()
        findViewById<TextView>(R.id.profile_growth_count).text =
            state.growthRecords.size.toString()
    }

    private fun writeBackup(uri: Uri) {
        lifecycleScope.launch {
            runCatching { backupService.export(latestSnapshot, uri) }
                .onSuccess { Toast.makeText(this@FamilyHubActivity, getString(R.string.hub_backup_exported, it.mediaCount), Toast.LENGTH_LONG).show() }
                .onFailure { Toast.makeText(this@FamilyHubActivity, R.string.hub_backup_export_failed, Toast.LENGTH_LONG).show() }
        }
    }

    private fun readBackup(uri: Uri) {
        lifecycleScope.launch {
            runCatching { backupService.import(uri) }
                .onSuccess { viewModel.accept(FamilyHubIntent.ImportSnapshot(it)) }
                .onFailure { Toast.makeText(this@FamilyHubActivity, R.string.hub_backup_import_failed, Toast.LENGTH_LONG).show() }
        }
    }

    private fun taskRow(task: FamilyTask, compact: Boolean): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            minimumHeight = dp(if (compact) 48 else 80)
            setPadding(dp(if (compact) 0 else 14), dp(8), dp(if (compact) 0 else 12), dp(8))
            if (!compact) {
                background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_card)
                layoutParams = LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                ).apply { bottomMargin = dp(12) }
                elevation = dp(1).toFloat()
            }
            contentDescription = "${task.title}，长按删除"
            setOnClickListener {
                taskEditor.launch(TaskDetailActivity.intent(this@FamilyHubActivity, task, availableTags = latestTaskTags))
            }
            setOnLongClickListener {
                confirmDelete("删除“${task.title}”？") {
                    viewModel.accept(FamilyHubIntent.DeleteTask(task.id))
                }
                true
            }
        }
        val checkbox = CheckBox(this).apply {
            isChecked = task.status == TaskStatus.DONE
            contentDescription = if (isChecked) "标记为未完成" else "标记为已完成"
            buttonTintList = ContextCompat.getColorStateList(this@FamilyHubActivity, R.color.hub_teal)
            setOnClickListener { viewModel.accept(FamilyHubIntent.ToggleTask(task.id)) }
        }
        val textColumn = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        textColumn.addView(TextView(this).apply {
            text = task.title
            textSize = 16f
            setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_ink))
            alpha = if (task.status == TaskStatus.DONE) 0.55f else 1f
        })
        if (!compact) {
            textColumn.addView(LinearLayout(this).apply {
                orientation = LinearLayout.HORIZONTAL
                gravity = Gravity.CENTER_VERTICAL
                setPadding(0, dp(7), 0, 0)
                addView(TextView(this@FamilyHubActivity).apply {
                    text = categoryLabel(task)
                    textSize = 12f
                    setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_teal))
                    background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_tag_sage)
                })
                if (task.priority == TaskPriority.HIGH) {
                    addView(TextView(this@FamilyHubActivity).apply {
                        text = getString(R.string.hub_task_important)
                        textSize = 12f
                        setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_amber))
                        background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_tag_amber)
                        layoutParams = LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                        ).apply { marginStart = dp(6) }
                    })
                }
                task.tags.take(2).forEach { tag ->
                    addView(TextView(this@FamilyHubActivity).apply {
                        text = tag
                        textSize = 12f
                        setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_teal))
                        background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_tag_sage)
                        layoutParams = LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                        ).apply { marginStart = dp(6) }
                    })
                }
            })
        }
        row.addView(checkbox)
        row.addView(textColumn)
        if (compact) {
            row.addView(ImageView(this).apply {
                layoutParams = LinearLayout.LayoutParams(dp(40), dp(40))
                setPadding(dp(9), dp(9), dp(9), dp(9))
                contentDescription = getString(R.string.hub_view_task)
                setImageResource(R.drawable.ic_hub_chevron)
            })
        } else {
            row.addView(LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.END
                layoutParams = LinearLayout.LayoutParams(dp(104), ViewGroup.LayoutParams.MATCH_PARENT)
                addView(ImageView(this@FamilyHubActivity).apply {
                    layoutParams = LinearLayout.LayoutParams(dp(40), dp(40)).apply {
                        gravity = Gravity.END
                    }
                    setPadding(dp(8), dp(8), dp(8), dp(8))
                    contentDescription = getString(R.string.hub_mark_important)
                    setImageResource(R.drawable.ic_hub_star_outline)
                })
                task.dueDate?.let { dueDate ->
                    addView(TextView(this@FamilyHubActivity).apply {
                        text = dueDate.format(DateTimeFormatter.ofPattern("M月d日"))
                        textSize = 12f
                        gravity = Gravity.END or Gravity.CENTER_VERTICAL
                        setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_muted))
                        setCompoundDrawablesRelativeWithIntrinsicBounds(
                            R.drawable.ic_hub_calendar,
                            0,
                            0,
                            0,
                        )
                        compoundDrawablePadding = dp(5)
                    })
                }
            })
        }
        return row
    }

    private fun growthCard(record: GrowthRecord): View = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        )
        contentDescription = "${record.title}，长按删除"
        addView(LinearLayout(this@FamilyHubActivity).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(dp(24), dp(126))
            addView(View(this@FamilyHubActivity).apply {
                background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_timeline_line)
                layoutParams = LinearLayout.LayoutParams(dp(1), 0, 1f)
            })
            addView(View(this@FamilyHubActivity).apply {
                background = android.graphics.drawable.GradientDrawable().apply {
                    shape = android.graphics.drawable.GradientDrawable.OVAL
                    setColor(ContextCompat.getColor(
                        this@FamilyHubActivity,
                        when (record.id.hashCode().mod(3)) {
                            0 -> R.color.hub_teal
                            1 -> R.color.hub_amber
                            else -> R.color.hub_coral
                        },
                    ))
                }
                layoutParams = LinearLayout.LayoutParams(dp(14), dp(14))
            })
            addView(View(this@FamilyHubActivity).apply {
                background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_timeline_line)
                layoutParams = LinearLayout.LayoutParams(dp(1), 0, 1f)
            })
        })
        addView(LinearLayout(this@FamilyHubActivity).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            minimumHeight = dp(112)
            setPadding(dp(18), dp(14), dp(12), dp(14))
            background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_card)
            elevation = dp(2).toFloat()
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                topMargin = dp(7)
                bottomMargin = dp(7)
            }
            addView(LinearLayout(this@FamilyHubActivity).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER_VERTICAL
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1f)
                addView(TextView(this@FamilyHubActivity).apply {
                    text = growthTypeLabel(record.type)
                    textSize = 11f
                    setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_teal))
                })
                addView(TextView(this@FamilyHubActivity).apply {
                    text = record.title
                    textSize = 16f
                    setPadding(0, dp(5), 0, 0)
                    setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_ink))
                    setTypeface(typeface, android.graphics.Typeface.BOLD)
                })
                addView(TextView(this@FamilyHubActivity).apply {
                    text = record.date.format(DateTimeFormatter.ofPattern("yyyy年M月d日"))
                    textSize = 12f
                    setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_muted))
                    setPadding(0, dp(12), 0, 0)
                })
            })
            addView(ImageView(this@FamilyHubActivity).apply {
                layoutParams = LinearLayout.LayoutParams(dp(92), dp(82)).apply { marginStart = dp(10) }
                background = ContextCompat.getDrawable(
                    this@FamilyHubActivity,
                    when (record.id.hashCode().mod(3)) {
                        0 -> R.drawable.hub_thumb_sage
                        1 -> R.drawable.hub_thumb_amber
                        else -> R.drawable.hub_thumb_green
                    },
                )
                val firstImage = record.attachments.firstOrNull { it.type == com.lwangpan.liora.familyhub.domain.TaskAttachmentType.IMAGE }
                if (firstImage == null || runCatching {
                        setImageURI(Uri.parse(firstImage.uri))
                        drawable != null
                    }.getOrDefault(false).not()) {
                    setPadding(dp(22), dp(16), dp(22), dp(16))
                    setImageResource(R.drawable.ic_hub_growth)
                } else {
                    scaleType = ImageView.ScaleType.CENTER_CROP
                    clipToOutline = true
                    setPadding(0, 0, 0, 0)
                }
                contentDescription = getString(R.string.hub_growth_illustration)
            })
        })
        setOnLongClickListener {
            confirmDelete("删除“${record.title}”？") {
                viewModel.accept(FamilyHubIntent.DeleteGrowthRecord(record.id))
            }
            true
        }
        setOnClickListener {
            taskEditor.launch(TaskDetailActivity.growthIntent(this@FamilyHubActivity, record))
        }
    }

    private fun showCreateDialog(
        title: String,
        hint: String,
        initialValue: String = "",
        onSubmit: (String) -> Unit,
    ) {
        val input = EditText(this).apply {
            this.hint = hint
            setText(initialValue)
            setSelection(text.length)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
            setSingleLine()
        }
        val wrapper = LinearLayout(this).apply {
            setPadding(dp(24), dp(6), dp(24), 0)
            addView(input, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
            ))
        }
        val dialog = AlertDialog.Builder(this)
            .setTitle(title)
            .setView(wrapper)
            .setNegativeButton("取消", null)
            .setPositiveButton("保存", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                if (input.text.toString().trim().isEmpty()) {
                    input.error = "标题不能为空"
                } else {
                    onSubmit(input.text.toString())
                    dialog.dismiss()
                }
            }
        }
        dialog.show()
    }

    private fun confirmDelete(message: String, onConfirm: () -> Unit) {
        AlertDialog.Builder(this)
            .setMessage(message)
            .setNegativeButton("取消", null)
            .setPositiveButton("删除") { _, _ -> onConfirm() }
            .show()
    }

    private fun showDestination(destination: HubDestination) {
        val views = mapOf(
            HubDestination.HOME to R.id.page_home,
            HubDestination.PLAN to R.id.page_tasks,
            HubDestination.RECORDS to R.id.page_growth,
            HubDestination.PROFILE to R.id.page_profile,
        )
        views.forEach { (item, id) ->
            findViewById<View>(id).visibility = if (item == destination) View.VISIBLE else View.GONE
        }
        if (renderedDestination != destination) {
            findViewById<View>(R.id.hub_scroll).scrollTo(0, 0)
            renderedDestination = destination
        }
    }

    private fun updateNavigation(destination: HubDestination) {
        val views = mapOf(
            HubDestination.HOME to R.id.nav_home,
            HubDestination.PLAN to R.id.nav_plan,
            HubDestination.RECORDS to R.id.nav_records,
            HubDestination.PROFILE to R.id.nav_profile,
        )
        views.forEach { (item, id) ->
            findViewById<View>(id).isSelected = item == destination
        }
    }

    private fun updateFilters(filter: TaskFilter) {
        val views = mapOf(
            TaskFilter.TODAY to R.id.filter_today,
            TaskFilter.WEEK to R.id.filter_week,
            TaskFilter.ALL to R.id.filter_all,
        )
        views.forEach { (item, id) ->
            findViewById<TextView>(id).apply {
                background = ContextCompat.getDrawable(
                    this@FamilyHubActivity,
                    if (item == filter) R.drawable.hub_chip_selected else R.drawable.hub_chip_outline,
                )
                setTextColor(ContextCompat.getColor(
                    this@FamilyHubActivity,
                    if (item == filter) R.color.hub_white else R.color.hub_ink,
                ))
            }
        }
    }

    private fun select(destination: HubDestination) {
        exitPolicy.reset()
        viewModel.accept(FamilyHubIntent.SelectDestination(destination))
    }

    private fun filter(filter: TaskFilter) =
        viewModel.accept(FamilyHubIntent.SelectTaskFilter(filter))

    private fun categoryLabel(task: FamilyTask): String = when (task.category) {
        com.lwangpan.liora.familyhub.domain.TaskCategory.HOME -> "家庭"
        com.lwangpan.liora.familyhub.domain.TaskCategory.CHILD -> "孩子"
        com.lwangpan.liora.familyhub.domain.TaskCategory.WORK -> "工作"
        com.lwangpan.liora.familyhub.domain.TaskCategory.KNOWLEDGE -> "知识"
        com.lwangpan.liora.familyhub.domain.TaskCategory.TOOL -> "工具"
    }

    private fun categoryLabelResource(category: TaskCategory): Int = when (category) {
        TaskCategory.HOME -> R.string.hub_category_home
        TaskCategory.CHILD -> R.string.hub_category_child
        TaskCategory.WORK -> R.string.hub_category_work
        TaskCategory.KNOWLEDGE -> R.string.hub_category_knowledge
        TaskCategory.TOOL -> R.string.hub_category_tool
    }

    private fun growthTypeLabel(type: GrowthRecordType): String = getString(
        when (type) {
            GrowthRecordType.MILESTONE -> R.string.hub_growth_type_milestone
            GrowthRecordType.HABIT -> R.string.hub_growth_type_habit
            GrowthRecordType.LEARNING -> R.string.hub_growth_type_learning
            GrowthRecordType.FAMILY_ACTIVITY -> R.string.hub_growth_type_family
            GrowthRecordType.REVIEW -> R.string.hub_growth_type_review
        },
    )

    private fun greeting(): String = when (LocalTime.now().hour) {
        in 5..11 -> getString(R.string.hub_greeting_morning)
        in 12..17 -> getString(R.string.hub_greeting_afternoon)
        else -> getString(R.string.hub_greeting_evening)
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun isDebugPreview(): Boolean =
        applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0 &&
            intent.getBooleanExtra(EXTRA_PREVIEW, false)

    private fun previewDestination(): HubDestination? {
        if (!isDebugPreview()) return null
        return when (intent.getStringExtra(EXTRA_PREVIEW_DESTINATION)) {
            PREVIEW_PLAN -> HubDestination.PLAN
            PREVIEW_RECORDS -> HubDestination.RECORDS
            PREVIEW_PROFILE -> HubDestination.PROFILE
            else -> HubDestination.HOME
        }
    }

    private fun previewCategory(): TaskCategory? {
        if (!isDebugPreview()) return null
        return when (intent.getStringExtra(EXTRA_PREVIEW_CATEGORY)) {
            PREVIEW_CATEGORY_HOME -> TaskCategory.HOME
            PREVIEW_CATEGORY_CHILD -> TaskCategory.CHILD
            PREVIEW_CATEGORY_WORK -> TaskCategory.WORK
            PREVIEW_CATEGORY_KNOWLEDGE -> TaskCategory.KNOWLEDGE
            PREVIEW_CATEGORY_TOOL -> TaskCategory.TOOL
            else -> null
        }
    }

    private companion object {
        const val EXTRA_PREVIEW = "liora.preview"
        const val EXTRA_PREVIEW_DESTINATION = "liora.preview.destination"
        const val EXTRA_PREVIEW_DRAWER = "liora.preview.drawer"
        const val EXTRA_PREVIEW_DRAWER_PROGRESS = "liora.preview.drawer.progress"
        const val EXTRA_PREVIEW_CATEGORY = "liora.preview.category"
        const val PREVIEW_PLAN = "plan"
        const val PREVIEW_RECORDS = "records"
        const val PREVIEW_PROFILE = "profile"
        const val PREVIEW_CATEGORY_HOME = "home"
        const val PREVIEW_CATEGORY_CHILD = "child"
        const val PREVIEW_CATEGORY_WORK = "work"
        const val PREVIEW_CATEGORY_KNOWLEDGE = "knowledge"
        const val PREVIEW_CATEGORY_TOOL = "tool"
        const val DRAWER_EDGE_WIDTH_DP = 72
        const val DRAWER_SYSTEM_GESTURE_EXCLUSION_DP = 32
        const val DRAWER_DRAG_START_DP = 10
        const val DRAWER_WIDTH_DP = 316
        const val DRAWER_CONTENT_SHIFT_DP = 18
        const val DRAWER_SETTLE_THRESHOLD = 0.4f
        const val DRAWER_SCRIM_MAX_ALPHA = 1f
        const val DRAWER_SETTLE_DURATION_MS = 180L
        const val EXIT_REPEAT_WINDOW_MS = 2_000L
        val CHILD_BIRTH_DATE: LocalDate = LocalDate.of(2022, 8, 26)
    }
}
