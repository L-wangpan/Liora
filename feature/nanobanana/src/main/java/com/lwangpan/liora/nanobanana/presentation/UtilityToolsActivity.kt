package com.lwangpan.liora.nanobanana.presentation

import android.content.Intent
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.Space
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.lwangpan.liora.nanobanana.R
import com.lwangpan.liora.utilitynavigation.UtilityNavigationContract

class UtilityToolsActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(18), dp(24), dp(36))
            setBackgroundColor(getColor(R.color.hub_ivory))
        }
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(dp(24), bars.top + dp(18), dp(24), bars.bottom + dp(36))
            insets
        }
        root.addView(toolbar())
        root.addView(text(getString(R.string.nano_tools_subtitle), 15f).apply {
            setTextColor(getColor(R.color.hub_muted))
        }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(12) })
        root.addView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(22), dp(22), dp(22), dp(22)); background = getDrawable(R.drawable.hub_card)
            addView(text(getString(R.string.nano_card_title_with_icon), 21f))
            addView(text(getString(R.string.nano_card_description), 14f).apply {
                setTextColor(getColor(R.color.hub_muted)); setPadding(0, dp(8), 0, 0)
            })
            setOnClickListener { startActivity(Intent(this@UtilityToolsActivity, NanoBananaActivity::class.java)) }
        }, LinearLayout.LayoutParams(-1, dp(126)).apply { topMargin = dp(24) })
        root.addView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(22), dp(22), dp(22), dp(22)); background = getDrawable(R.drawable.hub_card)
            addView(text(getString(R.string.tools_deepseek_card_title), 21f))
            addView(text(getString(R.string.tools_deepseek_card_description), 14f).apply {
                setTextColor(getColor(R.color.hub_muted)); setPadding(0, dp(8), 0, 0)
            })
            setOnClickListener {
                startActivity(Intent(UtilityNavigationContract.ACTION_OPEN_DEEPSEEK_CHAT).setPackage(packageName))
            }
        }, LinearLayout.LayoutParams(-1, dp(126)).apply { topMargin = dp(14) })
        setContentView(root)
    }

    private fun toolbar() = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
        addView(text(getString(R.string.nano_back_arrow), 28f).apply {
            gravity = Gravity.START or Gravity.CENTER_VERTICAL
            contentDescription = getString(R.string.nano_back)
            setOnClickListener { finish() }
        }, LinearLayout.LayoutParams(dp(48), dp(48)))
        addView(text(getString(R.string.nano_tools_title), 22f).apply {
            gravity = Gravity.CENTER; setTypeface(typeface, android.graphics.Typeface.BOLD)
        }, LinearLayout.LayoutParams(0, -2, 1f))
        addView(Space(this@UtilityToolsActivity), LinearLayout.LayoutParams(dp(48), dp(48)))
    }.also { it.layoutParams = LinearLayout.LayoutParams(-1, dp(56)) }

    private fun text(value: String, size: Float) = TextView(this).apply {
        text = value; textSize = size; setTextColor(getColor(R.color.hub_ink))
    }
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
}
