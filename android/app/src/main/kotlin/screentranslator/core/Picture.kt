package screentranslator.core

import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/** A plain picture: one 0xRRGGBB value per pixel, row by row. */
class Picture(val width: Int, val height: Int, val pixels: IntArray) {
    init {
        require(width > 0 && height > 0 && pixels.size == width * height)
    }

    fun same(other: Picture) =
        width == other.width && height == other.height && pixels.contentEquals(other.pixels)

    fun crop(box: Box): Picture {
        val out = IntArray(box.width * box.height)
        for (y in 0 until box.height) {
            pixels.copyInto(out, y * box.width, (box.y + y) * width + box.x, (box.y + y) * width + box.right)
        }
        return Picture(box.width, box.height, out)
    }

    /** Paint over a part, so the app never reads its own windows. */
    fun cover(box: Box) {
        val left = max(0, box.x)
        val right = min(width, box.right)
        if (left >= right) return
        val color = pixels[0]
        for (y in max(0, box.y) until min(height, box.bottom)) {
            pixels.fill(color, y * width + left, y * width + right)
        }
    }

    /**
     * Resize and convert to the layout the models expect: blue, green and red
     * planes from -1 to 1, padded on the right with 0 up to [paddedWidth].
     */
    fun toModelInput(toWidth: Int, toHeight: Int, paddedWidth: Int = toWidth): FloatArray {
        val out = FloatArray(3 * toHeight * paddedWidth)
        val plane = toHeight * paddedWidth
        val x0 = IntArray(toWidth)
        val x1 = IntArray(toWidth)
        val fx = FloatArray(toWidth)
        for (x in 0 until toWidth) {
            val at = (x + 0.5f) * width / toWidth - 0.5f
            val low = floor(at).toInt()
            fx[x] = at - low
            x0[x] = low.coerceIn(0, width - 1)
            x1[x] = (low + 1).coerceIn(0, width - 1)
        }
        for (y in 0 until toHeight) {
            val at = (y + 0.5f) * height / toHeight - 0.5f
            val low = floor(at).toInt()
            val fy = at - low
            val rowA = low.coerceIn(0, height - 1) * width
            val rowB = (low + 1).coerceIn(0, height - 1) * width
            for (x in 0 until toWidth) {
                val a = pixels[rowA + x0[x]]
                val b = pixels[rowA + x1[x]]
                val c = pixels[rowB + x0[x]]
                val d = pixels[rowB + x1[x]]
                for (channel in 0 until 3) { // shift 0 is blue
                    val shift = channel * 8
                    val top = (a shr shift and 0xff) * (1 - fx[x]) + (b shr shift and 0xff) * fx[x]
                    val bottom = (c shr shift and 0xff) * (1 - fx[x]) + (d shr shift and 0xff) * fx[x]
                    out[channel * plane + y * paddedWidth + x] = (top + (bottom - top) * fy) / 127.5f - 1f
                }
            }
        }
        return out
    }
}
