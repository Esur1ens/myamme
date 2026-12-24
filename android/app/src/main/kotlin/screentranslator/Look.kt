package screentranslator

import android.content.Context
import android.graphics.drawable.GradientDrawable
import android.view.View
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Spinner

const val ACCENT = 0xff2f6fdb.toInt()
const val CARD = 0xff1d1f26.toInt()
const val LIGHT = 0xfff2f3f5.toInt()
const val FAINT = 0xffb4bac7.toInt()

fun Context.dp(value: Int) = (value * resources.displayMetrics.density).toInt()

/** Every phone has these services, so a missing one is a bug worth crashing on. */
inline fun <reified T : Any> Context.service(): T = checkNotNull(getSystemService(T::class.java))

fun rounded(color: Int, radius: Int) = GradientDrawable().apply {
    setColor(color)
    cornerRadius = radius.toFloat()
}

/** Fill a drop-down with (code, name) choices. [onPick] runs only for a real change. */
fun Spinner.choices(items: List<Pair<String, String>>, selected: String, onPick: (String) -> Unit) {
    adapter = ArrayAdapter(context, android.R.layout.simple_spinner_dropdown_item, items.map { it.second })
    var current = items.indexOfFirst { it.first == selected }.coerceAtLeast(0)
    setSelection(current)
    onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
        override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
            if (position != current) {
                current = position
                onPick(items[position].first)
            }
        }

        override fun onNothingSelected(parent: AdapterView<*>?) = Unit
    }
}
