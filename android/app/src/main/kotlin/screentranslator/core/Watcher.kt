package screentranslator.core

data class Update(val original: String, val translated: String, val source: String, val error: String = "")

/** Decides what to do with each new picture of the watched area. */
class Watcher(
    private val read: (Picture) -> String,
    private val translate: (String, String) -> Translation,
    @Volatile var myLanguage: String,
    private val clock: () -> Long = { System.nanoTime() / 1_000_000 },
) {
    @Volatile private var generation = 0
    private var doneFor = 0
    private var picture: Picture? = null
    private var text: String? = null
    private var wait = 0L
    private var retryAt = Long.MIN_VALUE

    /** Forget everything seen. A read already running is thrown away. */
    fun reset() {
        generation++
    }

    /** What to show, or null when nothing changed. Call from one thread at a time. */
    fun process(image: Picture): Update? {
        val now = generation
        if (now != doneFor) {
            doneFor = now
            picture = null
            text = null
            wait = 0
            retryAt = Long.MIN_VALUE
        }
        if (clock() < retryAt || picture?.same(image) == true) return null
        val seen = MorseReader.read(image) ?: read(image)
        if (now != generation) return null
        if (seen == text) {
            picture = image
            return null
        }
        val update = understand(seen)
        if (now != generation) return null
        val failed = update.error.isNotEmpty()
        // Wait longer after each failure in a row, up to a minute.
        wait = if (failed) (wait * 2).coerceIn(2_000, 60_000) else 0
        retryAt = if (failed) clock() + wait else Long.MIN_VALUE
        // After a failure remember nothing, so the same picture is tried again.
        picture = if (failed) null else image
        text = if (failed) null else seen
        return update
    }

    private fun understand(seen: String): Update {
        if (seen.isBlank()) return Update("", "", "")
        val found = Codes.detect(seen)
        val words = found?.text ?: seen
        return try {
            val result = translate(words, myLanguage)
            Update(words, result.text, found?.code ?: result.source)
        } catch (e: TranslateException) {
            Update(words, if (found != null) words else "", found?.code ?: "", e.message ?: "")
        }
    }
}
