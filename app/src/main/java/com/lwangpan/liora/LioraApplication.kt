package com.lwangpan.liora

import android.app.Application
import com.lwangpan.liora.image.ImageFoundation

class LioraApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        ImageFoundation.initialize(this)
    }
}
