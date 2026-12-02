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
