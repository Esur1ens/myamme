package screentranslator.core

import kotlin.math.max
import kotlin.math.min

data class Box(val x: Int, val y: Int, val width: Int, val height: Int) {
    val right get() = x + width
    val bottom get() = y + height

    fun overlaps(other: Box) = x < other.right && other.x < right && y < other.bottom && other.y < bottom
}

/** Where things go on screen. */
object Geometry {
    fun clamp(box: Box, screen: Box, minWidth: Int, minHeight: Int): Box {
        val w = box.width.coerceIn(min(minWidth, screen.width), screen.width)
        val h = box.height.coerceIn(min(minHeight, screen.height), screen.height)
        return Box(
            box.x.coerceIn(screen.x, screen.right - w), box.y.coerceIn(screen.y, screen.bottom - h), w, h
        )
    }

    /** Move the named edges ("l", "tr", ...) or the whole box when edges is "move". */
    fun adjust(box: Box, edges: String, dx: Int, dy: Int, screen: Box, minWidth: Int, minHeight: Int): Box {
        if (edges == "move") return clamp(box.copy(x = box.x + dx, y = box.y + dy), screen, minWidth, minHeight)
        var left = box.x
        var top = box.y
        var right = box.right
        var bottom = box.bottom
        if ('l' in edges) left = max(screen.x, min(left + dx, right - minWidth))
        if ('r' in edges) right = min(screen.right, max(right + dx, left + minWidth))
        if ('t' in edges) top = max(screen.y, min(top + dy, bottom - minHeight))
        if ('b' in edges) bottom = min(screen.bottom, max(bottom + dy, top + minHeight))
        return Box(left, top, right - left, bottom - top)
    }

    /** Below the box, else above, else beside; over its bottom edge if it fills the screen. */
    fun panel(box: Box, width: Int, height: Int, screen: Box, gap: Int): Box {
        val x = box.x.coerceIn(screen.x, max(screen.x, screen.right - width))
        val y = box.y.coerceIn(screen.y, max(screen.y, screen.bottom - height))
        val choices = listOf(
            Box(x, box.bottom + gap, width, height), Box(x, box.y - gap - height, width, height),
            Box(box.right + gap, y, width, height), Box(box.x - gap - width, y, width, height),
        )
        return choices.firstOrNull {
            it.x >= screen.x && it.y >= screen.y && it.right <= screen.right && it.bottom <= screen.bottom
        } ?: Box(x, max(screen.y, screen.bottom - height), width, height)
    }
}
