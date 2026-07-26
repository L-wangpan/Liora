package com.lwangpan.liora.image

import android.content.Context
import com.facebook.drawee.backends.pipeline.Fresco

object ImageFoundation {
    fun initialize(context: Context) {
        if (!Fresco.hasBeenInitialized()) Fresco.initialize(context.applicationContext)
    }
}
