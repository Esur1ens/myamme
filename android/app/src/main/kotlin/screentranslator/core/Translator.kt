package screentranslator.core

import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import org.json.JSONArray
import org.json.JSONException

data class Translation(val text: String, val source: String)

class TranslateException(message: String, cause: Throwable? = null) : Exception(message, cause)

/** Online translation. Only text is ever sent, never pictures. */
class Translator(private val post: (String, String) -> Pair<Int, String> = ::httpPost) {
    private val cache = object : LinkedHashMap<List<String>, Translation>(16, 0.75f, true) {
        override fun removeEldestEntry(eldest: Map.Entry<List<String>, Translation>) = size > 500
    }

    fun translate(raw: String, target: String): Translation {
        val text = raw.trim()
        if (text.isEmpty()) return Translation("", "")
        val key = listOf(text, target)
        synchronized(cache) { cache[key] }?.let { return it }
        // Google's keyless endpoint: free, but unofficial, so it could change or rate-limit.
        val url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=$target&dt=t"
        val result = try {
            val (status, body) = post(url, "q=" + URLEncoder.encode(text.take(4500), "UTF-8"))
            if (status == 302 || status == 429) throw TranslateException("The translator is busy, trying again shortly")
            if (status != 200) throw TranslateException("The translator isn't working right now")
            val reply = JSONArray(body)
            val parts = reply.getJSONArray(0)
            val words = (0 until parts.length()).joinToString("") { i ->
                parts.optJSONArray(i)?.takeIf { !it.isNull(0) }?.getString(0) ?: ""
            }
            Translation(words, reply.getString(2))
        } catch (e: IOException) {
            throw TranslateException("Can't reach the translator", e)
        } catch (e: JSONException) {
            throw TranslateException("The translator sent an unexpected reply", e)
        }
        synchronized(cache) { cache[key] = result }
        return result
    }
}

private fun httpPost(url: String, body: String): Pair<Int, String> {
    val connection = URL(url).openConnection() as HttpURLConnection
    try {
        connection.connectTimeout = 8000
        connection.readTimeout = 8000
        connection.instanceFollowRedirects = false
        connection.doOutput = true
        connection.setRequestProperty("User-Agent", "Mozilla/5.0")
        connection.outputStream.use { it.write(body.toByteArray()) }
        val status = connection.responseCode
        return status to if (status == 200) connection.inputStream.use { it.readBytes().decodeToString() } else ""
    } finally {
        connection.disconnect()
    }
}
