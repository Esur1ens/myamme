package screentranslator.core

import java.nio.ByteBuffer
import java.nio.charset.CharacterCodingException
import java.nio.charset.CodingErrorAction
import java.text.Normalizer
import java.util.Base64

/** Text codes that behave like languages. Everything here works offline. */
object Codes {
    val NAMES = linkedMapOf(
        "morse" to "Morse code", "binary" to "Binary", "hex" to "Hexadecimal",
        "base64" to "Base64", "rot13" to "ROT13",
    )

    data class Found(val code: String, val text: String)

    class CodeException(message: String) : Exception(message)

    private val toMorse: Map<String, String> = buildMap {
        val marks = (".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. " +
            "... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... " +
            "-.... --... ---.. ----.").split(" ")
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".forEachIndexed { i, c -> put(c.toString(), marks[i]) }
        putAll(
            mapOf(
                "." to ".-.-.-", "," to "--..--", "?" to "..--..", "'" to ".----.", "!" to "-.-.--",
                "/" to "-..-.", "(" to "-.--.", ")" to "-.--.-", "&" to ".-...", ":" to "---...",
                ";" to "-.-.-.", "=" to "-...-", "+" to ".-.-.", "-" to "-....-", "_" to "..--.-",
                "\"" to ".-..-.", "$" to "...-..-", "@" to ".--.-.",
            )
        )
    }
    private val fromMorse = toMorse.entries.associate { it.value to it.key }
    private val plainQuotes = mapOf("’" to "'", "‘" to "'", "“" to "\"", "”" to "\"", "–" to "-", "—" to "-")
    private val anySpace = Regex("\\s+")

    fun encode(code: String, text: String): String = when (code) {
        "morse" -> encodeMorse(text)
        "rot13" -> rot13(text)
        "binary" -> text.toByteArray().joinToString(" ") { (it.toInt() and 0xff).toString(2).padStart(8, '0') }
        "hex" -> text.toByteArray().joinToString(" ") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
        "base64" -> Base64.getEncoder().encodeToString(text.toByteArray())
        else -> throw CodeException("Unknown code: $code")
    }

    /** Throws [CodeException] when the text is not valid in that code. */
    fun decode(code: String, text: String): String {
        val compact = text.replace(anySpace, "")
        val bytes = when (code) {
            "morse" -> return decodeMorse(text)
            "rot13" -> return rot13(text)
            "binary" -> digits(compact, 8, 2)
            "hex" -> digits(compact, 2, 16)
            "base64" -> try {
                if (compact.length % 4 != 0) throw CodeException("Not Base64")
                Base64.getDecoder().decode(compact)
            } catch (e: IllegalArgumentException) {
                throw CodeException("Not Base64")
            }
            else -> throw CodeException("Unknown code: $code")
        }
        return try {
            Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(bytes)).toString()
        } catch (e: CharacterCodingException) {
            throw CodeException("Not text")
        }
    }

    /** Recognise a code on screen, or null for ordinary text. */
    fun detect(raw: String): Found? {
        val text = raw.trim()
        val marks = normalise(text)
        if (marks.isNotEmpty() && marks.all { it in ".-/ \t\r\n" }) {
            // A lone run of dots or dashes is an ellipsis or a divider.
            if ('.' !in marks || '-' !in marks || marks.trim().split(anySpace).size < 2) return null
            return attempt("morse", text)
        }
        val compact = text.replace(anySpace, "")
        if (compact.length < 8) return null
        val code = when {
            compact.all { it == '0' || it == '1' } -> "binary"
            compact.all { it in '0'..'9' || it in 'a'..'f' || it in 'A'..'F' } -> "hex"
            ' ' !in text && Regex("[A-Za-z0-9+/]+={0,2}").matches(compact) -> "base64"
            else -> return null
        }
        return attempt(code, text)?.takeIf { looksLikeWords(it.text) }
    }

    private fun attempt(code: String, text: String) = try {
        Found(code, decode(code, text))
    } catch (e: CodeException) {
        null
    }

    private fun digits(text: String, size: Int, base: Int): ByteArray {
        if (text.isEmpty() || text.length % size != 0 || text.any { Character.digit(it, base) < 0 }) {
            throw CodeException("Not valid")
        }
        return ByteArray(text.length / size) { text.substring(it * size, (it + 1) * size).toInt(base).toByte() }
    }

    private fun looksLikeWords(text: String): Boolean {
        if (text.length < 2 || text.any { it.isISOControl() && it !in "\n\t" }) return false
        return text.any { it.isLetter() } && text.count { it.isLetter() || it == ' ' } >= 0.6 * text.length
    }

    private fun rot13(text: String) = text.map {
        when (it) {
            in 'a'..'z' -> 'a' + (it - 'a' + 13) % 26
            in 'A'..'Z' -> 'A' + (it - 'A' + 13) % 26
            else -> it
        }
    }.joinToString("")

    private fun normalise(text: String) = buildString {
        for (c in text) when (c) {
            '•', '·', '∙', '⋅', '●', '・', '*' -> append('.')
            '−', '–', '—', '―', '‐', '‑', '_', 'ー' -> append('-')
            '…' -> append("...")
            '|' -> append('/')
            else -> append(c)
        }
    }

    private fun encodeMorse(text: String) =
        text.uppercase().trim().split(anySpace).filter { it.isNotEmpty() }.joinToString(" / ") { word ->
            val letters = mutableListOf<String>()
            var i = 0
            while (i < word.length) {
                val char = String(Character.toChars(word.codePointAt(i)))
                i += char.length
                val plain = Normalizer.normalize(char, Normalizer.Form.NFKD)
                    .filter { Character.getType(it) != Character.NON_SPACING_MARK.toInt() }.uppercase()
                for (c in plainQuotes[plain] ?: plain) {
                    letters += toMorse[c.toString()] ?: throw CodeException("Morse has no symbol for “$char”")
                }
            }
            letters.joinToString(" ")
        }

    private fun decodeMorse(text: String): String {
        val words = normalise(text.trim()).split(Regex("\\s*/\\s*|\\s*\\n\\s*|\\s{2,}")).map { word ->
            word.split(anySpace).filter { it.isNotEmpty() }
                .joinToString("") { fromMorse[it] ?: throw CodeException("Not Morse: $it") }
        }.filter { it.isNotEmpty() }
        if (words.isEmpty()) throw CodeException("Not Morse")
        return words.joinToString(" ")
    }
}
