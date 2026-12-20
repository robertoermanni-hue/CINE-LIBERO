package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals

class LibraryTest {
    private val lib = Library(sample())

    @Test fun genreSectionKeepsCatalogOrder() {
        assertEquals(listOf("tmdb:movie:1", "tmdb:movie:2"), lib.byGenre("Poliziesco").map { it.id })
    }

    @Test fun watchNowOnlyDirectSources() {
        assertEquals(listOf("tmdb:movie:2"), lib.watchNow().map { it.id })
    }

    @Test fun archivesUpTo1970() {
        assertEquals(listOf("tmdb:movie:1", "tmdb:movie:2"), lib.archives().map { it.id })
    }

    @Test fun peopleIndexesDirectorsAndCast() {
        assertEquals(listOf("tmdb:movie:2"), lib.byDirector("Orson Welles").map { it.id })
        assertEquals(listOf("tmdb:movie:1"), lib.byActor("Gian Maria Volonte").map { it.id })
    }

    @Test fun collectionSection() {
        assertEquals(listOf("tmdb:tv:3", "yt:PL1"), lib.byCollection("Anime classici").map { it.id })
    }

    @Test fun searchPutsExactTitleFirst() {
        val l = Library(Catalog(titles = listOf(
            Title(id = "a", title = "Cose nostre", originalTitle = "The Family", cast = listOf("Robert De Niro", "Freddy")),
            Title(id = "b", title = "Red Lights"),
            Title(id = "c", title = "Il grande Fred"),
            Title(id = "d", title = "Red", cast = listOf("Bruce Willis", "Morgan Freeman")),
        )))
        assertEquals(listOf("d", "b", "c", "a"), l.search("red").map { it.id })
    }

    @Test fun searchIgnoresAccentsAndMatchesOriginalTitleDirectorCast() {
        assertEquals(listOf("tmdb:tv:3"), lib.search("grendizer").map { it.id })
        assertEquals(listOf("tmdb:movie:1"), lib.search("volontè").map { it.id })
        assertEquals(listOf("tmdb:movie:2"), lib.search("welles").map { it.id })
        assertEquals(emptyList(), lib.search(" ").map { it.id })
    }

    @Test fun favoriteDirectorsAndActorsListed() {
        assertEquals(listOf("Elio Petri", "Orson Welles"), lib.favoriteDirectors())
        assertEquals(listOf("Gian Maria Volonté", "Orson Welles"), lib.favoriteActors())
    }
}
