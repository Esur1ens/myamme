package screentranslator.core

/** A connected blob: its bounding box and how many pixels it really covers. */
data class Shape(val x: Int, val y: Int, val width: Int, val height: Int, val area: Int)

/** Find connected blobs (diagonals count) in a mask stored row by row. */
fun findShapes(mask: BooleanArray, width: Int, height: Int): List<Shape> {
    val seen = BooleanArray(mask.size)
    var stack = IntArray(1024)
    val shapes = mutableListOf<Shape>()
    for (start in mask.indices) {
        if (!mask[start] || seen[start]) continue
        var left = width
        var right = 0
        var top = height
        var bottom = 0
        var area = 0
        var size = 1
        stack[0] = start
        seen[start] = true
        while (size > 0) {
            val at = stack[--size]
            val x = at % width
            val y = at / width
            area++
            if (x < left) left = x
            if (x > right) right = x
            if (y < top) top = y
            if (y > bottom) bottom = y
            for (ny in maxOf(0, y - 1)..minOf(height - 1, y + 1)) {
                for (nx in maxOf(0, x - 1)..minOf(width - 1, x + 1)) {
                    val next = ny * width + nx
                    if (mask[next] && !seen[next]) {
                        seen[next] = true
                        if (size == stack.size) stack = stack.copyOf(size * 2)
                        stack[size++] = next
                    }
                }
            }
        }
        shapes += Shape(left, top, right - left + 1, bottom - top + 1, area)
    }
    return shapes
}
