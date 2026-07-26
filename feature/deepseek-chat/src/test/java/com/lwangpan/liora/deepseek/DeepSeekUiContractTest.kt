package com.lwangpan.liora.deepseek

import java.io.File
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DeepSeekUiContractTest {
    @Test fun appDeclaresInternetPermissionForChatReplies() {
        val manifest = projectFile("../../app/src/main/AndroidManifest.xml").readText()

        assertTrue(manifest.contains("android.permission.INTERNET"))
    }

    @Test fun composerUsesUnclippedImageButtonAndHistoryHasDiscoverableLabel() {
        val layout = projectFile("src/main/res/layout/activity_deepseek_chat.xml").readText()
        val strings = projectFile("src/main/res/values/strings.xml").readText()

        assertTrue(layout.contains("<ImageButton"))
        assertFalse(layout.contains("android:text=\"@string/deepseek_send_icon\""))
        assertTrue(strings.contains("<string name=\"deepseek_history_label\">对话</string>"))
        assertTrue(strings.contains("deepseek_message_sending"))
        assertTrue(strings.contains("deepseek_message_waiting"))
        assertTrue(strings.contains("deepseek_message_generating"))
    }

    @Test fun rootInsetsKeepComposerAboveSoftwareKeyboard() {
        val activity = projectFile(
            "src/main/java/com/lwangpan/liora/deepseek/presentation/DeepSeekChatActivity.kt",
        ).readText()

        assertTrue(activity.contains("WindowInsetsCompat.Type.ime()"))
        assertTrue(activity.contains("maxOf(bars.bottom, ime.bottom)"))
    }

    private fun projectFile(path: String): File = File(System.getProperty("user.dir"), path)
}
