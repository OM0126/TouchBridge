package io.github.om0126.touchbridge

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothClass
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothSocket
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.IOException
import java.util.UUID
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.Semaphore
import kotlin.concurrent.thread

@SuppressLint("MissingPermission")
class MainActivity : FlutterActivity() {
    private val service = UUID.fromString("9287f5f4-5be3-4cca-bc6c-e71231888720")
    private val adapter get() = getSystemService(BluetoothManager::class.java)?.adapter
    private val main = Handler(Looper.getMainLooper())
    private lateinit var channel: MethodChannel
    private lateinit var sharing: ShareManager
    private var pending: MethodChannel.Result? = null
    private var pairing: BluetoothDevice? = null
    private var socket: BluetoothSocket? = null
    private data class Send(val text: String, val result: MethodChannel.Result?)
    private var queue: ArrayBlockingQueue<Send>? = null
    private var scanning = false
    private var generation = 0
    private val permissions get() = if (Build.VERSION.SDK_INT >= 31)
        arrayOf(Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_SCAN)
    else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)

    private fun granted() = permissions.all { checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }
    private fun emit(event: String, value: Any? = null) = channel.invokeMethod(event, value)

    private fun report(device: BluetoothDevice) {
        val type = device.bluetoothClass?.majorDeviceClass
        if (type != null && type != BluetoothClass.Device.Major.COMPUTER &&
            type != BluetoothClass.Device.Major.UNCATEGORIZED) return
        val name = device.name?.trim()?.takeIf { it.isNotEmpty() } ?: return
        emit("device", mapOf("name" to name, "id" to device.address,
            "paired" to (device.bondState == BluetoothDevice.BOND_BONDED)))
    }

    private val events = object : BroadcastReceiver() {
        @Suppress("DEPRECATION")
        override fun onReceive(context: Context, intent: Intent) {
            if (!granted()) return
            val device = intent.getParcelableExtra<BluetoothDevice>(BluetoothDevice.EXTRA_DEVICE)
            when (intent.action) {
                BluetoothDevice.ACTION_FOUND, BluetoothDevice.ACTION_NAME_CHANGED ->
                    if (scanning && device != null) report(device)
                BluetoothAdapter.ACTION_DISCOVERY_FINISHED -> if (scanning) {
                    scanning = false
                    emit("finished")
                }
                BluetoothAdapter.ACTION_STATE_CHANGED -> if (adapter?.isEnabled != true) {
                    disconnect()
                    emit("off")
                }
                BluetoothDevice.ACTION_BOND_STATE_CHANGED -> if (device != null && device == pairing) {
                    when (device.bondState) {
                        BluetoothDevice.BOND_BONDED -> {
                            pairing = null
                            val current = generation
                            main.postDelayed({ if (generation == current) open(device) }, 500)
                        }
                        BluetoothDevice.BOND_NONE -> fail()
                    }
                }
            }
        }
    }

    private fun refreshRate(active: Boolean) {
        if (Build.VERSION.SDK_INT < 30) return
        val panel = display ?: return
        val mode = panel.mode
        val peak = panel.supportedModes.filter {
            it.physicalWidth == mode.physicalWidth && it.physicalHeight == mode.physicalHeight &&
                it.refreshRate <= 120.5f
        }.maxOfOrNull { it.refreshRate } ?: 0f
        window.attributes = window.attributes.apply {
            preferredRefreshRate = if(active) peak else 0f
        }
    }

    override fun configureFlutterEngine(engine: FlutterEngine) {
        super.configureFlutterEngine(engine)
        channel = MethodChannel(engine.dartExecutor.binaryMessenger, "touchbridge/bluetooth")
        val messenger = engine.dartExecutor.binaryMessenger
        sharing = ShareManager(this, MethodChannel(messenger, "touchbridge/share"))
        val updates = UpdateInstaller(this)
        MethodChannel(messenger, "touchbridge/updates").setMethodCallHandler { call, result ->
            if (call.method == "install") updates.install(call.argument<String>("tag").orEmpty(),
                call.argument<String>("digest").orEmpty(), result)
            else result.notImplemented()
        }
        val filter = IntentFilter().apply {
            addAction(BluetoothDevice.ACTION_FOUND)
            addAction(BluetoothDevice.ACTION_NAME_CHANGED)
            addAction(BluetoothAdapter.ACTION_DISCOVERY_FINISHED)
            addAction(BluetoothAdapter.ACTION_STATE_CHANGED)
            addAction(BluetoothDevice.ACTION_BOND_STATE_CHANGED)
        }
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(events, filter, RECEIVER_EXPORTED)
        else registerReceiver(events, filter)
        channel.setMethodCallHandler { call, result ->
            try {
                when (call.method) {
                    "refresh" -> { refreshRate(call.arguments == true); result.success(null) }
                    "scan" -> {
                        if (!granted()) {
                            if (pending != null) result.success("denied")
                            else {
                                pending = result
                                requestPermissions(permissions, 71)
                            }
                        } else result.success(scan())
                    }
                    "permissions" -> {
                        startActivity(Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            android.net.Uri.parse("package:$packageName")))
                        result.success(null)
                    }
                    "settings" -> {
                        startActivity(Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS))
                        result.success(null)
                    }
                    "connect" -> {
                        disconnect()
                        val device = requireNotNull(adapter).getRemoteDevice(call.arguments as String)
                        if (adapter?.isDiscovering == true) adapter?.cancelDiscovery()
                        val current = generation
                        if (device.bondState == BluetoothDevice.BOND_BONDED) open(device)
                        else {
                            pairing = device
                            if (device.bondState != BluetoothDevice.BOND_BONDING && !device.createBond()) fail()
                            main.postDelayed({ if (generation == current && pairing != null) fail() }, 45000)
                        }
                        result.success(null)
                    }
                    "write" -> {
                        val data = call.arguments as String
                        if (queue?.offer(Send(data, result)) != true) {
                            result.error("closed", "Bluetooth queue unavailable", null)
                            fail()
                        }
                    }
                    "close" -> { disconnect(); result.success(null) }
                    else -> result.notImplemented()
                }
            } catch (_: Exception) {
                disconnect()
                result.error("bluetooth", "Bluetooth unavailable", null)
            }
        }
    }

    private fun scan(): String {
        if (socket != null || pairing != null) return "idle"
        val bt = adapter ?: return "missing"
        if (!bt.isEnabled) return "off"
        bt.bondedDevices.forEach { report(it) }
        scanning = bt.isDiscovering || bt.startDiscovery()
        return if (scanning) "scanning" else "idle"
    }

    override fun onRequestPermissionsResult(code: Int, permissions: Array<out String>, results: IntArray) {
        super.onRequestPermissionsResult(code, permissions, results)
        if (code == 72) sharing.afterAudioPermission()
        if (code == 71) {
            pending?.success(if (granted()) runCatching { scan() }.getOrDefault("off") else "denied")
            pending = null
        }
    }

    private fun open(device: BluetoothDevice) {
        val current = generation
        val link = try { device.createRfcommSocketToServiceRecord(service) }
                   catch (_: Exception) { fail(); return }
        socket = link
        val outgoing = ArrayBlockingQueue<Send>(8)
        queue = outgoing
        thread(name = "TouchBridge read") {
            try {
                link.connect()
                main.post { if (generation == current) emit("connected") }
                thread(name = "TouchBridge write") {
                    try {
                        val output = link.outputStream
                        while (true) {
                            val frame = outgoing.take()
                            if (frame.result == null) break
                            try {
                                output.write((frame.text + "\n").toByteArray(Charsets.US_ASCII))
                                main.post { frame.result.success(null) }
                            } catch (e: IOException) {
                                main.post { frame.result.error("closed", "Bluetooth link lost", null) }
                                throw e
                            }
                        }
                    } catch (_: IOException) {
                        main.post { if (generation == current) fail() }
                    }
                }
                val pendingFrames = Semaphore(8)
                val input = link.inputStream.buffered()
                val line = StringBuilder()
                while (true) {
                    val b = input.read()
                    if (b !in 0..127 || line.length > 2048) break
                    if (b == 10) {
                        val data = line.toString()
                        line.clear()
                        if (!pendingFrames.tryAcquire()) break
                        main.post {
                            try {
                                if (generation == current) emit("frame", data)
                            } finally { pendingFrames.release() }
                        }
                    } else line.append(b.toChar())
                }
            } catch (_: IOException) {
                // The same cleanup handles peer disconnects and cancelled connects.
            } finally {
                main.post { if (generation == current) fail() }
            }
        }
    }

    private fun fail() {
        disconnect()
        emit("closed")
    }

    private fun disconnect() {
        generation++
        pairing = null
        if (scanning && granted()) runCatching { adapter?.cancelDiscovery() }
        scanning = false
        queue?.apply {
            while (true) {
                val frame = poll() ?: break
                frame.result?.error("closed", "Bluetooth disconnected", null)
            }
            offer(Send("", null))
        }
        queue = null
        runCatching { socket?.close() }
        socket = null
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 73) sharing.afterConsent(resultCode, data)
    }

    override fun onDestroy() {
        if (::sharing.isInitialized) sharing.destroy()
        disconnect()
        unregisterReceiver(events)
        channel.setMethodCallHandler(null)
        super.onDestroy()
    }
}
