package screentranslator.core

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.io.File
import java.nio.FloatBuffer
import java.text.Bidi
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Runs the PP-OCR recognition models that the Windows app also uses. */
object Models {
    const val FINDER = "PP-OCRv6_det_small.onnx"
    const val MAIN = "PP-OCRv6_rec_small.onnx"
    val EXTRAS = listOf("korean", "cyrillic", "arabic", "th", "el", "devanagari", "ta", "te")
        .associateWith { "${it}_PP-OCRv5_rec_mobile.onnx" }

    /** [file] turns a model's name into a file, for example by unpacking it. */
    fun reader(file: (String) -> File, onProblem: (String, Throwable) -> Unit = { _, _ -> }) = TextReader(
        LineFinder(open(file(FINDER))),
        LineReader(open(file(MAIN))),
        EXTRAS.mapValues { (_, name) -> { LineReader(open(file(name))) } },
        onProblem,
    )

    private fun open(file: File): OrtSession {
        val options = OrtSession.SessionOptions()
        options.setIntraOpNumThreads(min(4, Runtime.getRuntime().availableProcessors()))
        return OrtEnvironment.getEnvironment().createSession(file.path, options)
    }
}

private fun OrtSession.run(input: FloatArray, height: Int, width: Int): Pair<FloatArray, LongArray> {
    val shape = longArrayOf(1, 3, height.toLong(), width.toLong())
    OnnxTensor.createTensor(OrtEnvironment.getEnvironment(), FloatBuffer.wrap(input), shape).use { tensor ->
        run(mapOf(inputNames.first() to tensor)).use { result ->
            val output = result[0] as OnnxTensor
            val buffer = output.floatBuffer
            return FloatArray(buffer.remaining()).also { buffer.get(it) } to output.info.shape
        }
    }
}

/** Finds where the lines of text are. Assumes they are level, as text on a screen is. */
class LineFinder(private val session: OrtSession) : Finder {
    override fun find(picture: Picture): List<Box> {
        val scale = min(2.0, LONGEST / max(picture.width, picture.height))
        val width = max(32, (picture.width * scale / 32).roundToInt() * 32)
        val height = max(32, (picture.height * scale / 32).roundToInt() * 32)
        val (map, _) = session.run(picture.toModelInput(width, height), height, width)
        // Grow by one pixel right and down, which joins letters that nearly touch.
        val mask = BooleanArray(map.size) { i ->
            val x = i % width
            map[i] > 0.3f || (x > 0 && map[i - 1] > 0.3f) || (i >= width && map[i - width] > 0.3f) ||
                (x > 0 && i >= width && map[i - width - 1] > 0.3f)
        }
        return findShapes(mask, width, height).mapNotNull { s ->
            if (min(s.width, s.height) < 3 || average(map, width, s) < 0.5) return@mapNotNull null
            // The model marks the core of each line, so grow back to its full height.
            val grow = s.width.toDouble() * s.height * 1.6 / (2 * (s.width + s.height))
            val left = floor((s.x - grow) * picture.width / width).toInt().coerceAtLeast(0)
            val top = floor((s.y - grow) * picture.height / height).toInt().coerceAtLeast(0)
            val right = ceil((s.x + s.width + grow) * picture.width / width).toInt().coerceAtMost(picture.width)
            val bottom = ceil((s.y + s.height + grow) * picture.height / height).toInt().coerceAtMost(picture.height)
            if (right - left > 3 && bottom - top > 3) Box(left, top, right - left, bottom - top) else null
        }
    }

    private fun average(map: FloatArray, width: Int, s: Shape): Double {
        var sum = 0.0
        for (y in s.y until s.y + s.height) for (x in s.x until s.x + s.width) sum += map[y * width + x]
        return sum / (s.width * s.height)
    }

    private companion object {
        const val LONGEST = 960.0 // enough for phone text, and quick
    }
}

/** Reads one line of text. */
class LineReader(private val session: OrtSession) : Pack {
    // Index 0 means "nothing here" and the index after the last letter is a space.
    private val letters = session.metadata.customMetadata.getValue("character").split("\n").map { it.trimEnd('\r') }

    override fun read(line: Picture): Line {
        val width = max(1, ceil(48.0 * line.width / line.height).toInt())
        val padded = max(320, width)
        val (scores, shape) = session.run(line.toModelInput(width, 48, padded), 48, padded)
        val steps = shape[1].toInt()
        val choices = shape[2].toInt()
        val text = StringBuilder()
        var total = 0.0
        var count = 0
        var previous = 0
        for (step in 0 until steps) {
            var best = 0
            for (i in 1 until choices) {
                if (scores[step * choices + i] > scores[step * choices + best]) best = i
            }
            if (best != 0 && best != previous) {
                text.append(if (best == choices - 1) " " else letters[best - 1])
                total += scores[step * choices + best]
                count++
            }
            previous = best
        }
        return Line(readingOrder(text.toString()).trim(), if (count == 0) 0.0 else total / count)
    }

    /** Arabic and similar are recognised left to right; put them in the order they are read. */
    private fun readingOrder(text: String): String {
        if (!Bidi.requiresBidi(text.toCharArray(), 0, text.length)) return text
        val bidi = Bidi(text, Bidi.DIRECTION_DEFAULT_LEFT_TO_RIGHT)
        val levels = ByteArray(text.length) { bidi.getLevelAt(it).toByte() }
        val chars = Array<Any>(text.length) { text[it] }
        Bidi.reorderVisually(levels, 0, chars, 0, chars.size)
        return chars.joinToString("")
    }
}
