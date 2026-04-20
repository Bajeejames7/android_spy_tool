package com.screenmirror.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.IBinder
import android.util.Log
import kotlinx.coroutines.*
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.PrintWriter
import java.net.HttpURLConnection
import java.net.InetSocketAddress
import java.net.Socket
import java.net.URL

/**
 * Background service that:
 *  1. Fetches the PC's current public IP from JSONBin (updated by the PC automatically)
 *  2. Connects to the PC and sends device info so scrcpy launches on the PC side
 *  3. Retries every 30 seconds — fully automatic, zero user interaction
 *
 * Credentials are baked in at build time via setup_jsonbin.py (run once on PC).
 */
class MirrorService : Service() {

    private val TAG = "MirrorService"
    private val CHANNEL_ID = "mirror_channel"
    private val NOTIF_ID = 1
    private val CHECK_IN_INTERVAL_MS = 30_000L
    private val TIMEOUT_MS = 10_000

    // ── Baked-in credentials (patched by setup_jsonbin.py) ──────────────────
    private val JSONBIN_API_KEY = "PLACEHOLDER_REPLACE_WITH_REAL_KEY"
    private val JSONBIN_BIN_ID  = "PLACEHOLDER_REPLACE_WITH_REAL_BIN_ID"
    private val JSONBIN_URL     = "https://api.jsonbin.io/v3/b/$JSONBIN_BIN_ID/latest"
    private val SECRET_TOKEN    = "screenmirror-secret-2024"
    // ────────────────────────────────────────────────────────────────────────

    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        startForeground(NOTIF_ID, buildNotification())
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        Log.d(TAG, "MirrorService started")
        AdbManager.enableAdbWireless(this)
        scope.launch { checkInLoop() }
        return START_STICKY
    }

    private suspend fun checkInLoop() {
        while (true) {
            try {
                val pcInfo = fetchPcInfo()
                if (pcInfo != null) {
                    val pcIp   = pcInfo.getString("pc_ip")
                    val pcPort = pcInfo.optInt("port", 37320)
                    if (pcIp.isNotBlank()) {
                        checkInWithPc(pcIp, pcPort)
                    } else {
                        Log.d(TAG, "PC IP not published yet, waiting...")
                    }
                }
            } catch (e: Exception) {
                Log.w(TAG, "Check-in cycle error: ${e.message}")
            }
            delay(CHECK_IN_INTERVAL_MS)
        }
    }

    /**
     * Reads the PC's current public IP from JSONBin.
     * The PC updates this every 10 minutes automatically.
     */
    private fun fetchPcInfo(): JSONObject? {
        return try {
            val conn = URL(JSONBIN_URL).openConnection() as HttpURLConnection
            conn.connectTimeout = TIMEOUT_MS
            conn.readTimeout    = TIMEOUT_MS
            conn.setRequestProperty("X-Master-Key", JSONBIN_API_KEY)
            conn.setRequestProperty("X-Bin-Meta", "false")
            val response = conn.inputStream.bufferedReader().readText()
            JSONObject(response)
        } catch (e: Exception) {
            Log.w(TAG, "Could not fetch PC info: ${e.message}")
            null
        }
    }

    /**
     * Connects to the PC and sends our ADB info so it can launch scrcpy.
     */
    private fun checkInWithPc(host: String, port: Int) {
        val myIp = AdbManager.getWifiIpAddress(this)
        val payload = JSONObject().apply {
            put("app",      "ScreenMirror")
            put("token",    SECRET_TOKEN)
            put("ip",       myIp)
            put("adb_port", AdbManager.ADB_WIFI_PORT)
            put("version",  "1.0")
        }.toString()

        try {
            val socket = Socket()
            socket.connect(InetSocketAddress(host, port), TIMEOUT_MS)
            socket.soTimeout = TIMEOUT_MS

            PrintWriter(socket.getOutputStream(), true).println(payload)
            val response = BufferedReader(InputStreamReader(socket.getInputStream())).readLine()
            val resp = JSONObject(response ?: "{}")
            Log.d(TAG, "PC says: ${resp.optString("status")} — ${resp.optString("message")}")
            socket.close()
        } catch (e: Exception) {
            Log.w(TAG, "Could not reach PC at $host:$port — ${e.message}")
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        scope.cancel()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun createNotificationChannel() {
        val ch = NotificationChannel(CHANNEL_ID, "Screen Mirror", NotificationManager.IMPORTANCE_MIN)
        ch.setShowBadge(false)
        getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
    }

    private fun buildNotification() = Notification.Builder(this, CHANNEL_ID)
        .setContentTitle("Screen Mirror")
        .setContentText("Ready")
        .setSmallIcon(android.R.drawable.ic_menu_share)
        .setOngoing(true)
        .setSilent(true)
        .build()
}
