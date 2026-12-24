package screentranslator

import android.content.Context
import screentranslator.core.Box
import screentranslator.core.Codes
import screentranslator.core.Languages

/** What the app remembers. */
class Prefs(context: Context) {
    private val store = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    var myLanguage: String
        get() = store.getString("my_language", null)?.takeIf { it in Languages.NAMES } ?: "en"
        set(value) = store.edit().putString("my_language", value).apply()

    /** "auto" follows whatever was last read on screen. */
    var replyLanguage: String
        get() = store.getString("reply_language", null)?.takeIf(::known) ?: "auto"
        set(value) = store.edit().putString("reply_language", value).apply()

    var lastSeen: String
        get() = store.getString("last_seen", null)?.takeIf(::known) ?: ""
        set(value) = store.edit().putString("last_seen", value).apply()

    var box: Box?
        get() = numbers("box", 4)?.let { Box(it[0], it[1], it[2], it[3]) }
        set(value) = store.edit()
            .putString("box", value?.run { "$x,$y,$width,$height" }).apply()

    var button: Pair<Int, Int>?
        get() = numbers("button", 2)?.let { it[0] to it[1] }
        set(value) = store.edit().putString("button", value?.run { "$first,$second" }).apply()

    private fun numbers(key: String, count: Int) =
        store.getString(key, null)?.split(",")?.mapNotNull { it.toIntOrNull() }?.takeIf { it.size == count }

    private fun known(code: String) = code in Languages.NAMES || code in Codes.NAMES
}
