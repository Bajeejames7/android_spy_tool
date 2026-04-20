package com.screenmirror.app

import android.content.Context
import android.net.wifi.WifiManager
import android.provider.Settings
import android.util.Log
import java.net.InetAddress

/**
 * Manages ADB Wireless Debugging state.
 *
 * On Android 11+ (API 30+), Wireless ADB can be toggled via the
 * Settings.Global ADB_WIFI_ENABLED key when the app is Device Owner.
 *
 * Device Owner setup (one-time, no cable needed if Wi-Fi ADB pairing used):
 *   adb shell dpm set-device-owner com.screenmirror.app/.MirrorDeviceAdminReceiver
 */
object AdbManager {

    private const val TAG = "AdbManager"
    private const val ADB_WIFI_ENABLED = "adb_wifi_enabled"
    // Default ADB wireless port on Android 11+
    const val ADB_WIFI_PORT = 5555

    /**
     * Enable ADB over Wi-Fi. Requires Device Owner privilege.
     */
    fun enableAdbWireless(context: Context): Boolean {
        return try {
            Settings.Global.putInt(context.contentResolver, ADB_WIFI_ENABLED, 1)
            Log.d(TAG, "ADB Wireless enabled")
            true
        } catch (e: SecurityException) {
            Log.e(TAG, "Not Device Owner — cannot toggle ADB wirelessly: ${e.message}")
            false
        }
    }

    /**
     * Returns whether ADB wireless is currently on.
     */
    fun isAdbWirelessEnabled(context: Context): Boolean {
        return Settings.Global.getInt(context.contentResolver, ADB_WIFI_ENABLED, 0) == 1
    }

    /**
     * Gets the device's current Wi-Fi IP address.
     */
    fun getWifiIpAddress(context: Context): String {
        val wifiManager = context.applicationContext
            .getSystemService(Context.WIFI_SERVICE) as WifiManager
        val ip = wifiManager.connectionInfo.ipAddress
        return if (ip == 0) {
            // Fallback to InetAddress
            try {
                InetAddress.getLocalHost().hostAddress ?: "Unknown"
            } catch (e: Exception) {
                "Unknown"
            }
        } else {
            // Convert int IP to dotted string
            String.format(
                "%d.%d.%d.%d",
                ip and 0xff,
                ip shr 8 and 0xff,
                ip shr 16 and 0xff,
                ip shr 24 and 0xff
            )
        }
    }
}
