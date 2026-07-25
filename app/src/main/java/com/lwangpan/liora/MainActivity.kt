package com.lwangpan.liora

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import com.lwangpan.liora.familyhub.presentation.FamilyHubActivity

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        startActivity(Intent(this, FamilyHubActivity::class.java))
        finish()
    }
}
