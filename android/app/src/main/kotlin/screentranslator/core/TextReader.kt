package screentranslator.core

data class Line(val text: String, val score: Double)

fun interface Finder {
    fun find(picture: Picture): List<Box>
}

fun interface Pack {
    fun read(line: Picture): Line
}

/**
 * Turns a picture into text on this phone. Lines are located once, then read one
 * by one. The main pack knows Chinese, Japanese and Latin alphabets; lines it
 * can't account for are tried with the others, last winner first.
 */
class TextReader(
    private val finder: Finder,
    private val main: Pack,
    extras: Map<String, () -> Pack>,
    private val onProblem: (String, Throwable) -> Unit = { _, _ -> },
) {
    private val loaders = extras.toMutableMap()
    private val packs = mutableMapOf<String, Pack>()
    private var order = extras.keys.toList()

    fun read(picture: Picture): String {
        val lines = finder.find(picture).mapNotNull { box ->
            val line = readLine(picture.crop(box))
            if (line.text.isNotEmpty() && line.score >= READABLE) box to line.text else null
        }
        return rows(lines).joinToString("\n")
    }

    private fun readLine(crop: Picture): Line {
        val first = main.read(crop)
        var best = Line(first.text, quality(first, crop, true))
        if (best.score >= SURE) return best
        var winner: String? = null
        for (name in order) {
            val read = pack(name)?.read(crop) ?: continue
            val score = quality(read, crop, false)
            if (score > best.score) {
                best = Line(read.text, score)
                winner = name
            }
            if (score >= CERTAIN) break
        }
        if (winner != null) order = listOf(winner) + (order - winner)
        return best
    }

    private fun pack(name: String): Pack? = packs[name] ?: loaders.remove(name)?.let { load ->
        try {
            load().also { packs[name] = it }
        } catch (e: Exception) {
            onProblem(name, e)
            null
        }
    }

    companion object {
        const val SURE = 0.85
        /** Wrong alphabets can reach 0.84 on look-alike letters, so stop early only above this. */
        const val CERTAIN = 0.92
        const val READABLE = 0.45

        /**
         * Confidence, lowered when the text can't account for the width it covers.
         * Faced with an unknown alphabet a pack often returns a stray comma, confidently.
         */
        fun quality(line: Line, crop: Picture, main: Boolean): Double {
            val letters = line.text.count { it.isLetterOrDigit() }
            val expected = maxOf(1.0, 0.7 * crop.width / crop.height)
            var result = line.score * minOf(1.0, letters / expected)
            // The main pack knows only some Greek and Cyrillic letters.
            if (main && line.text.any { it in '\u0370'..'\u052f' }) result *= 0.6
            return result
        }

        /** Join pieces that sit on the same line, left to right. */
        fun rows(lines: List<Pair<Box, String>>): List<String> {
            val rows = mutableListOf<Pair<Double, MutableList<Pair<Box, String>>>>()
            for (piece in lines.sortedBy { it.first.y + it.first.bottom }) {
                val middle = (piece.first.y + piece.first.bottom) / 2.0
                val last = rows.lastOrNull()
                if (last != null && middle - last.first < piece.first.height * 0.4) last.second += piece
                else rows += middle to mutableListOf(piece)
            }
            return rows.map { row -> row.second.sortedBy { it.first.x }.joinToString(" ") { it.second } }
        }
    }
}
