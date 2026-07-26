package com.lwangpan.liora.nanobanana.presentation

import android.Manifest
import android.content.ContentValues
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Build
import android.os.Bundle
import android.provider.MediaStore
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.Space
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.core.content.ContextCompat
import androidx.core.widget.doAfterTextChanged
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.lwangpan.liora.nanobanana.BuildConfig
import com.lwangpan.liora.nanobanana.R
import com.lwangpan.liora.nanobanana.contract.NanoBananaIntent
import com.lwangpan.liora.nanobanana.contract.NanoBananaUiState
import com.lwangpan.liora.nanobanana.data.HttpNanoBananaDataSource
import com.lwangpan.liora.nanobanana.data.NanoBananaRepository
import com.lwangpan.liora.nanobanana.data.NetworkNanoBananaImageDataSource
import com.lwangpan.liora.nanobanana.data.PreferencesNanoBananaHistoryDataSource
import com.lwangpan.liora.nanobanana.domain.ImageGenerationRecord
import com.lwangpan.liora.nanobanana.domain.ImageGenerationStatus
import com.lwangpan.liora.network.OkHttpNetworkClient
import com.lwangpan.liora.image.NetworkImageView
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class NanoBananaActivity : ComponentActivity() {
    private enum class Page { CREATE, HISTORY, DETAIL }

    private lateinit var host: FrameLayout
    private var page = Page.CREATE
    private var selectedRecord: ImageGenerationRecord? = null
    private var latestState = NanoBananaUiState()
    private var handledGenerationId: String? = null
    private var pendingSaveBitmap: Bitmap? = null
    private val imageCache = mutableMapOf<String, Bitmap>()
    private val storagePermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) pendingSaveBitmap?.let(::saveBitmap)
        else toast(R.string.nano_save_failed)
    }
    private val viewModel: NanoBananaViewModel by viewModels {
        val networkClient = OkHttpNetworkClient()
        NanoBananaViewModel.Factory(NanoBananaRepository(
            HttpNanoBananaDataSource(BuildConfig.NANOBANANA_API_KEY, networkClient),
            PreferencesNanoBananaHistoryDataSource(
                getSharedPreferences("liora_nano_banana", MODE_PRIVATE), Dispatchers.IO,
            ),
        ), NetworkNanoBananaImageDataSource(networkClient))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        host = FrameLayout(this).apply { setBackgroundColor(getColor(R.color.hub_ivory)) }
        ViewCompat.setOnApplyWindowInsetsListener(host) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(0, bars.top, 0, bars.bottom)
            insets
        }
        setContentView(host)
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() = navigateBack()
        })
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) { viewModel.state.collect(::render) }
        }
    }

    private fun render(state: NanoBananaUiState) {
        val previous = latestState
        latestState = state.copy(history = state.history.sortedByDescending { it.createdAtMillis })
        val completed = state.activeRecord?.takeIf { !state.isGenerating }
        if (completed != null && handledGenerationId != completed.id) {
            handledGenerationId = completed.id
            page = Page.HISTORY
            selectedRecord = null
            viewModel.accept(NanoBananaIntent.CreationReset)
            showPage(animate = host.childCount > 0)
            return
        }
        val renderChanged = host.childCount == 0 ||
            previous.isGenerating != state.isGenerating ||
            previous.promptError != state.promptError ||
            previous.history != state.history ||
            previous.imageBytes.keys != state.imageBytes.keys
        if (renderChanged) showPage(animate = host.childCount > 0)
    }

    private fun showPage(animate: Boolean) {
        val body = when (page) {
            Page.CREATE -> createPage()
            Page.HISTORY -> historyPage()
            Page.DETAIL -> detailPage(selectedRecord ?: return)
        }
        val content = ScrollView(this).apply {
            clipToPadding = false
            addView(body)
        }
        if (!animate) {
            host.removeAllViews(); host.addView(content)
            return
        }
        val old = host.getChildAt(0)
        old?.isEnabled = false
        old?.isClickable = false
        content.alpha = 0f
        content.translationX = dp(18).toFloat()
        host.addView(content)
        content.animate().alpha(1f).translationX(0f).setDuration(TRANSITION_MS).start()
        old?.animate()?.alpha(0f)?.translationX(-dp(12).toFloat())?.setDuration(TRANSITION_MS)
            ?.withEndAction { host.removeView(old) }?.start()
    }

    private fun createPage(): View = pageColumn().apply {
        addView(toolbar(getString(R.string.nano_title), ::navigateBack))
        addView(Button(this@NanoBananaActivity).apply {
            text = getString(R.string.nano_history_action)
            setOnClickListener { page = Page.HISTORY; showPage(true) }
        }, rowParams().apply { topMargin = dp(10) })
        val promptInput = EditText(this@NanoBananaActivity).apply {
            hint = getString(R.string.nano_prompt_hint)
            setText(latestState.prompt)
            minLines = 4; gravity = Gravity.TOP
            background = getDrawable(R.drawable.hub_field_background)
            setPadding(dp(16), dp(14), dp(16), dp(14))
            error = if (latestState.promptError) getString(R.string.nano_prompt_required) else null
            doAfterTextChanged { viewModel.accept(NanoBananaIntent.PromptChanged(it.toString())) }
        }
        addView(promptInput, rowParams(dp(142)).apply { topMargin = dp(18) })
        addView(Button(this@NanoBananaActivity).apply {
            text = getString(if (latestState.isGenerating) R.string.nano_generating else R.string.nano_generate)
            isEnabled = !latestState.isGenerating
            setOnClickListener { viewModel.accept(NanoBananaIntent.GenerateRequested) }
        }, rowParams(dp(54)).apply { topMargin = dp(12) })
        if (latestState.isGenerating) addView(generatingPanel(), rowParams(dp(150)).apply { topMargin = dp(14) })
    }

    private fun generatingPanel() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
        background = getDrawable(R.drawable.hub_card)
        addView(ProgressBar(this@NanoBananaActivity))
        addView(label(getString(R.string.nano_generating), 16f).apply { setPadding(0, dp(8), 0, 0) })
        addView(label(getString(R.string.nano_transition_subtitle), 13f).apply {
            setTextColor(getColor(R.color.hub_muted)); gravity = Gravity.CENTER
        })
        alpha = 0f; animate().alpha(1f).setDuration(FADE_MS).start()
    }

    private fun historyPage(): View = pageColumn().apply {
        addView(toolbar(getString(R.string.nano_history), ::navigateBack))
        addView(Button(this@NanoBananaActivity).apply {
            text = getString(R.string.nano_create_new)
            setOnClickListener { page = Page.CREATE; showPage(true) }
        }, rowParams(dp(52)).apply { topMargin = dp(10); bottomMargin = dp(16) })
        if (latestState.history.isEmpty()) addView(label(getString(R.string.nano_empty_history), 14f))
        latestState.history.forEach { addView(historyCard(it)) }
    }

    private fun historyCard(record: ImageGenerationRecord): View = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        setPadding(dp(12), dp(12), dp(14), dp(12)); background = getDrawable(R.drawable.hub_card)
        val thumbnail = NetworkImageView(this@NanoBananaActivity).apply {
            setBackgroundColor(getColor(R.color.hub_sage))
            contentDescription = getString(R.string.nano_history_image)
            setImageUrl(record.imageUrl)
        }
        addView(thumbnail, LinearLayout.LayoutParams(dp(108), dp(108)))
        addView(LinearLayout(this@NanoBananaActivity).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(14), 0, 0, 0)
            addView(label(record.prompt, 16f).apply { maxLines = 3 })
            addView(label(getString(R.string.nano_created_time, formatTime(record.createdAtMillis)), 13f).apply {
                setTextColor(getColor(R.color.hub_muted)); setPadding(0, dp(7), 0, 0)
            })
            addView(label(statusText(record), 13f).apply { setTextColor(getColor(R.color.hub_teal)) })
        }, LinearLayout.LayoutParams(0, -1, 1f))
        setOnClickListener { selectedRecord = record; page = Page.DETAIL; showPage(true) }
    }.also { it.layoutParams = rowParams(dp(132)).apply { bottomMargin = dp(12) } }

    private fun detailPage(record: ImageGenerationRecord): View = pageColumn().apply {
        addView(toolbar(getString(R.string.nano_history_detail), ::navigateBack))
        val image = ImageView(this@NanoBananaActivity).apply {
            scaleType = ImageView.ScaleType.CENTER_CROP; setBackgroundColor(getColor(R.color.hub_sage))
            contentDescription = getString(R.string.nano_result_description)
        }
        addView(image, rowParams(dp(360)).apply { topMargin = dp(18) })
        record.imageUrl?.let { loadInto(it, image) }
        addView(label(record.prompt, 19f).apply { setPadding(0, dp(18), 0, dp(7)) })
        addView(label(getString(R.string.nano_created_time, formatTime(record.createdAtMillis)), 13f).apply {
            setTextColor(getColor(R.color.hub_muted))
        })
        addView(Button(this@NanoBananaActivity).apply {
            text = getString(R.string.nano_edit_regenerate)
            setOnClickListener {
                viewModel.accept(NanoBananaIntent.EditPromptRequested(record.prompt))
                page = Page.CREATE; showPage(true)
            }
        }, rowParams(dp(52)).apply { topMargin = dp(18) })
        if (record.status == ImageGenerationStatus.SUCCESS && record.imageUrl != null) {
            addView(Button(this@NanoBananaActivity).apply {
                text = getString(R.string.nano_save)
                setOnClickListener { imageCache[record.imageUrl]?.let(::requestSave) }
            }, rowParams(dp(52)).apply { topMargin = dp(8) })
        }
        if (record.status == ImageGenerationStatus.FAILED) {
            addView(Button(this@NanoBananaActivity).apply {
                text = getString(R.string.nano_retry)
                setOnClickListener { page = Page.CREATE; viewModel.accept(NanoBananaIntent.RetryRequested(record)) }
            }, rowParams(dp(52)).apply { topMargin = dp(8) })
        }
    }

    private fun toolbar(title: String, back: () -> Unit) = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
        addView(label(getString(R.string.nano_back_arrow), 28f).apply {
            gravity = Gravity.START or Gravity.CENTER_VERTICAL
            contentDescription = getString(R.string.nano_back)
            setOnClickListener { back() }
        }, LinearLayout.LayoutParams(dp(48), dp(48)))
        addView(label(title, 22f).apply {
            gravity = Gravity.CENTER; setTypeface(typeface, android.graphics.Typeface.BOLD)
        }, LinearLayout.LayoutParams(0, -2, 1f))
        addView(Space(this@NanoBananaActivity), LinearLayout.LayoutParams(dp(48), dp(48)))
    }.also { it.layoutParams = LinearLayout.LayoutParams(-1, dp(56)) }

    private fun navigateBack() {
        when (page) {
            Page.DETAIL -> { page = Page.HISTORY; selectedRecord = null; showPage(true) }
            Page.HISTORY -> { page = Page.CREATE; showPage(true) }
            Page.CREATE -> finish()
        }
    }

    private fun loadInto(url: String, target: ImageView) {
        imageCache[url]?.let { target.setImageBitmap(it); return }
        latestState.imageBytes[url]?.let { bytes ->
            val bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size) ?: return
            imageCache[url] = bitmap
            target.alpha = 0f; target.setImageBitmap(bitmap); target.animate().alpha(1f).setDuration(FADE_MS).start()
            return
        }
        viewModel.accept(NanoBananaIntent.ImageRequested(url))
    }

    private fun requestSave(bitmap: Bitmap) {
        pendingSaveBitmap = bitmap
        if (Build.VERSION.SDK_INT <= 28 && ContextCompat.checkSelfPermission(
                this, Manifest.permission.WRITE_EXTERNAL_STORAGE,
            ) != PackageManager.PERMISSION_GRANTED
        ) storagePermission.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE) else saveBitmap(bitmap)
    }

    private fun saveBitmap(bitmap: Bitmap) = lifecycleScope.launch(Dispatchers.IO) {
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, "liora_${System.currentTimeMillis()}.jpg")
            put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
            if (Build.VERSION.SDK_INT >= 29) put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Liora")
        }
        val success = runCatching {
            contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)?.let { uri ->
                contentResolver.openOutputStream(uri)?.use { bitmap.compress(Bitmap.CompressFormat.JPEG, 95, it) }
            } == true
        }.getOrDefault(false)
        withContext(Dispatchers.Main) { toast(if (success) R.string.nano_saved else R.string.nano_save_failed) }
    }

    private fun pageColumn() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(24), dp(18), dp(24), dp(38))
        setBackgroundColor(getColor(R.color.hub_ivory))
    }

    private fun label(value: String, size: Float) = TextView(this).apply {
        text = value; textSize = size; setTextColor(getColor(R.color.hub_ink))
    }
    private fun statusText(record: ImageGenerationRecord) = when (record.status) {
        ImageGenerationStatus.WAITING -> getString(R.string.nano_status_waiting)
        ImageGenerationStatus.PROCESSING -> getString(R.string.nano_status_processing)
        ImageGenerationStatus.SUCCESS -> getString(R.string.nano_status_success)
        ImageGenerationStatus.FAILED -> record.errorMessage ?: getString(R.string.nano_status_failed)
    }
    private fun formatTime(value: Long) = SimpleDateFormat("yyyy年M月d日 HH:mm", Locale.CHINA).format(Date(value))
    private fun rowParams(height: Int = ViewGroup.LayoutParams.WRAP_CONTENT) = LinearLayout.LayoutParams(-1, height)
    private fun toast(resource: Int) = Toast.makeText(this, resource, Toast.LENGTH_SHORT).show()
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private companion object {
        const val TRANSITION_MS = 260L
        const val FADE_MS = 320L
    }
}
