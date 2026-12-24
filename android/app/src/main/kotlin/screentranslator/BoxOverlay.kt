package screentranslator

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Rect
import android.os.Build
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.ViewGroup
import android.view.WindowManager
import android.view.WindowManager.LayoutParams
import android.widget.LinearLayout
import android.widget.TextView
import kotlin.math.abs
import screentranslator.core.Box
import screentranslator.core.Geometry

/** Adds, moves and removes one small window that floats over other apps. */
class Floating(private val windows: WindowManager, val view: View, touchable: Boolean = true) {
    private var shown = false
    var place = Box(0, 0, 1, 1)
        private set
    private val params = LayoutParams(
        1, 1, LayoutParams.TYPE_APPLICATION_OVERLAY,
        LayoutParams.FLAG_NOT_FOCUSABLE or LayoutParams.FLAG_LAYOUT_NO_LIMITS or
            LayoutParams.FLAG_LAYOUT_IN_SCREEN or if (touchable) 0 else LayoutParams.FLAG_NOT_TOUCHABLE,
        PixelFormat.TRANSLUCENT,
    ).apply {
        gravity = Gravity.TOP or Gravity.LEFT
        // Measure from the true corner of the screen, like the pictures of it.
        if (Build.VERSION.SDK_INT >= 30) {
            fitInsetsTypes = 0
            layoutInDisplayCutoutMode = LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
        } else if (Build.VERSION.SDK_INT >= 28) {
            layoutInDisplayCutoutMode = LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        // Android 12 and later only let touches through windows that are see-through enough.
        if (!touchable) alpha = 0.8f
    }

    fun show(box: Box) {
        if (shown && box == place) return // asking Android to move a window is slow
        place = box
        params.x = box.x
        params.y = box.y
        params.width = box.width
        params.height = box.height
        if (shown) windows.updateViewLayout(view, params) else windows.addView(view, params)
        shown = true
    }

    fun hide() {
        if (shown) windows.removeView(view)
        shown = false
    }

    val visible get() = shown

    /** How far Android really put the window from where it was asked to be. */
    fun offset(): Pair<Int, Int> {
        if (!shown || !view.isAttachedToWindow) return 0 to 0
        val at = IntArray(2).also(view::getLocationOnScreen)
        return at[0] - place.x to at[1] - place.y
    }
}

/**
 * The adjustable box. It is made of thin edges, corners and a tab, with no window
 * in the middle, so touches inside it reach the app underneath.
 */
@SuppressLint("ClickableViewAccessibility", "ViewConstructor")
class BoxOverlay(
    private val context: Context,
    windows: WindowManager,
    private val screen: () -> Box,
    private val onDragStart: () -> Unit,
    private val onSettled: (Box) -> Unit,
    onReply: () -> Unit,
    onClose: () -> Unit,
) {
    private val grip = context.dp(22) // easy to touch; only its inner part is drawn
    private val inside = context.dp(10) // corners reach a little into the box
    private val margin = context.dp(12)
    private val tabHeight = context.dp(44)
    private val tabWidth = context.dp(208)
    private val minWidth = context.dp(110)
    private val minHeight = context.dp(44)
    private var dragging: Triple<String, Pair<Float, Float>, Box>? = null
    private var finger = 0f to 0f
    private var stepQueued = false

    var area = Box(0, 0, minWidth, minHeight)
        private set

    // Corners come last so they sit on top of the edges.
    private val handles = listOf("t", "b", "l", "r", "tl", "tr", "bl", "br")
        .associateWith { sides -> Floating(windows, Handle(sides)) }
    private val tab = Floating(windows, LinearLayout(context).apply {
        background = rounded(ACCENT, context.dp(8))
        val move = label("✥  Move", "Drag to move the box", 1.3f) {}
        move.setOnTouchListener { _, event -> drag("move", event) }
        addView(move)
        addView(label("Reply", "Write a reply", 1f, onReply))
        addView(label("✕", "Close the box", 0.7f, onClose))
    })

    val visible get() = tab.visible
    fun offset() = handles.getValue("t").offset()

    private fun label(words: String, description: String, share: Float, onClick: () -> Unit) =
        TextView(context).apply {
            text = words
            textSize = 15f
            gravity = Gravity.CENTER
            setTextColor(0xffffffff.toInt())
            contentDescription = description
            setOnClickListener { onClick() }
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, share)
        }

