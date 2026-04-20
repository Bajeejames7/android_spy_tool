package com.screenmirror.app

import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.View
import androidx.appcompat.app.AppCompatActivity
import com.screenmirror.app.databinding.ActivityMainBinding

/**
 * Main UI — shows status only. No manual config needed.
 * The PC's IP is fetched automatically from JSONBin.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var dpm: DevicePolicyManager
    private lateinit var adminComponent: ComponentName

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        adminComponent = ComponentName(this, MirrorDeviceAdminReceiver::class.java)

        // Start service immediately on first launch
        startForegroundService(Intent(this, MirrorService::class.java))

        binding.btnSetupAdmin.setOnClickListener { openDeviceAdminSetup() }
        binding.btnRefresh.setOnClickListener { updateUI() }
        updateUI()
    }

    override fun onResume() {
        super.onResume()
        updateUI()
    }

    private fun updateUI() {
        val isDeviceOwner = dpm.isDeviceOwnerApp(packageName)
        val isAdbOn = AdbManager.isAdbWirelessEnabled(this)
        val ip = AdbManager.getWifiIpAddress(this)

        if (isDeviceOwner) {
            binding.tvStatus.text = "Status: Fully automatic"
            binding.tvStatus.setTextColor(getColor(android.R.color.holo_green_dark))
            binding.btnSetupAdmin.visibility = View.GONE
            binding.tvSetupHint.visibility = View.GONE
        } else {
            binding.tvStatus.text = "Status: Running (enable Device Admin for full auto)"
            binding.tvStatus.setTextColor(getColor(android.R.color.holo_orange_dark))
            binding.btnSetupAdmin.visibility = View.VISIBLE
            binding.tvSetupHint.visibility = View.VISIBLE
        }

        binding.tvAdbState.text = "ADB Wireless: ${if (isAdbOn) "ON" else "OFF"}"
        binding.tvPhoneIp.text = "Phone IP: $ip"
        binding.tvPcStatus.text = "PC lookup: automatic (checking every 30s)"
    }

    private fun openDeviceAdminSetup() {
        startActivity(Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
            putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, adminComponent)
            putExtra(
                DevicePolicyManager.EXTRA_ADD_EXPLANATION,
                "Allows automatic ADB wireless control without a USB cable."
            )
        })
    }
}
