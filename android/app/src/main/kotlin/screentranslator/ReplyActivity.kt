package screentranslator

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import java.util.concurrent.Executors
import screentranslator.core.Codes
import screentranslator.core.Languages
import screentranslator.core.TranslateException
import screentranslator.core.Translator

/** Type in your language, see the translation, copy it. */
class ReplyActivity : Activity() {
    private val main = Handler(Looper.getMainLooper())
    private val worker = Executors.newSingleThreadExecutor()
    private lateinit var prefs: Prefs
    private lateinit var input: EditText
    private lateinit var preview: TextView
    private lateinit var copy: Button
    private var ticket = 0
    private var result = ""
    private val request = Runnable(::translate)

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        prefs = Prefs(this)
        input = EditText(this).apply {
            hint = "Type your reply…"
            textSize = 17f
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE or
                InputType.TYPE_TEXT_FLAG_CAP_SENTENCES or InputType.TYPE_TEXT_FLAG_AUTO_CORRECT
            maxLines = 4
            setTextColor(LIGHT)
            setHintTextColor(FAINT)
            addTextChangedListener(object : TextWatcher {
                override fun afterTextChanged(s: Editable?) = edited()
                override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
                override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            })
        }
        preview = TextView(this).apply {
            textSize = 17f
            setTextColor(LIGHT)
            setTextIsSelectable(true)
            setPadding(dp(4), dp(8), dp(4), dp(8))
        }
        copy = Button(this).apply {
            text = "Copy"
            isAllCaps = false
            textSize = 16f
            setTextColor(0xffffffff.toInt())
            setOnClickListener { copyResult() }
        }
        val same = "Same as screen" + if (prefs.lastSeen.isEmpty()) "" else " (${Languages.name(prefs.lastSeen)})"
        val language = Spinner(this).apply {
            contentDescription = "Reply language"
            minimumHeight = dp(48)
            choices(listOf("auto" to same) + Codes.NAMES.toList() + Languages.NAMES.toList(), prefs.replyLanguage) {
                prefs.replyLanguage = it
                edited()
            }
        }
        val bottom = LinearLayout(this).apply {
            gravity = Gravity.CENTER_VERTICAL
            addView(language, LinearLayout.LayoutParams(0, -2, 1f))
            addView(copy, LinearLayout.LayoutParams(dp(96), dp(48)))
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = rounded(CARD, dp(14))
            setPadding(dp(16), dp(12), dp(16), dp(12))
            addView(input, LinearLayout.LayoutParams(-1, -2))
            addView(ScrollView(context).apply { addView(preview) }, LinearLayout.LayoutParams(-1, 0, 1f).apply {
                height = dp(96)
                weight = 0f
            })
            addView(bottom)
        })
        // Sit at the top so the keyboard never covers it.
        window.setGravity(Gravity.TOP)
        window.setLayout((resources.displayMetrics.widthPixels * 0.94).toInt(), WindowManager.LayoutParams.WRAP_CONTENT)
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE)
        input.requestFocus()
        edited()
    }

    private fun target() = if (prefs.replyLanguage == "auto") prefs.lastSeen else prefs.replyLanguage

    private fun edited() {
        ticket++ // anything still on its way is now out of date
        main.removeCallbacks(request)
        show("", false)
        when {
            input.text.isBlank() -> Unit
            target().isEmpty() -> show("Choose a language below.", false)
            else -> {
                show("Translating…", false)
                main.postDelayed(request, 350)
            }
        }
    }

    private fun show(words: String, ready: Boolean) {
        result = if (ready) words else ""
        preview.text = words
        copy.isEnabled = ready
        copy.background = rounded(if (ready) ACCENT else 0xff454a58.toInt(), dp(8))
    }

    private fun translate() {
        val asked = ticket
        val text = input.text.toString()
        val language = target()
        worker.execute {
            val (words, ready) = try {
                (if (language in Codes.NAMES) Codes.encode(language, text)
                else translator.translate(text, language).text) to true
            } catch (e: TranslateException) {
                "${e.message}. Edit your text to try again." to false
            } catch (e: Codes.CodeException) {
                "${e.message}" to false
            }
            main.post { if (asked == ticket && !isDestroyed) show(words, ready) }
        }
    }

    private fun copyResult() {
        if (result.isEmpty()) return
        service<ClipboardManager>().setPrimaryClip(ClipData.newPlainText("Reply", result))
        // Newer Android shows its own "copied" message.
        if (Build.VERSION.SDK_INT < 33) Toast.makeText(this, "Copied. Paste it into your chat.", Toast.LENGTH_SHORT).show()
        finish()
    }

    override fun onStart() {
        super.onStart()
        OverlayService.running?.replying(true)
    }

    override fun onStop() {
        OverlayService.running?.replying(false)
        super.onStop()
    }

    override fun onDestroy() {
        main.removeCallbacks(request)
        worker.shutdownNow()
        super.onDestroy()
    }

    companion object {
        val translator = Translator()
    }
}