    /** Leaves a margin so every edge can still be grabbed. */
    private fun room(): Box {
        val s = screen()
        return Box(s.x + margin, s.y + margin, s.width - 2 * margin, s.height - 2 * margin)
    }

    fun show(wanted: Box) {
        val s = screen()
        area = Geometry.clamp(wanted, room(), minWidth, minHeight)
        val a = area
        val corner = grip + inside
        for ((sides, handle) in handles) handle.show(when (sides) {
            "t" -> Box(a.x, a.y - grip, a.width, grip)
            "b" -> Box(a.x, a.bottom, a.width, grip)
            "l" -> Box(a.x - grip, a.y, grip, a.height)
            "r" -> Box(a.right, a.y, grip, a.height)
            else -> Box(if ('l' in sides) a.x - grip else a.right - inside,
                if ('t' in sides) a.y - grip else a.bottom - inside, corner, corner)
        })
        val above = a.y - grip - tabHeight
        val below = a.bottom + grip
        val y = if (above >= s.y) above else if (below + tabHeight <= s.bottom) below else a.y
        tab.show(Box(a.x.coerceIn(s.x, s.right - tabWidth), y, tabWidth, tabHeight))
    }

    fun hide() {
        dragging = null
        handles.values.forEach { it.hide() }
        tab.hide()
    }

    /** Everything drawn around the box, which the translation should not cover. */
    fun surroundings(): Box {
        val top = minOf(area.y - grip, tab.place.y)
        val bottom = maxOf(area.bottom + grip, tab.place.bottom)
        return Box(area.x - grip, top, area.width + 2 * grip, bottom - top)
    }

    fun tabPlace() = tab.place

    private fun drag(which: String, event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                finger = event.rawX to event.rawY
                dragging = Triple(which, finger, area)
                onDragStart()
            }
            MotionEvent.ACTION_MOVE -> {
                finger = event.rawX to event.rawY
                if (!stepQueued) { // at most once per frame, however fast touches arrive
                    stepQueued = true
                    tab.view.postOnAnimation {
                        stepQueued = false
                        step()
                    }
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> if (dragging != null) {
                // A quick drag can end well past the last move that was reported.
                if (event.actionMasked == MotionEvent.ACTION_UP) finger = event.rawX to event.rawY
                step()
                dragging = null
                onSettled(area)
            }
        }
        return true
    }

    private fun step() {
        val (sides, start, from) = dragging ?: return
        show(Geometry.adjust(from, sides, (finger.first - start.first).toInt(),
            (finger.second - start.second).toInt(), room(), minWidth, minHeight))
    }

    private inner class Handle(private val sides: String) : View(context) {
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = ACCENT }
        private val line = context.dp(4).toFloat()

        init {
            contentDescription = if (sides.length == 2) "Drag the corner to resize the box" else "Drag to resize the box"
        }

        override fun onLayout(changed: Boolean, l: Int, t: Int, r: Int, b: Int) {
            // Otherwise dragging a side near the screen's edge would mean "go back".
            if (Build.VERSION.SDK_INT >= 29) systemGestureExclusionRects = listOf(Rect(0, 0, width, height))
        }

