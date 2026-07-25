package com.lwangpan.liora.familyhub.presentation

import android.app.AlertDialog
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.viewModels
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.lwangpan.liora.familyhub.R
import com.lwangpan.liora.familyhub.contract.FamilyHubEffect
import com.lwangpan.liora.familyhub.contract.FamilyHubIntent
import com.lwangpan.liora.familyhub.contract.FamilyHubUiState
import com.lwangpan.liora.familyhub.data.FamilyHubRepository
import com.lwangpan.liora.familyhub.data.PreferencesFamilyHubDataSource
import com.lwangpan.liora.familyhub.domain.FamilyTask
import com.lwangpan.liora.familyhub.domain.GrowthRecord
import com.lwangpan.liora.familyhub.domain.HubDestination
import com.lwangpan.liora.familyhub.domain.TaskFilter
import com.lwangpan.liora.familyhub.domain.TaskPriority
import com.lwangpan.liora.familyhub.domain.TaskStatus
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class FamilyHubActivity : ComponentActivity() {
    private var renderedDestination: HubDestination? = null
    private val viewModel: FamilyHubViewModel by viewModels {
        FamilyHubViewModel.Factory(
            FamilyHubRepository(
                PreferencesFamilyHubDataSource(
                    getSharedPreferences("liora_family_hub", MODE_PRIVATE),
                    Dispatchers.IO,
                ),
            ),
        )
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_family_hub)
        findViewById<TextView>(R.id.home_greeting).text = "${greeting()}，我的家庭"
        bindStaticActions()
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
        findViewById<View>(R.id.module_tasks).setOnClickListener { select(HubDestination.PLAN) }
        findViewById<View>(R.id.module_growth).setOnClickListener { select(HubDestination.RECORDS) }

        listOf(R.id.module_work, R.id.module_tools, R.id.module_knowledge).forEach { id ->
            findViewById<View>(id).setOnClickListener {
                Toast.makeText(this, "这个家庭空间正在建设中", Toast.LENGTH_SHORT).show()
            }
        }

        findViewById<View>(R.id.filter_today).setOnClickListener { filter(TaskFilter.TODAY) }
        findViewById<View>(R.id.filter_week).setOnClickListener { filter(TaskFilter.WEEK) }
        findViewById<View>(R.id.filter_all).setOnClickListener { filter(TaskFilter.ALL) }
        findViewById<View>(R.id.add_task).setOnClickListener {
            showCreateDialog(
                title = "添加家庭任务",
                hint = "例如：准备周末采购清单",
            ) { viewModel.accept(FamilyHubIntent.AddTask(it)) }
        }
        findViewById<View>(R.id.add_growth).setOnClickListener {
            showCreateDialog(
                title = "记录成长瞬间",
                hint = "例如：第一次独立读完绘本",
            ) { viewModel.accept(FamilyHubIntent.AddGrowthRecord(it)) }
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
                renderTasks(state.visibleTasks)
                renderGrowth(state.growthRecords)
            }
        }
    }

    private fun renderHome(state: FamilyHubUiState.Content) {
        findViewById<TextView>(R.id.home_progress_text).text =
            "${state.todayCompleted} / ${state.todayTotal}"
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
        val container = findViewById<LinearLayout>(R.id.growth_list)
        container.removeAllViews()
        records.forEach { container.addView(growthCard(it)) }
        findViewById<View>(R.id.growth_empty).visibility =
            if (records.isEmpty()) View.VISIBLE else View.GONE
    }

    private fun taskRow(task: FamilyTask, compact: Boolean): View {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            minimumHeight = dp(if (compact) 54 else 88)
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
                showCreateDialog(
                    title = "编辑家庭任务",
                    hint = task.title,
                    initialValue = task.title,
                ) { viewModel.accept(FamilyHubIntent.EditTask(task.id, it)) }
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
            textColumn.addView(TextView(this).apply {
                text = buildString {
                    append(categoryLabel(task))
                    if (task.priority == TaskPriority.HIGH) append("  ·  重要")
                    task.dueDate?.let { append("  ·  ${it.format(DateTimeFormatter.ofPattern("M月d日"))}") }
                }
                textSize = 13f
                setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_muted))
                setPadding(0, dp(5), 0, 0)
            })
        }
        row.addView(checkbox)
        row.addView(textColumn)
        return row
    }

    private fun growthCard(record: GrowthRecord): View = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        minimumHeight = dp(104)
        setPadding(dp(18), dp(16), dp(18), dp(16))
        background = ContextCompat.getDrawable(this@FamilyHubActivity, R.drawable.hub_card)
        elevation = dp(1).toFloat()
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        ).apply { bottomMargin = dp(12) }
        contentDescription = "${record.title}，长按删除"
        addView(TextView(this@FamilyHubActivity).apply {
            text = record.title
            textSize = 17f
            setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_ink))
            setTypeface(typeface, android.graphics.Typeface.BOLD)
        })
        addView(TextView(this@FamilyHubActivity).apply {
            text = record.date.format(DateTimeFormatter.ofPattern("M月d日"))
            textSize = 13f
            setTextColor(ContextCompat.getColor(this@FamilyHubActivity, R.color.hub_muted))
            setPadding(0, dp(10), 0, 0)
        })
        setOnLongClickListener {
            confirmDelete("删除“${record.title}”？") {
                viewModel.accept(FamilyHubIntent.DeleteGrowthRecord(record.id))
            }
            true
        }
        setOnClickListener {
            showCreateDialog(
                title = "编辑成长记录",
                hint = record.title,
                initialValue = record.title,
            ) { viewModel.accept(FamilyHubIntent.EditGrowthRecord(record.id, it)) }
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
            findViewById<TextView>(id).setTextColor(
                ContextCompat.getColor(this, if (item == destination) R.color.hub_teal else R.color.hub_muted),
            )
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

    private fun select(destination: HubDestination) =
        viewModel.accept(FamilyHubIntent.SelectDestination(destination))

    private fun filter(filter: TaskFilter) =
        viewModel.accept(FamilyHubIntent.SelectTaskFilter(filter))

    private fun categoryLabel(task: FamilyTask): String = when (task.category) {
        com.lwangpan.liora.familyhub.domain.TaskCategory.HOME -> "家庭"
        com.lwangpan.liora.familyhub.domain.TaskCategory.CHILD -> "孩子"
        com.lwangpan.liora.familyhub.domain.TaskCategory.WORK -> "工作"
        com.lwangpan.liora.familyhub.domain.TaskCategory.KNOWLEDGE -> "知识"
        com.lwangpan.liora.familyhub.domain.TaskCategory.TOOL -> "工具"
    }

    private fun greeting(): String = when (LocalTime.now().hour) {
        in 5..11 -> "早上好"
        in 12..17 -> "下午好"
        else -> "晚上好"
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
