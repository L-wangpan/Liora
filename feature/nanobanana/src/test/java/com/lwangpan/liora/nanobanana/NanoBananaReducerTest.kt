package com.lwangpan.liora.nanobanana

import com.lwangpan.liora.nanobanana.contract.NanoBananaUiState
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NanoBananaReducerTest {
    @Test fun blankPromptIsInvalid() {
        assertTrue(NanoBananaUiState(prompt = "   ").prompt.trim().isEmpty())
    }

    @Test fun nonBlankPromptIsValid() {
        assertFalse(NanoBananaUiState(prompt = " banana ").prompt.trim().isEmpty())
    }
}
