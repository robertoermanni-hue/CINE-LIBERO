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

    @Test fun oneLetterSearchOnBigCatalogIsFast() {
        val l = Library(Catalog(titles = (1..8000).map {
            Title(id = "t$it", title = "Film numero $it all'àlba", originalTitle = "Movie $it", cast = listOf("Attore $it"))
        }))
        l.search("a") // riscaldamento
        val started = System.nanoTime()
        val n = l.search("a").size
        val ms = (System.nanoTime() - started) / 1_000_000
        assertEquals(8000, n)
        kotlin.test.assertTrue(ms < 500, "ricerca di una lettera troppo lenta: $ms ms")
    }

    @Test fun genresFollowUserOrderThenSize() {
        val l = Library(Catalog(genres = listOf("Poliziesco", "Horror", "Western"), titles = listOf(
            Title(id = "a", title = "A", genres = listOf("Drammatico")),
            Title(id = "b", title = "B", genres = listOf("Drammatico", "Horror")),
            Title(id = "c", title = "C", genres = listOf("Poliziesco")),
        )))
        assertEquals(listOf("Poliziesco", "Horror", "Drammatico"), l.genres) // Western vuoto: non compare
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