        override fun onDraw(canvas: Canvas) {
            val w = width.toFloat()
            val h = height.toFloat()
            when (sides) {
                "t" -> canvas.drawRect(0f, h - line, w, h, paint)
                "b" -> canvas.drawRect(0f, 0f, w, line, paint)
                "l" -> canvas.drawRect(w - line, 0f, w, h, paint)
                "r" -> canvas.drawRect(0f, 0f, line, h, paint)
                else -> canvas.drawCircle(
                    if ('l' in sides) grip - line / 2 else w - grip + line / 2,
                    if ('t' in sides) grip - line / 2 else h - grip + line / 2, line * 2, paint)
            }
        }

        override fun onTouchEvent(event: MotionEvent) = drag(sides, event)
    }
}

/** The round button: tap, hold, or drag it somewhere else. */
@SuppressLint("ClickableViewAccessibility", "ViewConstructor")
class ButtonOverlay(
    context: Context, windows: WindowManager, private val screen: () -> Box,
    onTap: () -> Unit, onHold: () -> Unit, private val onMoved: (Box) -> Unit,
) {
    private val size = context.dp(52)
    private val slop = ViewConfiguration.get(context).scaledTouchSlop
    private val floating: Floating
    val place get() = floating.place
    val visible get() = floating.visible

    init {
        val view = TextView(context).apply {
            text = "T"
            textSize = 22f
            gravity = Gravity.CENTER
            setTextColor(0xffffffff.toInt())
            background = rounded(ACCENT, size / 2)
            contentDescription = "Screen Translator. Tap for the box, hold to reply."
        }
        floating = Floating(windows, view)
        var start = 0f to 0f
        var from = Box(0, 0, size, size)
        var state = "idle"
        val hold = Runnable {
            if (state == "down") {
                state = "held"
                onHold()
            }
        }
        view.setOnClickListener { onTap() }
        view.setOnLongClickListener { onHold(); true }
        view.setOnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    start = event.rawX to event.rawY
                    from = place
                    state = "down"
                    view.postDelayed(hold, ViewConfiguration.getLongPressTimeout().toLong())
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - start.first).toInt()
                    val dy = (event.rawY - start.second).toInt()
                    if (state == "down" && maxOf(abs(dx), abs(dy)) > slop) state = "drag"
                    if (state == "drag") show(from.x + dx to from.y + dy)
                }
                MotionEvent.ACTION_UP -> {
                    view.removeCallbacks(hold)
                    val dx = (event.rawX - start.first).toInt()
                    val dy = (event.rawY - start.second).toInt()
                    if (state == "down" && maxOf(abs(dx), abs(dy)) > slop) state = "drag"
                    if (state == "drag") show(from.x + dx to from.y + dy)
                    if (state == "down") onTap()
                    if (state == "drag") onMoved(place)
                    state = "idle"
                }
                MotionEvent.ACTION_CANCEL -> {
                    view.removeCallbacks(hold)
                    state = "idle"
                }
            }
            true
        }
    }

    fun show(at: Pair<Int, Int>) =
        floating.show(Geometry.clamp(Box(at.first, at.second, size, size), screen(), size, size))

    fun hide() = floating.hide()
}

/** Shows the translation next to the box. Touches pass through it. */
class PanelOverlay(private val context: Context, windows: WindowManager, private val screen: () -> Box) {
    private val label = TextView(context).apply {
        textSize = 16f
        setTextColor(0xffffffff.toInt())
        setPadding(context.dp(12), context.dp(10), context.dp(12), context.dp(10))
        background = rounded(0xff101217.toInt(), context.dp(8))
    }
    private val floating = Floating(windows, label, touchable = false)
    val place get() = floating.place
    val visible get() = floating.visible

    fun show(words: CharSequence, beside: Box, tab: Box) {
        label.text = words
        val s = screen()
        val width = maxOf(beside.width, tab.width).coerceAtMost(s.width)
        label.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(s.height / 2, View.MeasureSpec.AT_MOST))
        floating.show(Geometry.panel(beside, width, label.measuredHeight, s, context.dp(4)))
    }

    fun hide() = floating.hide()
}
