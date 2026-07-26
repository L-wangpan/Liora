package com.lwangpan.liora.deepseek.presentation

import android.app.AlertDialog
import android.graphics.BitmapFactory
import android.graphics.Typeface
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.core.widget.doAfterTextChanged
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.lwangpan.liora.deepseek.BuildConfig
import com.lwangpan.liora.deepseek.R
import com.lwangpan.liora.deepseek.contract.ChatResponseState
import com.lwangpan.liora.deepseek.contract.DeepSeekIntent
import com.lwangpan.liora.deepseek.contract.DeepSeekUiState
import com.lwangpan.liora.deepseek.data.DeepSeekChatRepository
import com.lwangpan.liora.deepseek.data.DeepSeekErrorCode
import com.lwangpan.liora.deepseek.data.HttpDeepSeekRemoteDataSource
import com.lwangpan.liora.deepseek.data.PreferencesDeepSeekHistoryDataSource
import com.lwangpan.liora.deepseek.data.PrivateChatAttachmentStore
import com.lwangpan.liora.deepseek.domain.ChatDeliveryStatus
import com.lwangpan.liora.deepseek.domain.ChatMessage
import com.lwangpan.liora.deepseek.domain.ChatRole
import com.lwangpan.liora.network.OkHttpNetworkClient
import java.io.File
import java.text.DateFormat
import java.util.Date
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class DeepSeekChatActivity : ComponentActivity() {
    private val viewModel: DeepSeekViewModel by viewModels {
        val repository = DeepSeekChatRepository(
            PreferencesDeepSeekHistoryDataSource(
                getSharedPreferences(PREFERENCES_NAME, MODE_PRIVATE),
                Dispatchers.IO,
            ),
            HttpDeepSeekRemoteDataSource(BuildConfig.DEEPSEEK_API_KEY, OkHttpNetworkClient()),
        )
        DeepSeekViewModel.Factory(
            repository,
            PrivateChatAttachmentStore(contentResolver, filesDir, Dispatchers.IO),
            DeepSeekUiCopy(
                newThreadTitle = getString(R.string.deepseek_new_thread_title),
                imageOnlyMessage = getString(R.string.deepseek_image_only_message),
                defaultError = getString(R.string.deepseek_error_default),
                errorMessages = mapOf(
                    DeepSeekErrorCode.MISSING_API_KEY to getString(R.string.deepseek_error_missing_key),
                    DeepSeekErrorCode.INVALID_API_KEY to getString(R.string.deepseek_error_invalid_key),
                    DeepSeekErrorCode.INSUFFICIENT_BALANCE to getString(R.string.deepseek_error_balance),
                    DeepSeekErrorCode.INVALID_CONTENT to getString(R.string.deepseek_error_content),
                    DeepSeekErrorCode.RATE_LIMITED to getString(R.string.deepseek_error_rate_limit),
                    DeepSeekErrorCode.SERVER_BUSY to getString(R.string.deepseek_error_server),
                    DeepSeekErrorCode.NETWORK to getString(R.string.deepseek_error_network),
                    DeepSeekErrorCode.PROTOCOL to getString(R.string.deepseek_error_protocol),
                    DeepSeekErrorCode.EMPTY_RESPONSE to getString(R.string.deepseek_error_empty),
                    DeepSeekErrorCode.INTERRUPTED_RESPONSE to getString(R.string.deepseek_error_interrupted),
                    DeepSeekErrorCode.ATTACHMENT_READ to getString(R.string.deepseek_error_attachment),
                ),
            ),
        )
    }
    private val pickImage = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        uri?.let { viewModel.accept(DeepSeekIntent.AttachmentSelected(it.toString())) }
    }

    private lateinit var messages: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var input: EditText
    private lateinit var send: TextView
    private lateinit var status: TextView
    private lateinit var preview: View
    private lateinit var previewImage: ImageView
    private val messageTextViews = mutableMapOf<String, TextView>()
    private var renderedThreadId: String? = null
    private var renderedMessageShape: List<MessageShape> = emptyList()
    private var latestState = DeepSeekUiState()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_deepseek_chat)
        bindViews()
        bindActions()
        bindInsets()
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.state.collect(::render)
            }
        }
    }

    private fun bindViews() {
        messages = findViewById(R.id.deepseek_messages)
        scroll = findViewById(R.id.deepseek_scroll)
        input = findViewById(R.id.deepseek_input)
        send = findViewById(R.id.deepseek_send)
        status = findViewById(R.id.deepseek_status)
        preview = findViewById(R.id.deepseek_attachment_preview)
        previewImage = findViewById(R.id.deepseek_attachment_image)
    }

    private fun bindActions() {
        findViewById<View>(R.id.deepseek_back).setOnClickListener { finish() }
        findViewById<View>(R.id.deepseek_history).setOnClickListener { showHistory() }
        findViewById<View>(R.id.deepseek_attach).setOnClickListener { pickImage.launch("image/*") }
        findViewById<View>(R.id.deepseek_attachment_remove).setOnClickListener {
            viewModel.accept(DeepSeekIntent.AttachmentRemoved)
        }
        input.doAfterTextChanged { viewModel.accept(DeepSeekIntent.DraftChanged(it.toString())) }
        send.setOnClickListener { viewModel.accept(DeepSeekIntent.SendRequested) }
    }

    private fun bindInsets() {
        val root = findViewById<View>(R.id.deepseek_root)
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(
                resources.getDimensionPixelSize(R.dimen.secondary_page_horizontal_padding),
                bars.top + resources.getDimensionPixelSize(R.dimen.secondary_page_top_spacing),
                resources.getDimensionPixelSize(R.dimen.secondary_page_horizontal_padding),
                bars.bottom,
            )
            insets
        }
    }

    private fun render(state: DeepSeekUiState) {
        val previousState = latestState
        latestState = state
        if (input.text.toString() != state.draft) {
            input.setText(state.draft)
            input.setSelection(state.draft.length)
        }
        input.error = if (state.inputError) getString(R.string.deepseek_input_required) else null
        send.alpha = if (state.isRequestActive) DISABLED_ALPHA else ENABLED_ALPHA
        send.isEnabled = !state.isRequestActive
        renderStatus(state.responseState)
        renderPreview(state.pendingImagePath)
        val thread = state.activeThread
        findViewById<TextView>(R.id.deepseek_title).text = thread?.title?.ifBlank {
            getString(R.string.deepseek_new_thread_title)
        } ?: getString(R.string.deepseek_title)
        val shape = thread?.messages.orEmpty().map(MessageShape::from)
        if (state.activeThreadId != renderedThreadId || shape != renderedMessageShape) {
            rebuildMessages(thread?.messages.orEmpty())
            renderedThreadId = state.activeThreadId
            renderedMessageShape = shape
        } else {
            thread?.messages.orEmpty().forEach { message ->
                messageTextViews[message.id]?.text = message.displayText()
            }
        }
        if (previousState.activeThread?.messages != thread?.messages ||
            previousState.responseState != state.responseState
        ) {
            scroll.post { scroll.fullScroll(View.FOCUS_DOWN) }
        }
    }

    private fun renderStatus(responseState: ChatResponseState) {
        val textId = when (responseState) {
            ChatResponseState.Idle -> null
            ChatResponseState.Connecting -> R.string.deepseek_connecting
            ChatResponseState.Waiting -> R.string.deepseek_waiting
            ChatResponseState.Generating -> R.string.deepseek_generating
            ChatResponseState.TakingLonger -> R.string.deepseek_taking_longer
        }
        status.visibility = if (textId == null) View.GONE else View.VISIBLE
        textId?.let(status::setText)
    }

    private fun renderPreview(path: String?) {
        preview.visibility = if (path == null) View.GONE else View.VISIBLE
        if (path != null) {
            previewImage.setImageBitmap(decodeSampledBitmap(path, PREVIEW_IMAGE_MAX_PIXELS))
        } else {
            previewImage.setImageDrawable(null)
        }
    }

    private fun rebuildMessages(values: List<ChatMessage>) {
        messages.removeAllViews()
        messageTextViews.clear()
        if (values.isEmpty()) {
            messages.addView(welcomePanel())
            return
        }
        values.forEach { messages.addView(messageRow(it)) }
    }

    private fun welcomePanel(): View = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        gravity = Gravity.CENTER
        setPadding(0, dp(52), 0, dp(24))
        addView(TextView(this@DeepSeekChatActivity).apply {
            text = getString(R.string.deepseek_assistant_avatar)
            gravity = Gravity.CENTER
            textSize = 28f
            setTextColor(getColor(R.color.deepseek_surface))
            background = getDrawable(R.drawable.deepseek_avatar_background)
            setTypeface(typeface, Typeface.BOLD)
            contentDescription = getString(R.string.deepseek_assistant_avatar_description)
        }, LinearLayout.LayoutParams(dp(64), dp(64)))
        addView(label(getString(R.string.deepseek_welcome_title), 24f).apply {
            gravity = Gravity.CENTER
            setTypeface(typeface, Typeface.BOLD)
        }, matchWrap().apply { topMargin = dp(18) })
        addView(label(getString(R.string.deepseek_welcome_body), 14f).apply {
            gravity = Gravity.CENTER
            setTextColor(getColor(R.color.deepseek_muted))
        }, matchWrap().apply { topMargin = dp(8) })
        listOf(
            R.string.deepseek_suggestion_plan,
            R.string.deepseek_suggestion_write,
            R.string.deepseek_suggestion_idea,
        ).forEach { textId ->
            addView(Button(this@DeepSeekChatActivity).apply {
                text = getString(textId)
                isAllCaps = false
                setOnClickListener { viewModel.accept(DeepSeekIntent.DraftChanged(text.toString())) }
            }, matchWrap().apply { topMargin = dp(9) })
        }
    }

    private fun messageRow(message: ChatMessage): View = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = if (message.role == ChatRole.USER) Gravity.END else Gravity.START
        if (message.role == ChatRole.ASSISTANT) {
            addView(TextView(this@DeepSeekChatActivity).apply {
                text = getString(R.string.deepseek_assistant_avatar)
                gravity = Gravity.CENTER
                textSize = 14f
                setTextColor(getColor(R.color.deepseek_surface))
                background = getDrawable(R.drawable.deepseek_avatar_background)
                contentDescription = getString(R.string.deepseek_assistant_avatar_description)
            }, LinearLayout.LayoutParams(dp(30), dp(30)).apply { marginEnd = dp(8) })
        }
        addView(messageBubble(message))
    }.also {
        it.layoutParams = matchWrap().apply { bottomMargin = dp(14) }
    }

    private fun messageBubble(message: ChatMessage): View = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(14), dp(11), dp(14), dp(11))
        background = getDrawable(
            if (message.role == ChatRole.USER) R.drawable.deepseek_user_bubble
            else R.drawable.deepseek_assistant_bubble,
        )
        message.imagePath?.let { path -> addView(messageImage(path), wrap(dp(220)).apply { bottomMargin = dp(8) }) }
        val messageText = label(message.displayText(), 16f).apply {
            maxWidth = (resources.displayMetrics.widthPixels * MESSAGE_MAX_WIDTH_RATIO).toInt()
            setTextColor(getColor(
                if (message.role == ChatRole.USER) R.color.deepseek_surface else R.color.deepseek_ink,
            ))
        }
        messageTextViews[message.id] = messageText
        addView(messageText)
        when (message.status) {
            ChatDeliveryStatus.FAILED -> {
                addView(label(message.errorMessage.orEmpty(), 12f).apply {
                    setTextColor(getColor(R.color.deepseek_error))
                    setPadding(0, dp(7), 0, 0)
                })
                addView(Button(this@DeepSeekChatActivity).apply {
                    text = getString(R.string.deepseek_retry)
                    isAllCaps = false
                    setOnClickListener { viewModel.accept(DeepSeekIntent.RetryRequested(message.id)) }
                }, wrap().apply { topMargin = dp(6) })
            }
            ChatDeliveryStatus.INTERRUPTED -> addView(label(getString(R.string.deepseek_interrupted), 12f).apply {
                setTextColor(getColor(R.color.deepseek_muted))
                setPadding(0, dp(7), 0, 0)
            })
            else -> Unit
        }
    }

    private fun messageImage(path: String): View {
        val bitmap = File(path).takeIf(File::isFile)?.let {
            decodeSampledBitmap(it.absolutePath, MESSAGE_IMAGE_MAX_PIXELS)
        }
        return if (bitmap == null) {
            label(getString(R.string.deepseek_image_missing), 12f).apply {
                setTextColor(getColor(R.color.deepseek_muted))
            }
        } else ImageView(this).apply {
            setImageBitmap(bitmap)
            adjustViewBounds = true
            scaleType = ImageView.ScaleType.CENTER_CROP
            contentDescription = getString(R.string.deepseek_image_message)
        }
    }

    private fun ChatMessage.displayText(): String = when {
        text.isNotEmpty() -> text
        role == ChatRole.ASSISTANT && status == ChatDeliveryStatus.STREAMING ->
            getString(R.string.deepseek_typing_dots)
        imagePath != null -> getString(R.string.deepseek_image_message)
        else -> ""
    }

    private fun showHistory() {
        val threads = latestState.threads
        if (threads.isEmpty()) return
        val labels = threads.map { thread ->
            val title = thread.title.ifBlank { getString(R.string.deepseek_new_thread_title) }
            getString(R.string.deepseek_history_item, title, formatTime(thread.updatedAtMillis))
        }.toTypedArray()
        AlertDialog.Builder(this)
            .setTitle(R.string.deepseek_history)
            .setItems(labels) { _, index ->
                viewModel.accept(DeepSeekIntent.ThreadSelected(threads[index].id))
            }
            .setPositiveButton(R.string.deepseek_new_chat) { _, _ ->
                viewModel.accept(DeepSeekIntent.NewThreadRequested)
            }
            .setNeutralButton(R.string.deepseek_clear_chat) { _, _ ->
                viewModel.accept(DeepSeekIntent.ClearCurrentRequested)
            }
            .setNegativeButton(android.R.string.cancel, null)
            .show()
    }

    private fun formatTime(value: Long): String =
        DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(value))

    private fun decodeSampledBitmap(path: String, maxDimensionPixels: Int) =
        BitmapFactory.Options().run {
            inJustDecodeBounds = true
            BitmapFactory.decodeFile(path, this)
            var sampleSize = 1
            while (outWidth / sampleSize > maxDimensionPixels || outHeight / sampleSize > maxDimensionPixels) {
                sampleSize *= 2
            }
            inJustDecodeBounds = false
            inSampleSize = sampleSize
            BitmapFactory.decodeFile(path, this)
        }

    private fun label(value: String, size: Float) = TextView(this).apply {
        text = value
        textSize = size
        setTextColor(getColor(R.color.deepseek_ink))
        setLineSpacing(0f, LINE_SPACING_MULTIPLIER)
    }

    private fun matchWrap() = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)
    private fun wrap(height: Int = LinearLayout.LayoutParams.WRAP_CONTENT) =
        LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, height)
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private data class MessageShape(
        val id: String,
        val imagePath: String?,
        val status: ChatDeliveryStatus,
        val errorMessage: String?,
    ) {
        companion object {
            fun from(message: ChatMessage) = MessageShape(
                message.id,
                message.imagePath,
                message.status,
                message.errorMessage,
            )
        }
    }

    private companion object {
        const val PREFERENCES_NAME = "liora_deepseek_chat"
        const val DISABLED_ALPHA = 0.45f
        const val ENABLED_ALPHA = 1f
        const val MESSAGE_MAX_WIDTH_RATIO = 0.76f
        const val LINE_SPACING_MULTIPLIER = 1.12f
        const val PREVIEW_IMAGE_MAX_PIXELS = 240
        const val MESSAGE_IMAGE_MAX_PIXELS = 900
    }
}
