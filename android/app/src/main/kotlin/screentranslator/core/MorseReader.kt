package screentranslator.core

import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * Reads Morse straight from pixels. Text recognition is trained on letters and
 * mangles rows of dots, so this measures shapes and the spaces between them.
 */
object MorseReader {
    private class Mark(val x: Double, val y: Double, val width: Double, val height: Double, val kind: Char) {
        val middle get() = x + width / 2
    }

    /** Morse as text ("... --- ..."), or null if the picture is not Morse. */
    fun read(picture: Picture): String? {
        val marks = marks(shapes(picture)) ?: return null
        val dot = median(marks.filter { it.kind == '.' }.map { it.width })
        return bestReading(lines(marks, dot), dot)
    }

    private fun shapes(picture: Picture): List<Shape> {
        val gray = FloatArray(picture.pixels.size) {
            val p = picture.pixels[it]
            0.299f * (p shr 16 and 0xff) + 0.587f * (p shr 8 and 0xff) + 0.114f * (p and 0xff)
        }
        if (gray.max() - gray.min() < 40) return emptyList()
        // Enlarging keeps neighbouring dots in small text from touching.
        val scale = if (gray.size <= 250_000) 4 else if (gray.size <= 800_000) 2 else 1
        val width = picture.width * scale
        val height = picture.height * scale
        val big = enlarge(gray, picture.width, picture.height, scale)
        val limit = otsu(big)
        val bright = big.count { it > limit }
        val lightOnDark = bright <= big.size / 2
        val mask = BooleanArray(big.size) { (big[it] > limit) == lightOnDark }
        return findShapes(mask, width, height).filter { it.area >= 6 }
    }

    /** Smooth (bicubic) enlargement, one direction at a time. */
    private fun enlarge(gray: FloatArray, width: Int, height: Int, scale: Int): IntArray {
        if (scale == 1) return IntArray(gray.size) { gray[it].roundToInt() }
        fun weights(t: Float): FloatArray {
            val a = -0.75f
            fun near(d: Float) = ((a + 2) * d - (a + 3)) * d * d + 1
            fun far(d: Float) = ((a * d - 5 * a) * d + 8 * a) * d - 4 * a
            return floatArrayOf(far(1 + t), near(t), near(1 - t), far(2 - t))
        }
        val wide = width * scale
        val rows = FloatArray(wide * height)
        for (x in 0 until wide) {
            val at = (x + 0.5f) / scale - 0.5f
            val low = floor(at).toInt()
            val w = weights(at - low)
            val from = IntArray(4) { (low - 1 + it).coerceIn(0, width - 1) }
            for (y in 0 until height) {
                val row = y * width
                rows[y * wide + x] = gray[row + from[0]] * w[0] + gray[row + from[1]] * w[1] +
                    gray[row + from[2]] * w[2] + gray[row + from[3]] * w[3]
            }
        }
        val out = IntArray(wide * height * scale)
        for (y in 0 until height * scale) {
            val at = (y + 0.5f) / scale - 0.5f
            val low = floor(at).toInt()
            val w = weights(at - low)
            val from = IntArray(4) { (low - 1 + it).coerceIn(0, height - 1) * wide }
            for (x in 0 until wide) {
                out[y * wide + x] = (rows[from[0] + x] * w[0] + rows[from[1] + x] * w[1] +
                    rows[from[2] + x] * w[2] + rows[from[3] + x] * w[3]).roundToInt().coerceIn(0, 255)
            }
        }
        return out
    }

    /** The brightness that best separates marks from background. */
    private fun otsu(values: IntArray): Int {
        val counts = IntArray(256)
        for (v in values) counts[v]++
        val total = values.size.toDouble()
        val sum = counts.indices.sumOf { it.toDouble() * counts[it] }
        var below = 0.0
        var belowSum = 0.0
        var best = 0
        var bestSpread = -1.0
        for (level in 0 until 256) {
            below += counts[level]
            belowSum += level.toDouble() * counts[level]
            if (below == 0.0 || below == total) continue
            val gap = belowSum / below - (sum - belowSum) / (total - below)
            val spread = below * (total - below) * gap * gap
            if (spread > bestSpread) {
                bestSpread = spread
                best = level
            }
        }
        return best
    }

