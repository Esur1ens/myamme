package screentranslator

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.util.Log
import android.view.Gravity
import android.widget.TextView

/** Shows whatever text the emulator test asks for, and reports taps. */
class SampleActivity : Activity() {
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        show(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        show(intent)
    }

    private fun show(intent: Intent) = setContentView(TextView(this).apply {
        text = intent.getStringExtra("text")?.replace("|", "\n")
        textSize = 20f
        gravity = Gravity.CENTER
        setTextColor(LIGHT)
        setBackgroundColor(0xff3b4a3f.toInt())
        setOnClickListener { Log.i("ScreenTranslator", "Sample tapped") }
    })
}
