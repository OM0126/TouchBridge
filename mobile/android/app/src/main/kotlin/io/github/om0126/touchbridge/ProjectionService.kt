package io.github.om0126.touchbridge

import android.app.*
import android.content.Intent
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.Point
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.*
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.*
import android.view.Surface
import android.view.WindowManager
import kotlin.concurrent.thread
import kotlin.math.max
import kotlin.math.min

@Suppress("DEPRECATION")
class ProjectionService : Service() {
    companion object { @Volatile var owner: ScreenLink? = null }
    private lateinit var link: ScreenLink
    private val worker = HandlerThread("TouchBridge H264")
    private lateinit var handler: Handler
    private var projection: MediaProjection? = null
    private var display: VirtualDisplay? = null
    private var codec: MediaCodec? = null
    private var surface: Surface? = null
    private var width=0
    private var height=0
    private var sourceWidth=0
    private var sourceHeight=0
    private var header=byteArrayOf()
    private var resync=true
    private var lastSync=0L
    private var bitrate=3_500_000
    private var targetRate=3_500_000
    private var lastRateChange=0L
    @Volatile private var stopping=false

    override fun onBind(intent: Intent?) = null
    override fun onCreate() {
        super.onCreate()
        worker.start()
        handler = Handler(worker.looper)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val session = owner
        val consent = intent?.getParcelableExtra<Intent>("consent")
        if (intent?.action=="stop" || consent==null || session==null || session.closed.get()) {
            stopSelf()
            return START_NOT_STICKY
        }
        link = session
        val manager = getSystemService(NotificationManager::class.java)!!
        if (Build.VERSION.SDK_INT>=26) manager.createNotificationChannel(
            NotificationChannel("screen","Screen sharing",NotificationManager.IMPORTANCE_LOW))
        val stop = PendingIntent.getService(this,1,Intent(this,javaClass).setAction("stop"),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val builder = if(Build.VERSION.SDK_INT>=26) Notification.Builder(this,"screen") else Notification.Builder(this)
        val notification = builder.setSmallIcon(R.drawable.touchbridge)
            .setContentTitle("TouchBridge is sharing your screen")
            .setOngoing(true).addAction(android.R.drawable.ic_media_pause,"Stop sharing",stop).build()
        try {
            if(Build.VERSION.SDK_INT>=29) startForeground(21,notification,ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
            else startForeground(21,notification)
            val capture = getSystemService(MediaProjectionManager::class.java)!!
                .getMediaProjection(Activity.RESULT_OK,consent)!!
            projection = capture
            capture.registerCallback(object: MediaProjection.Callback(){
                override fun onStop(){ stopSelf() }
                override fun onCapturedContentResize(w:Int,h:Int){ configure(w,h) }
            },handler)
            handler.post {
                if(stopping)return@post
                val size=realSize()
                if(display==null) configure(size.x,size.y)
                if (display==null || link.closed.get()) return@post
                link.begin()
                val audio=intent!!.getBooleanExtra("audio",false)
                val started=audio && Build.VERSION.SDK_INT>=29 && startAudio(capture)
                link.emit("active",if(audio && !started)"Audio unavailable. Sharing video only." else "")
            }
        } catch (_:Exception) { fail() }
        return START_NOT_STICKY
    }

    private fun realSize()=Point().also { getSystemService(WindowManager::class.java)!!.defaultDisplay.getRealSize(it) }
    override fun onConfigurationChanged(config:Configuration) {
        super.onConfigurationChanged(config)
        if(Build.VERSION.SDK_INT<34) handler.post { val p=realSize(); configure(p.x,p.y) }
    }

    // Prefer hardware 1080p60. Keep 60 Hz at 720p before falling back to 30 Hz.
    private fun configure(w:Int,h:Int, profile:Int=if(link.hd) 0 else 1) {
        if(stopping || w<=0 || h<=0)return
        if (display != null && w==sourceWidth && h==sourceHeight) return
        val full=profile==0
        val scale=min(1.0,min((if(full)1920.0 else 1280.0)/max(w,h),
            (if(full)1080.0 else 720.0)/min(w,h)))
        try {
            display?.surface=null
            releaseEncoder()
            val encoder=MediaCodec.createEncoderByType(MediaFormat.MIMETYPE_VIDEO_AVC)
            codec=encoder
            val caps=runCatching { encoder.codecInfo
                .getCapabilitiesForType(MediaFormat.MIMETYPE_VIDEO_AVC).videoCapabilities }.getOrNull()
            // 1080 is divisible by eight, not sixteen. Respect each encoder's alignment.
            val ax=if(profile==2)16 else max(2,caps?.widthAlignment ?: 16)
            val ay=if(profile==2)16 else max(2,caps?.heightAlignment ?: 16)
            val x=max(64,((w*scale).toInt()/ax)*ax)
            val y=max(64,((h*scale).toInt()/ay)*ay)
            val fast=profile<2 && Build.VERSION.SDK_INT>=29 && encoder.codecInfo.isHardwareAccelerated &&
                runCatching { caps?.areSizeAndRateSupported(x,y,60.0)==true }.getOrDefault(false)
            if (profile<2 && !fast) {
                configure(w,h,profile+1)
                return
            }
            width=x; height=y; header=byteArrayOf(); resync=true
            val fps=if(fast)60 else 30
            targetRate=if(full)10_000_000 else if(fast)5_000_000 else 3_500_000
            bitrate=targetRate
            lastRateChange=SystemClock.elapsedRealtime()
            val format=MediaFormat.createVideoFormat(MediaFormat.MIMETYPE_VIDEO_AVC,x,y).apply {
                setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface)
                setInteger(MediaFormat.KEY_BIT_RATE,bitrate)
                setInteger(MediaFormat.KEY_FRAME_RATE,fps)
                setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1)
                setInteger(MediaFormat.KEY_PRIORITY,0)
                if(Build.VERSION.SDK_INT>=29) {
                    setFloat(MediaFormat.KEY_MAX_FPS_TO_ENCODER,fps.toFloat())
                    setInteger(MediaFormat.KEY_MAX_B_FRAMES,0)
                }
            }
            encoder.setCallback(callback,handler)
            try {
                // Give static screens another chance to resync after a stalled write.
                if (fast) format.setLong(MediaFormat.KEY_REPEAT_PREVIOUS_FRAME_AFTER,250000L)
                encoder.configure(format,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE)
                surface=encoder.createInputSurface()
                encoder.start()
            } catch (failure: Exception) {
                if (profile==2) throw failure
                width=0
                configure(w,h,profile+1)
                return
            }
            sourceWidth=w; sourceHeight=h
            val dpi=resources.displayMetrics.densityDpi
            if(display==null) {
                display=requireNotNull(projection!!.createVirtualDisplay("TouchBridge",x,y,dpi,
                    DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,surface,null,handler))
            } else {
                display!!.resize(x,y,dpi)
                display!!.surface=surface
            }
        } catch (_:Exception) { fail() }
    }

