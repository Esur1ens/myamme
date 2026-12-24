package screentranslator

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.PixelFormat
import android.graphics.Point
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.Image
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.text.SpannableStringBuilder
import android.text.Spanned
import android.text.style.ForegroundColorSpan
import android.text.style.RelativeSizeSpan
import android.util.Log
import android.view.Display
import android.view.WindowManager
import android.widget.Toast
import java.io.File
import java.util.concurrent.Executors
import screentranslator.app.BuildConfig
import screentranslator.core.Box
import screentranslator.core.Geometry
import screentranslator.core.Languages
import screentranslator.core.Models
import screentranslator.core.Picture
import screentranslator.core.TextReader
import screentranslator.core.Update
import screentranslator.core.Watcher

/** Keeps the button on screen and, while the box is open, reads what is inside it. */
class OverlayService : Service() {
    private val main = Handler(Looper.getMainLooper())
    private val worker = Executors.newSingleThreadExecutor()
    private lateinit var prefs: Prefs
    private lateinit var watcher: Watcher
    private lateinit var button: ButtonOverlay
    private lateinit var box: BoxOverlay
    private lateinit var panel: PanelOverlay
    private var projection: MediaProjection? = null
    private var display: VirtualDisplay? = null
    private var images: ImageReader? = null
    private var newest: Image? = null
    private var screen = Box(0, 0, 1, 1)
    private var busy = false
    private var replying = false

    private val reader: TextReader by lazy { // first used on the worker thread; loading takes a moment
        Models.reader(::unpack) { name, e -> Log.w(TAG, "Alphabet $name unavailable", e) }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        prefs = Prefs(this)
        watcher = Watcher({ reader.read(it) }, ReplyActivity.translator::translate, prefs.myLanguage)
        screen = measureScreen()
        val windows = service<WindowManager>()
        button = ButtonOverlay(this, windows, { screen }, ::toggle, ::reply) { prefs.button = it.x to it.y }
        box = BoxOverlay(this, windows, { screen }, ::moving, ::watch, ::reply, ::closeBox)
        panel = PanelOverlay(this, windows) { screen }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, id: Int): Int {
        if (intent?.action == STOP || projection != null) {
            if (intent?.action == STOP) stopSelf()
            return START_NOT_STICKY
        }
        showNotification()
        val data = intent?.let {
            if (Build.VERSION.SDK_INT >= 33) it.getParcelableExtra(DATA, Intent::class.java)
            else @Suppress("DEPRECATION") it.getParcelableExtra(DATA)
        }
        val granted = data?.let {
            service<MediaProjectionManager>()
                .getMediaProjection(intent.getIntExtra(RESULT, 0), it)
        }
        if (granted == null) {
            stopSelf()
            return START_NOT_STICKY
        }
        projection = granted
        granted.registerCallback(object : MediaProjection.Callback() {
            override fun onStop() {
                if (projection == null) return // we stopped it ourselves
                Toast.makeText(this@OverlayService, "Screen reading was turned off. Open Screen Translator to start again.",
                    Toast.LENGTH_LONG).show()
                stopSelf()
            }
        }, main)
        openDisplay()
        running = this
        button.show(prefs.button ?: defaultButton())
        return START_NOT_STICKY
    }

    private fun defaultButton() = screen.width - dp(64) to screen.height / 3

