package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

fun sample(): Catalog = Catalog.parse(
    CatalogTest::class.java.getResource("/catalogo.json")!!.readText()
)

class CatalogTest {
    @Test fun parsesTitlesPlatformsAndCollections() {
        val c = sample()
        assertEquals(4, c.titles.size)
        assertEquals("RaiPlay", c.platforms["raiplay"]!!.name)
        assertEquals(listOf("Studio Ghibli", "Anime classici"), c.collections)
    }

    @Test fun missingFieldsGetDefaults() {
        val yt = sample().titles.first { it.id == "yt:PL1" }
        assertEquals(emptyList(), yt.cast)
        assertEquals(0, yt.priority)
        assertNull(yt.originalTitle)
        assertNull(yt.sources[0].query)
    }

    @Test fun unknownFieldsIgnored() {
        val c = Catalog.parse("""{"version":1,"titles":[],"nuovo_campo":42}""")
        assertTrue(c.titles.isEmpty())
    }
}

class PlatformFlagTest {
    @Test fun newTaskFlagParsedAndDefaultsFalse() {
        val c = Catalog.parse("""{"platforms":{"rakuten":{"name":"Rakuten TV","new_task":true},"raiplay":{"name":"RaiPlay"}}}""")
        assertEquals(true, c.platforms["rakuten"]!!.newTask)
        assertEquals(false, c.platforms["raiplay"]!!.newTask)
    }
}
