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
}