    private fun showNotification() {
        service<NotificationManager>()
            .createNotificationChannel(NotificationChannel(CHANNEL, "Screen reading", NotificationManager.IMPORTANCE_LOW))
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val stop = PendingIntent.getService(this, 1, Intent(this, OverlayService::class.java).setAction(STOP),
            PendingIntent.FLAG_IMMUTABLE)
        val notification = Notification.Builder(this, CHANNEL)
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .setContentTitle("Screen Translator is on")
            .setContentText("Tap the T button to translate part of the screen")
            .setContentIntent(open)
            .addAction(Notification.Action.Builder(null, "Stop", stop).build())
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        } else {
            startForeground(1, notification)
        }
    }

    // The screen

    @Suppress("DEPRECATION")
    private fun measureScreen(): Box {
        val size = Point()
        service<DisplayManager>().getDisplay(Display.DEFAULT_DISPLAY).getRealSize(size)
        return Box(0, 0, size.x, size.y)
    }

    private fun openDisplay() {
        val density = resources.displayMetrics.densityDpi
        newest?.close()
        newest = null
        val old = images
        val next = ImageReader.newInstance(screen.width, screen.height, PixelFormat.RGBA_8888, 3)
        images = next
        val existing = display
        // The surface is only attached while the box is open, so an idle button costs nothing.
        val surface = if (box.visible) next.surface else null
        if (existing == null) {
            display = projection?.createVirtualDisplay("screen", screen.width, screen.height, density,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, surface, null, main)
        } else {
            existing.resize(screen.width, screen.height, density)
            existing.surface = surface
        }
        old?.close()
    }

    override fun onConfigurationChanged(config: Configuration) {
        super.onConfigurationChanged(config)
        val size = measureScreen()
        if (size == screen || projection == null) return
        screen = size // the phone was turned
        openDisplay()
        // Saved places are where the user put them, so turning back restores them.
        button.show(prefs.button ?: defaultButton())
        if (box.visible) open(prefs.box ?: box.area)
    }

    // The box

    private fun toggle() {
        if (box.visible) closeBox() else {
            watch(prefs.box ?: Box(screen.width / 10, screen.height / 4, screen.width * 8 / 10, screen.height / 6))
        }
    }

    private fun watch(wanted: Box) {
        open(wanted)
        prefs.box = box.area
    }

    private fun open(wanted: Box) {
        moving(wanted)
        box.show(wanted)
        if (replying) return
        panel.show("Reading…", box.surroundings(), box.tabPlace())
        display?.surface = images?.surface
        main.removeCallbacks(look)
        main.postDelayed(look, SETTLE)
    }

    private fun moving(area: Box) {
        main.removeCallbacks(look)
        watcher.reset()
        if (panel.visible) panel.follow(box.surroundings(), box.tabPlace())
    }

    private fun closeBox() {
        main.removeCallbacks(look)
        watcher.reset()
        box.hide()
        panel.hide()
        display?.surface = null
        newest?.close()
        newest = null
    }

    private fun reply() = startActivity(
        Intent(this, ReplyActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))

    /** While the reply window is open, keep the translation off the keyboard. */
    fun replying(open: Boolean) {
        replying = open
        if (!box.visible) return
        if (open) {
            main.removeCallbacks(look)
            watcher.reset()
            panel.hide()
        } else {
            open(box.area)
        }
    }

    fun languageChanged() {
        watcher.myLanguage = prefs.myLanguage
        watcher.reset()
    }

    // Reading

    private val look = object : Runnable {
        override fun run() {
            main.postDelayed(this, EVERY)
            if (busy || !box.visible) return
            // Android only sends a picture when something changed, so keep the newest.
            images?.acquireLatestImage()?.let {
                newest?.close()
                newest = it
            }
            val picture = newest?.let(::cut) ?: return
            val asked = box.area
            busy = true
            worker.execute {
                val update = try {
                    watcher.process(picture)
                } catch (e: Exception) {
                    Log.e(TAG, "Reading failed", e)
                    Update("", "", "", "Something went wrong while reading")
                }
                main.post {
                    busy = false
                    if (update != null && box.visible && !replying && box.area == asked) show(update)
                }
            }
        }
    }

    /** Copy just the box out of the picture of the screen. */
    private fun cut(image: Image): Picture? {
        val (dx, dy) = box.offset()
        val a = box.area.copy(x = box.area.x + dx, y = box.area.y + dy)
        val area = Geometry.clamp(a, Box(0, 0, image.width, image.height), 1, 1)
        val plane = image.planes[0]
        val buffer = plane.buffer
        val row = ByteArray(area.width * plane.pixelStride)
        val pixels = IntArray(area.width * area.height)
        for (y in 0 until area.height) {
            buffer.position((area.y + y) * plane.rowStride + area.x * plane.pixelStride)
            buffer.get(row, 0, minOf(row.size, buffer.remaining()))
            for (x in 0 until area.width) {
                val at = x * plane.pixelStride
                pixels[y * area.width + x] = (row[at].toInt() and 0xff shl 16) or
                    (row[at + 1].toInt() and 0xff shl 8) or (row[at + 2].toInt() and 0xff)
            }
        }
        val picture = Picture(area.width, area.height, pixels)
        fun coverUp(place: Box) = picture.cover(place.copy(x = place.x + dx - area.x, y = place.y + dy - area.y))
        coverUp(button.place)
        coverUp(panel.place)
        coverUp(box.tabPlace())
        return picture
    }

    private fun show(update: Update) {
        if (BuildConfig.DEBUG) Log.i(TAG, "Update: $update")
        val mine = update.source == prefs.myLanguage
        if (update.source.isNotEmpty() && !mine) prefs.lastSeen = update.source
        val nothing = update.original.isEmpty() && update.error.isEmpty()
        val words = if (nothing) "" else update.translated.ifEmpty { update.original }
        val note = when {
            nothing -> "No text here yet"
            update.error.isNotEmpty() -> update.error
            mine || update.source.isEmpty() -> ""
            else -> Languages.name(update.source)
        }
        val text = SpannableStringBuilder(words)
        if (note.isNotEmpty()) {
            if (words.isNotEmpty()) text.append("\n")
            val start = text.length
            text.append(note)
            text.setSpan(RelativeSizeSpan(0.8f), start, text.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
            text.setSpan(ForegroundColorSpan(FAINT), start, text.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        }
        panel.show(text, box.surroundings(), box.tabPlace())
    }

    /** The reading models ship inside the app but have to be loaded from real files. */
    private fun unpack(name: String): File {
        val version = packageManager.getPackageInfo(packageName, 0).lastUpdateTime
        val folder = File(noBackupFilesDir, "models-$version")
        if (!folder.exists()) {
            noBackupFilesDir.listFiles { f -> f.name.startsWith("models-") }?.forEach { it.deleteRecursively() }
            folder.mkdirs()
        }
        val file = File(folder, name)
        if (!file.exists()) {
            val part = File(folder, "$name.part")
            assets.open("models/$name").use { from -> part.outputStream().use { from.copyTo(it) } }
            check(part.renameTo(file)) { "Could not unpack $name" }
        }
        return file
    }

    override fun onDestroy() {
        running = null
        closeBox()
        button.hide()
        display?.release()
        images?.close()
        val ending = projection
        projection = null
        ending?.stop()
        worker.shutdown()
        super.onDestroy()
    }

    companion object {
        const val RESULT = "result"
        const val DATA = "data"
        private const val STOP = "stop"
        private const val CHANNEL = "reading"
        private const val TAG = "ScreenTranslator"
        private const val EVERY = 500L
        private const val SETTLE = 400L // lets the box's old position leave the picture

        /** The live service, if any. Only touched on the main thread. */
        var running: OverlayService? = null
            private set
    }
}
