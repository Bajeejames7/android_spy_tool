package com.screenmirror.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Starts the mirror service automatically on device boot.
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED) {
            val serviceIntent = Intent(context, MirrorService::class.java)
            context.startForegroundService(serviceIntent)
        }
    }
}
