package screentranslator.core

import java.io.DataInputStream
import java.io.IOException
import java.util.zip.GZIPInputStream
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

/** See make_test_pictures.py for the format. */
fun load(name: String): Picture =
    DataInputStream(GZIPInputStream(Picture::class.java.getResourceAsStream("/$name.gz")!!)).use { file ->
        val width = file.readUnsignedShort()
        val height = file.readUnsignedShort()
        Picture(width, height, IntArray(width * height) { file.readUnsignedByte() * 0x010101 })
    }

class CodesTest {
    @Test fun `every code round trips`() {
        for (code in Codes.NAMES.keys) {
            assertEquals(code, "HELLO WORLD 42", Codes.decode(code, Codes.encode(code, "HELLO WORLD 42")))
        }
        for (code in listOf("binary", "hex", "base64")) {
            assertEquals("Привет 你好", Codes.decode(code, Codes.encode(code, "Привет 你好")))
        }
    }

    @Test fun morse() {
        assertEquals("... --- ...", Codes.encode("morse", "SOS"))
        assertEquals("HI LT", Codes.decode("morse", "•••• •• / ·−·· —"))
        assertEquals("HI ME", Codes.decode("morse", ".... ..\n-- ."))
        assertEquals(".", Codes.encode("morse", "é"))
        assertThrows(Codes.CodeException::class.java) { Codes.encode("morse", "你") }
        assertThrows(Codes.CodeException::class.java) { Codes.decode("morse", "........-") }
    }

    @Test fun `codes are recognised`() {
        for (code in listOf("binary", "hex", "base64")) {
            assertEquals(Codes.Found(code, "Hello there"), Codes.detect(Codes.encode(code, "Hello there")))
        }
        assertEquals(Codes.Found("morse", "SOS"), Codes.detect("... --- ..."))
    }

    @Test fun `ordinary text is not a code`() {
        for (text in listOf("", "...", "--", "- - -", "Hello there", "password", "12345678", "20202020",
            "2026-12-23", "international", "deadbeef", "Hola amigo", "10101010", "username", "....")) {
            assertNull(text, Codes.detect(text))
        }
    }
}

class MorseReaderTest {
    @Test fun `reads morse pictures`() {
        assertEquals("HELLO YOU MEET ME", Codes.decode("morse", MorseReader.read(load("morse"))!!))
        assertEquals("HELLO THERE FRIEND", Codes.decode("morse", MorseReader.read(load("morse_small"))!!))
    }

    @Test fun `ordinary text and blanks are not morse`() {
        assertNull(MorseReader.read(load("spanish")))
        assertNull(MorseReader.read(load("arabic")))
        assertNull(MorseReader.read(Picture(200, 60, IntArray(12000))))
    }
}

/** Uses the real models. Set MODELS to the folder that holds them. */
class ModelsTest {
    @Test fun `reads every kind of alphabet`() {
        val folder = java.io.File(System.getenv("MODELS") ?: "src/main/assets/models")
        assertTrue("Models are missing from $folder", folder.resolve(Models.MAIN).exists())
        val problems = mutableListOf<String>()
        val reader = Models.reader({ folder.resolve(it) }, { name, e -> problems += "$name: $e" })
        assertEquals("Lucía: ¿Dónde están todos?\nMarco: Nos vemos en la puerta", reader.read(load("spanish")))
        assertEquals("Привет, как дела друзья\nHello there friend", reader.read(load("mixed")))
        assertEquals("Γειά σου, πού είσαι", reader.read(load("greek")))
        assertEquals("مرحبا كيف حالك", reader.read(load("arabic")))
        assertEquals("Buenos días, amigo", reader.read(load("small")))
        assertEquals("", reader.read(Picture(300, 100, IntArray(30000))))
        assertEquals(emptyList<String>(), problems)
    }
}

class TextReaderTest {
    private val blank = Picture(200, 40, IntArray(8000))
    private val whole = Finder { listOf(Box(0, 0, 100, 20)) }

    @Test fun `a sure line needs no other alphabets`() {
        val reader = TextReader(whole, { Line("hola amigo", 0.95) }, mapOf("x" to { error("not needed") }))
        assertEquals("hola amigo", reader.read(blank))
    }

    @Test fun `a confident comma is not believed`() {
        val reader = TextReader(whole, { Line(",", 0.99) }, mapOf("ru" to { Pack { Line("Привет друг", 0.96) } }))
        assertEquals("Привет друг", reader.read(blank))
    }

    @Test fun `a broken pack is reported and skipped`() {
        val problems = mutableListOf<String>()
        val reader = TextReader(whole, { Line("", 0.0) }, linkedMapOf<String, () -> Pack>(
            "bad" to { throw IOException() }, "good" to { Pack { Line("Привет друг", 0.96) } },
        )) { name, _ -> problems += name }
        assertEquals("Привет друг", reader.read(blank))
        reader.read(blank)
        assertEquals(listOf("bad"), problems)
    }

