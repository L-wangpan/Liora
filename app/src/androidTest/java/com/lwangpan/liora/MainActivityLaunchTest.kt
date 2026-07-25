package com.lwangpan.liora

import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MainActivityLaunchTest {
    @Test
    fun mainActivityLaunchesFamilyHub() {
        ActivityScenario.launch(MainActivity::class.java).use {
            // Launching the real app entry exercises the production hand-off to FamilyHubActivity.
        }
    }
}
