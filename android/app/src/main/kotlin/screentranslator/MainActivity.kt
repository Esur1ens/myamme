package screentranslator

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionConfig
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import screentranslator.core.Languages

/** Setup: pick a language, allow the app to appear on top, start. */
class MainActivity : Activity() {
    private lateinit var action: Button
    private lateinit var status: TextView

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val prefs = Prefs(this)
        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(24), dp(24), dp(24))
        }
        fun text(words: String, size: Float, gap: Int = 8) = TextView(this).apply {
            text = words
            textSize = size
            setTextColor(if (size > 15) LIGHT else FAINT)
            setPadding(0, dp(gap), 0, dp(4))
            column.addView(this)
        }
        text("Screen Translator", 28f)
        val label = text("Which language do you read?", 17f, 20)
        val language = Spinner(this).apply {
            id = View.generateViewId()
            minimumHeight = dp(48)
            choices(Languages.NAMES.toList(), prefs.myLanguage) {
                prefs.myLanguage = it
                OverlayService.running?.languageChanged()
            }
        }
        label.labelFor = language.id
        column.addView(language)
        action = Button(this).apply {
            textSize = 17f
            isAllCaps = false
            setTextColor(0xffffffff.toInt())
            background = rounded(ACCENT, dp(10))
            setOnClickListener { pressed() }
        }
        column.addView(action, LinearLayout.LayoutParams(-1, dp(56)).apply { topMargin = dp(24) })
        status = text("", 15f)
        text("How to use it", 17f, 24)
        text("•  Tap the blue T button to show or hide the box.\n" +
            "•  Drag the box's tab to move it, or its edges and corners to resize it.\n" +
            "•  Hold the T button, or tap Reply on the box, to write back. Copy the result and paste it into your chat.\n" +
            "•  Morse, binary, hexadecimal and Base64 are decoded for you, and you can reply in them.", 15f)
        text("Privacy", 17f, 16)
        text("Pictures of your screen never leave this phone. The text that was read, and replies you type, " +
            "go to Google Translate. Replies in a code stay on this phone.", 15f)
        setContentView(ScrollView(this).apply {
            setBackgroundColor(0xff14161b.toInt())
            addView(column)
            if (Build.VERSION.SDK_INT >= 30) setOnApplyWindowInsetsListener { view, insets ->
                val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
                insets
            }
        })
        action.gravity = Gravity.CENTER
    }

    override fun onResume() {
        super.onResume()
        refresh()
    }

    private fun refresh() {
        val running = OverlayService.running != null
        action.text = when {
            running -> "Stop"
            !Settings.canDrawOverlays(this) -> "Allow it to appear on top"
            else -> "Start"
        }
        status.text = when {
            running -> "It's on. Open any app and tap the T button."
            !Settings.canDrawOverlays(this) ->
                "Find Screen Translator in the list, turn it on, then come back here."
            else -> "Android will ask to share your screen. Choose the entire screen, not a single app."
        }
    }

    private fun pressed() {
        when {
            OverlayService.running != null -> {
                stopService(Intent(this, OverlayService::class.java))
                action.postDelayed(::refresh, 300)
            }
            !Settings.canDrawOverlays(this) -> startActivity(
                Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            Build.VERSION.SDK_INT >= 33 &&
                checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED ->
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
            else -> askForScreen()
        }
    }

    // Notifications are only for the Stop button, so carry on whatever the answer.
    override fun onRequestPermissionsResult(code: Int, names: Array<out String>, results: IntArray) = askForScreen()

    private fun askForScreen() {
        val manager = service<MediaProjectionManager>()
        @Suppress("DEPRECATION")
        startActivityForResult(
            if (Build.VERSION.SDK_INT >= 34) {
                manager.createScreenCaptureIntent(MediaProjectionConfig.createConfigForDefaultDisplay())
            } else {
                manager.createScreenCaptureIntent()
            }, 2)
    }

    @Deprecated("Simplest way without extra libraries")
    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        if (request != 2) return
        if (result != RESULT_OK || data == null) {
            Toast.makeText(this, "It can't translate without seeing the screen", Toast.LENGTH_LONG).show()
            return
        }
        startForegroundService(Intent(this, OverlayService::class.java)
            .putExtra(OverlayService.RESULT, result).putExtra(OverlayService.DATA, data))
        action.postDelayed(::refresh, 500)
    }
}
