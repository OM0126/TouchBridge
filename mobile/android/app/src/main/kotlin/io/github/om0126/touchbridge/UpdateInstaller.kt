package io.github.om0126.touchbridge

import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.core.content.FileProvider
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.net.URL
import java.security.MessageDigest
import javax.net.ssl.HttpsURLConnection
import kotlin.concurrent.thread

class UpdateInstaller(private val activity: Activity) {
    private var running = false

    fun install(tag: String, digest: String, result: MethodChannel.Result) {
        val pm = activity.packageManager
        if (running || !Regex("""(preview-|v)\d{1,5}\.\d{1,5}\.\d{1,5}""").matches(tag)
            || !Regex("[0-9a-f]{64}").matches(digest)) {
            result.error("invalid", null, null)
            return
        }
        if (Build.VERSION.SDK_INT >= 26 && !pm.canRequestPackageInstalls()) {
            runCatching { activity.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:${activity.packageName}"))) }
            result.error("permission", null, null)
            return
        }
        running = true
        thread(name = "TouchBridge update") {
            val file = runCatching { download(tag, digest, pm) }.getOrNull()
            activity.runOnUiThread {
                running = false
                val opened = runCatching {
                    check(!activity.isDestroyed && file != null)
                    val uri = FileProvider.getUriForFile(activity, "${activity.packageName}.updates", file)
                    activity.startActivity(Intent(Intent.ACTION_VIEW)
                        .setDataAndType(uri, "application/vnd.android.package-archive")
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
                }
                if (opened.isSuccess) result.success(null) else result.error("install", null, null)
            }
        }
    }

    @Suppress("DEPRECATION")
    private fun download(tag: String, digest: String, pm: PackageManager): File {
        val url = URL("https://github.com/OM0126/TouchBridge/releases/download/$tag/touchbridge-android-debug.apk")
        val conn = url.openConnection() as HttpsURLConnection
        conn.connectTimeout = 10000
        conn.readTimeout = 25000
        val dir = File(activity.cacheDir, "updates").apply { mkdirs() }
        val part = File(activity.cacheDir, "update-part.apk")
        try {
            check(conn.responseCode == 200 && conn.url.protocol == "https")
            val hash = MessageDigest.getInstance("SHA-256")
            conn.inputStream.use { input ->
                part.outputStream().use { output ->
                    val buf = ByteArray(65536)
                    var total = 0L
                    while (true) {
                        val n = input.read(buf)
                        if (n < 0) break
                        total += n
                        check(total <= 250_000_000)
                        hash.update(buf, 0, n)
                        output.write(buf, 0, n)
                    }
                }
            }
            check(hash.digest().joinToString("") { "%02x".format(it) } == digest)
            val current = pm.getPackageInfo(activity.packageName, PackageManager.GET_SIGNATURES)
            val next = requireNotNull(pm.getPackageArchiveInfo(part.absolutePath, PackageManager.GET_SIGNATURES))
            check(next.packageName == current.packageName && next.versionCode > current.versionCode)
            check(!next.signatures.isNullOrEmpty() && next.signatures.contentEquals(current.signatures))
            val target = File(dir, "TouchBridge.apk")
            check(part.renameTo(target))
            return target
        } finally {
            conn.disconnect()
            part.delete()
        }
    }
}