    @Test fun `pieces on one line are joined`() {
        assertEquals(listOf("a b", "c"), TextReader.rows(
            listOf(Box(100, 1, 40, 20) to "b", Box(0, 0, 40, 20) to "a", Box(0, 30, 40, 20) to "c")))
    }
}

class TranslatorTest {
    private val good = """[[["Hi, friend. ","Hola amigo. "],["How are you","como estas"],[null,null]],null,"es"]"""

    @Test fun `joins sentences and remembers`() {
        var calls = 0
        val translator = Translator { _, _ -> calls++; 200 to good }
        assertEquals(Translation("Hi, friend. How are you", "es"), translator.translate("Hola amigo", "en"))
        translator.translate("Hola amigo", "en")
        assertEquals(1, calls)
        assertEquals("", translator.translate("  ", "en").text)
    }

    @Test fun `every failure is explained`() {
        for (reply in listOf(302 to "", 429 to "", 500 to "", 200 to "", 200 to "[]", 200 to "{", 200 to "[null,null,\"es\"]")) {
            assertThrows("$reply", TranslateException::class.java) { Translator { _, _ -> reply }.translate("hola", "en") }
        }
        assertThrows(TranslateException::class.java) { Translator { _, _ -> throw IOException() }.translate("hola", "en") }
    }
}

class WatcherTest {
    private var now = 0L
    private var seen = "hola"
    private var reads = 0
    private var broken = false
    private var during: () -> Unit = {}
    private val watcher = Watcher({ reads++; during(); seen }, { text, _ ->
        if (broken) throw TranslateException("Can't reach the translator")
        Translation("<$text>", "es")
    }, "en", { now })

    private fun picture(shade: Int = 0) = Picture(100, 40, IntArray(4000) { if (it < 300 + shade) 0xffffff else 0 })

    @Test fun `translates once per change`() {
        assertEquals(Update("hola", "<hola>", "es"), watcher.process(picture()))
        assertNull(watcher.process(picture()))
        assertEquals(1, reads)
        assertNull(watcher.process(picture(50)))
        seen = ""
        assertEquals("", watcher.process(picture(80))!!.original)
    }

    @Test fun `failures are retried with growing waits`() {
        broken = true
        assertTrue(watcher.process(picture())!!.error.isNotEmpty())
        assertNull(watcher.process(picture()))
        now = 2000
        assertNotNull(watcher.process(picture()))
        now = 5000
        assertNull(watcher.process(picture()))
        now = 6000
        broken = false
        assertEquals("<hola>", watcher.process(picture())!!.translated)
    }

    @Test fun `moving the box during a read drops the result`() {
        during = watcher::reset
        assertNull(watcher.process(picture()))
        during = {}
        assertEquals("<hola>", watcher.process(picture())!!.translated)
    }

    @Test fun `morse is decoded then translated, and shown even offline`() {
        assertEquals("morse", watcher.process(load("morse"))!!.source)
        assertEquals(0, reads)
        watcher.reset()
        broken = true
        val update = watcher.process(load("morse"))!!
        assertEquals("HELLO YOU MEET ME", update.translated)
        assertTrue(update.error.isNotEmpty())
    }
}

class GeometryTest {
    private val screen = Box(0, 0, 1080, 2400)
    private val box = Box(100, 300, 600, 400)
    private fun drag(edges: String, dx: Int, dy: Int) = Geometry.adjust(box, edges, dx, dy, screen, 200, 100)

    @Test fun `edges move and stop at limits`() {
        assertEquals(Box(110, 320, 600, 400), drag("move", 10, 20))
        assertEquals(Box(110, 320, 590, 380), drag("tl", 10, 20))
        assertEquals(Box(100, 300, 610, 420), drag("br", 10, 20))
        assertEquals(Box(500, 300, 200, 400), drag("l", 5000, 0))
        assertEquals(Box(480, 0, 600, 400), drag("move", 9999, -9999))
    }

    @Test fun `a box saved in landscape comes back in portrait`() {
        assertEquals(Box(480, 300, 600, 400), Geometry.clamp(Box(2000, 300, 600, 400), screen, 200, 100))
        assertEquals(Box(0, 0, 1080, 2400), Geometry.clamp(Box(9, 9, 9999, 9999), screen, 200, 100))
    }

    @Test fun `the panel avoids the box and stays on screen`() {
        for (b in listOf(box, Box(0, 1900, 1080, 500), Box(500, 0, 500, 300))) {
            val panel = Geometry.panel(b, 700, 250, screen, 20)
            assertFalse("$b $panel", panel.overlaps(b))
            assertTrue(panel.x >= 0 && panel.y >= 0 && panel.right <= 1080 && panel.bottom <= 2400)
        }
    }

    @Test fun `covering hides part of a picture`() {
        val picture = Picture(4, 2, IntArray(8) { it })
        picture.cover(Box(2, -1, 9, 2))
        assertEquals(listOf(0, 1, 0, 0, 4, 5, 6, 7), picture.pixels.toList())
    }
}
