package com.lwangpan.liora.familyhub.presentation

class RepeatBackExitPolicy(
    private val nowMillis: () -> Long,
    private val repeatWindowMillis: Long,
) {
    private var firstBackAt: Long? = null

    fun shouldExit(): Boolean {
        val now = nowMillis()
        val previous = firstBackAt
        return if (previous != null && now - previous in 0..repeatWindowMillis) {
            firstBackAt = null
            true
        } else {
            firstBackAt = now
            false
        }
    }

    fun reset() {
        firstBackAt = null
    }
}
