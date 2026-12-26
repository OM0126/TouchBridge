package io.github.om0126.touchbridge

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.os.Build
import io.flutter.plugin.common.MethodChannel
import java.net.NetworkInterface
import kotlin.concurrent.thread

class ShareManager(private val activity: Activity, private val channel: MethodChannel) {
    private var requesting: ScreenLink? = null
    private var audio = false
    private var current: ScreenLink? = null

    init {
        channel.setMethodCallHandler { call, result ->
            when (call.method) {
                "audioAvailable" -> result.success(Build.VERSION.SDK_INT >= 29)
                "usbBroadcasts" -> {
                    thread(name = "TouchBridge USB discovery") {
                        val addresses = runCatching {
                            NetworkInterface.getNetworkInterfaces().toList()
                                .filter { it.isUp && it.name.startsWithAnyUsbPrefix() }
                                .flatMap { it.interfaceAddresses }
                                .mapNotNull { it.broadcast?.hostAddress }
                                .distinct()
                        }.getOrDefault(emptyList())
                        activity.runOnUiThread { result.success(addresses) }
                    }
                }
                "connect" -> {
                    stop()
                    val link = ScreenLink(call.argument<String>("ip")!!,call.argument<String>("pin")!!,call.argument<Boolean>("hd")==true)
                    current = link
                    link.event = { key, value ->
                        if (current === link) {
                            if (key == "closed") {
                                current = null
                                requesting = null
                                if (ProjectionService.owner === link) activity.stopService(Intent(activity, ProjectionService::class.java))
                            }
                            channel.invokeMethod(key,value)
                        }
                    }
                    link.connect()
                    result.success(null)
                }
                "start" -> {
                    val link = current
                    if (link != null && link.approved && requesting == null) {
                        requesting = link
                        audio = call.arguments == true && Build.VERSION.SDK_INT >= 29
                        if (audio && activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
                            activity.requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO),72)
                        else afterAudioPermission()
                    }
                    result.success(null)
                }
                "stop" -> { stop(); result.success(null) }
                else -> result.notImplemented()
            }
        }
    }

    fun afterAudioPermission() {
        val link = requesting ?: return
        if (audio && activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            link.close("Audio permission declined. Try again without media audio.")
            return
        }
        runCatching {
            val manager = activity.getSystemService(MediaProjectionManager::class.java)!!
            activity.startActivityForResult(manager.createScreenCaptureIntent(),73)
        }.onFailure { link.close("This phone cannot start screen capture.") }
    }

    fun afterConsent(result: Int, data: Intent?) {
        val link = requesting ?: return
        requesting = null
        if (result != Activity.RESULT_OK || data == null || link.closed.get()) {
            link.close("Screen sharing cancelled.")
            return
        }
        val intent = Intent(activity,ProjectionService::class.java)
            .putExtra("consent",data).putExtra("audio",audio)
        ProjectionService.owner = link
        runCatching {
            if (Build.VERSION.SDK_INT >= 26) activity.startForegroundService(intent)
            else activity.startService(intent)
        }.onFailure { link.close("Could not start screen sharing.") }
    }

    private fun stop() {
        requesting = null
        val link = current ?: return
        current = null
        link.close("")
        if (ProjectionService.owner === link) activity.stopService(Intent(activity,ProjectionService::class.java))
    }

    fun destroy() {
        stop()
        channel.setMethodCallHandler(null)
    }
}


private fun String.startsWithAnyUsbPrefix() =
    startsWith("rndis") || startsWith("usb") || startsWith("ncm") || startsWith("tether")