    private val callback=object:MediaCodec.Callback(){
        override fun onInputBufferAvailable(c:MediaCodec,i:Int) {}
        override fun onError(c:MediaCodec,error:MediaCodec.CodecException){if(c===codec)fail()}
        override fun onOutputFormatChanged(c:MediaCodec,f:MediaFormat) {
            if(c!==codec)return
            header=byteArrayOf()
            for(key in listOf("csd-0","csd-1")) {
                val b=f.getByteBuffer(key)?.duplicate()?:continue
                header+=ByteArray(b.remaining()).also { b.get(it) }
            }
        }
        override fun onOutputBufferAvailable(c:MediaCodec,i:Int,info:MediaCodec.BufferInfo) {
            if(c!==codec)return
            try {
                if(stopping || info.size==0 || info.flags and MediaCodec.BUFFER_FLAG_CODEC_CONFIG!=0)return
                val key=info.flags and MediaCodec.BUFFER_FLAG_KEY_FRAME!=0
                // Avoid copying a discarded frame while the receiver catches up.
                if (!link.hasRoom()) {
                    resync = true
                } else if (!resync || key) {
                    val buf=c.getOutputBuffer(i)?:return
                    val prefix=if(key)header.size else 0
                    val data=ByteArray(prefix+info.size)
                    if(key)header.copyInto(data)
                    buf.get(data,prefix,info.size)
                    resync=!link.video(key,data)
                }
                val now=SystemClock.elapsedRealtime()
                // Lower the bitrate on congestion. Recover gradually once acknowledgments catch up.
                val next=when {
                    resync && now-lastRateChange>=400 -> max(1_000_000,bitrate*3/4)
                    !resync && now-lastRateChange>=4000 -> min(targetRate,bitrate+250_000)
                    else -> bitrate
                }
                if(next!=bitrate){
                    lastRateChange=now
                    runCatching { c.setParameters(Bundle().apply { putInt(MediaCodec.PARAMETER_KEY_VIDEO_BITRATE,next) }) }
                        .onSuccess { bitrate=next }
                }
                if(resync && link.hasRoom() && now-lastSync>=60){
                    lastSync=now
                    runCatching { c.setParameters(Bundle().apply { putInt(MediaCodec.PARAMETER_KEY_REQUEST_SYNC_FRAME,0) }) }
                }
            }catch(_:Exception){fail()}
            finally { runCatching { c.releaseOutputBuffer(i,false) } }
        }
    }

    @android.annotation.TargetApi(29)
    @android.annotation.SuppressLint("MissingPermission")
    private fun startAudio(capture:MediaProjection):Boolean {
        return runCatching {
            val config=AudioPlaybackCaptureConfiguration.Builder(capture)
                .addMatchingUsage(AudioAttributes.USAGE_MEDIA)
                .addMatchingUsage(AudioAttributes.USAGE_GAME).build()
            val format=AudioFormat.Builder().setSampleRate(48000)
                .setChannelMask(AudioFormat.CHANNEL_IN_MONO).setEncoding(AudioFormat.ENCODING_PCM_16BIT).build()
            val record=AudioRecord.Builder().setAudioFormat(format)
                .setAudioPlaybackCaptureConfig(config).setBufferSizeInBytes(19200).build()
            try { record.startRecording() } catch(e:Exception){record.release();throw e}
            thread(name="TouchBridge playback") {
                try {
                    val buf=ByteArray(1920)
                    while(!stopping && !link.closed.get()){
                        val size=record.read(buf,0,buf.size)
                        if(size<=0)break
                        link.audio(buf.copyOf(size))
                    }
                }catch(_:Exception){ /* Video can continue alone. */ }
                finally {runCatching { record.stop() };record.release()}
            }
            true
        }.getOrDefault(false)
    }

    private fun fail(){
        link.close("Capture unavailable. Try sharing your full screen.")
        stopSelf()
    }
    private fun releaseEncoder(){
        val old=codec
        codec=null
        runCatching{old?.stop()}
        old?.release()
        surface?.release()
        surface=null
    }
    override fun onDestroy(){
        stopping=true
        if(::link.isInitialized){
            if(owner===link)owner=null
            link.close("Sharing stopped.")
        }
        handler.post {
            display?.release()
            releaseEncoder()
            projection?.stop()
            worker.quitSafely()
        }
        stopForeground(STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }
}
