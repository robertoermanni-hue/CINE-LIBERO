package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class WatchlistTest {
    @Test fun addSeenRemove() {
        var w = Watchlist()
        w = w.add("a").add("b").add("a")
        assertEquals(listOf("a", "b"), w.toWatch)
        w = w.markSeen("a")
        assertEquals(listOf("b"), w.toWatch)
        assertTrue(w.isSeen("a"))
        w = w.remove("b")
        assertEquals(emptyList(), w.toWatch)
        assertFalse(w.isSeen("b"))
    }

    @Test fun roundTripJson() {
        val w = Watchlist().add("a").markSeen("b")
        assertEquals(w, Watchlist.fromJson(w.toJson()))
        assertEquals(Watchlist(), Watchlist.fromJson("rotto"))
    }
}

class StarTest {
    @Test fun starAndUnstar() {
        var w = Watchlist().star("a").star("a")
        assertEquals(listOf("a"), w.starred)
        assertTrue(w.isStarred("a"))
        w = w.unstar("a")
        assertFalse(w.isStarred("a"))
    }

    @Test fun oldSavedListWithoutStarsStillLoads() {
        val w = Watchlist.fromJson("""{"toWatch":["a"],"seen":["b"]}""")
        assertEquals(listOf("a"), w.toWatch)
        assertEquals(emptyList(), w.starred)
    }

    @Test fun starredFirstKeepingOrder() {
        val titles = sample().titles
        val w = Watchlist().star("tmdb:tv:3")
        assertEquals(listOf("tmdb:tv:3", "tmdb:movie:1", "tmdb:movie:2", "yt:PL1"),
            w.highlight(titles).map { it.id })
    }

    @Test fun continueWatchingMostRecentFirstAndRemovable() {
        val w = Watchlist().startWatching("a").startWatching("b").startWatching("a")
        assertEquals(listOf("a", "b"), w.watching)
        assertEquals(listOf("b"), w.stopWatching("a").watching)
        assertEquals(listOf("a"), w.markSeen("b").watching) // visto: esce da solo
        assertEquals(emptyList(), w.clearWatching().watching)
        val many = (1..40).fold(Watchlist()) { acc, n -> acc.startWatching("t$n") }
        assertEquals(Watchlist.MAX_WATCHING, many.watching.size)
        assertEquals("t40", many.watching.first())
        assertEquals(w, Watchlist.fromJson(w.toJson()))
    }
}