    /** Label every shape, or null if any of them can't be part of Morse. */
    private fun marks(shapes: List<Shape>): List<Mark>? {
        if (shapes.size !in 3..2000) return null
        fun solid(s: Shape) = s.area >= 0.6 * s.width * s.height
        fun squarish(s: Shape) = s.width.toDouble() / s.height in 0.55..1.6
        val dots = shapes.filter { solid(it) && squarish(it) }
        if (dots.isEmpty()) return null
        val size = median(dots.map { max(it.width, it.height).toDouble() })
        val marks = shapes.map { s ->
            val longest = max(s.width, s.height)
            val kind = when {
                solid(s) && s.width >= s.height * 1.6 && s.height <= size * 1.5 -> '-'
                solid(s) && squarish(s) && longest >= 0.6 * size && longest <= 1.4 * size -> '.'
                !solid(s) && s.height >= size * 2 && s.height >= s.width * 1.5 -> '/' // slanted, unlike "l"
                else -> return null
            }
            Mark(s.x.toDouble(), s.y.toDouble(), s.width.toDouble(), s.height.toDouble(), kind)
        }
        val unit = marks.filter { it.kind == '-' }.minOfOrNull { it.width } ?: return null
        if (unit < 1.2 * size) return null
        return splitJoined(marks, unit)
    }

    /** In some fonts neighbouring long dashes touch and look like one stroke. */
    private fun splitJoined(marks: List<Mark>, unit: Double): List<Mark>? = marks.flatMap { m ->
        if (m.kind != '-') return@flatMap listOf(m)
        val count = max(1, (m.width / unit).roundToInt())
        val each = m.width / count
        if (count > 5 || abs(each - unit) > 0.35 * unit) return null
        List(count) { Mark(m.x + it * each, m.y, each, m.height, '-') }
    }

    /** Group by height on screen, allowing dots to sit lower than dashes. */
    private fun lines(marks: List<Mark>, dot: Double): List<List<Mark>> {
        val lines = mutableListOf<Pair<Double, MutableList<Mark>>>()
        for (mark in marks.sortedBy { it.y + it.height / 2 }) {
            val middle = mark.y + mark.height / 2
            val last = lines.lastOrNull()
            if (last != null && middle - last.first <= dot * 5) last.second += mark
            else lines += middle to mutableListOf(mark)
        }
        return lines.map { line -> line.second.sortedBy { it.x } }
    }

    /**
     * Find the spacing that splits the marks into real Morse letters. Fonts put
     * different space around dots and dashes, so distances are measured between
     * centres and compared with what that pair normally has.
     */
    private fun bestReading(lines: List<List<Mark>>, dot: Double): String? {
        val pairs = lines.flatMap { it.zipWithNext() }.filter { it.first.kind != '/' && it.second.kind != '/' }
        if (pairs.isEmpty()) return null
        fun apart(p: Pair<Mark, Mark>) = p.second.middle - p.first.middle
        val measures = mutableListOf<(Pair<Mark, Mark>) -> Double>()
        val dots = pairs.filter { it.first.kind == '.' && it.second.kind == '.' }.minOfOrNull(::apart)
        val dashes = pairs.filter { it.first.kind == '-' && it.second.kind == '-' }.minOfOrNull(::apart)
        if (dots != null && dashes != null) {
            measures += { p ->
                val normal = when {
                    p.first.kind != p.second.kind -> (dots + dashes) / 2
                    p.first.kind == '.' -> dots
                    else -> dashes
                }
                apart(p) - normal
            }
        }
        measures += { p -> p.second.x - p.first.x - p.first.width }

        var best: String? = null
        var bestJump = 0.0
        for (measure in measures) {
            val ordered = pairs.map(measure).sorted()
            for ((low, high) in ordered.zipWithNext()) {
                val jump = high - low
                if (jump < dot * 0.3 || jump <= bestJump) continue
                val split = (low + high) / 2
                val wide = 2.6 * median(ordered.filter { it > split }) + dot
                val text = lines.map { write(it, measure, split, wide) }.filter { it.isNotEmpty() }.joinToString("\n")
                if (Codes.detect(text) != null) {
                    best = text
                    bestJump = jump
                }
            }
        }
        return best
    }

    private fun write(line: List<Mark>, measure: (Pair<Mark, Mark>) -> Double, split: Double, wide: Double): String {
        val out = StringBuilder().append(line[0].kind)
        for (pair in line.zipWithNext()) {
            val gap = if (pair.first.kind == '/' || pair.second.kind == '/') 0.0 else measure(pair)
            out.append(if (gap > wide) " / " else if (gap > split) " " else "").append(pair.second.kind)
        }
        return out.split('/').map { it.trim() }.filter { it.isNotEmpty() }.joinToString(" / ")
    }

    private fun median(values: List<Double>): Double {
        val sorted = values.sorted()
        val middle = sorted.size / 2
        return if (sorted.size % 2 == 1) sorted[middle] else (sorted[middle - 1] + sorted[middle]) / 2
    }
}
