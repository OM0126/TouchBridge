package io.github.om0126.touchbridge

import android.os.Handler
import android.os.Looper
import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.Socket
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import java.util.Locale
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLSocket
import javax.net.ssl.X509TrustManager
import kotlin.concurrent.thread

/** A single pinned TLS socket. Never block the encoder or Flutter on network writes. */
class ScreenLink(private val ip: String, private val pin: String, val hd: Boolean) {
    val closed = AtomicBoolean()
    @Volatile var approved = false
    @Volatile private var socket: Socket? = null
    private val main = Handler(Looper.getMainLooper())
    private val frames = ArrayBlockingQueue<Pair<Char, ByteArray>>(6)
    private val inFlight = AtomicInteger()
    private val streaming = AtomicBoolean()
    lateinit var event: (String,String) -> Unit

    fun emit(key:String, value:String = "") {
        main.post { event(key,value) }
    }

    fun connect() {
        thread(name="TouchBridge secure screen") {
            try {
                val address = InetAddress.getByName(ip)
                check(address.isSiteLocalAddress || address.isLinkLocalAddress)
                val fingerprint = pin.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
                val trust = object: X509TrustManager {
                    override fun getAcceptedIssuers() = emptyArray<X509Certificate>()
                    override fun checkClientTrusted(chain:Array<X509Certificate>, auth:String) {
                        throw CertificateException()
                    }
                    override fun checkServerTrusted(chain:Array<X509Certificate>, auth:String) {
                        val hash = MessageDigest.getInstance("SHA-256").digest(chain.first().encoded)
                        if (!MessageDigest.isEqual(fingerprint,hash)) throw CertificateException()
                    }
                }
                val context = SSLContext.getInstance("TLS")
                context.init(null, arrayOf(trust),null)
                val raw = Socket()
                socket = raw
                if (closed.get()) { raw.close(); return@thread }
                raw.connect(InetSocketAddress(address,39634),5000)
                raw.tcpNoDelay = true
                raw.soTimeout = 8000
                val tls = context.socketFactory.createSocket(raw,ip,39634,true) as SSLSocket
                tls.startHandshake()
                val input = DataInputStream(tls.inputStream)
                val output = DataOutputStream(tls.outputStream.buffered(16384))
                val nonce = ByteArray(16).also { SecureRandom().nextBytes(it) }
                output.write("TB03".toByteArray()+nonce)
                output.flush()
                val reply = ByteArray(16).also { input.readFully(it) }
                val hash = MessageDigest.getInstance("SHA-256").digest(fingerprint+nonce+reply)
                val code = hash.take(3).fold(0) { n,b -> n*256+(b.toInt() and 255) } % 1000000
                emit("code",String.format(Locale.US,"%06d",code))
                tls.soTimeout = 55000
                check(input.readUnsignedByte() == 'Y'.code)
                approved = true
                emit("approved")
                tls.soTimeout = 100000
                thread(name="TouchBridge screen writer") {
                    try {
                        var lastProbe = 0L
                        while (!closed.get()) {
                            val packet = frames.poll(1,TimeUnit.SECONDS)
                            if (packet==null && !streaming.get()) continue
                            val (type,data) = packet ?: ('P' to byteArrayOf())
                            val now = android.os.SystemClock.elapsedRealtime()
                            if (type == 'A' && now-lastProbe >= 1000) {
                                output.writeByte('P'.code)
                                output.writeInt(0)
                                lastProbe = now
                            } else if (type != 'A') lastProbe = now
                            output.writeByte(type.code)
                            output.writeInt(data.size)
                            output.write(data)
                            output.flush()
                        }
                    } catch (_:Exception) { close("Screen connection ended.") }
                }
                while (!closed.get()) {
                    when(input.read()) {
                        'V'.code -> check(inFlight.decrementAndGet()>=0)
                        'P'.code -> Unit
                        else -> break
                    }
                    tls.soTimeout = 6500
                }
            } catch (_: Exception) {
                // Cancellation and the PC closing its window both end this session.
            } finally {
                close(if (streaming.get()) "Screen connection ended." else "Could not connect. Check your computer and try again.")
            }
        }
    }

    fun begin() {
        streaming.set(true)
        socket?.soTimeout = 6500
    }

    fun hasRoom() = inFlight.get()<3 && frames.remainingCapacity()>0

    fun video(key:Boolean, bytes:ByteArray):Boolean {
        if (closed.get() || inFlight.get() >= 3 || bytes.size !in 1..(if (hd) 3*1024*1024 else 1024*1024)) return false
        inFlight.incrementAndGet()
        if (frames.offer((if(key)'K' else 'V') to bytes)) return true
        inFlight.decrementAndGet()
        return false
    }

    fun audio(bytes:ByteArray) {
        if (!closed.get() && frames.size<3) frames.offer('A' to bytes)
    }

    fun close(reason:String) {
        if (!closed.compareAndSet(false,true)) return
        frames.clear()
        runCatching { socket?.close() }
        emit("closed",reason)
    }
}
