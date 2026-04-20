package com.screenmirror.app

import android.app.admin.DeviceAdminReceiver
import android.content.Context
import android.content.Intent
import android.widget.Toast

/**
 * Device Admin Receiver.
 * When this app is set as Device Owner (via adb dpm set-device-owner),
 * it gains elevated system-level privileges to toggle ADB wirelessly.
 */
class MirrorDeviceAdminReceiver : DeviceAdminReceiver() {

    override fun onEnabled(context: Context, intent: Intent) {
        Toast.makeText(context, "Screen Mirror: Device Admin enabled", Toast.LENGTH_SHORT).show()
    }

    override fun onDisabled(context: Context, intent: Intent) {
        Toast.makeText(context, "Screen Mirror: Device Admin disabled", Toast.LENGTH_SHORT).show()
    }
}
