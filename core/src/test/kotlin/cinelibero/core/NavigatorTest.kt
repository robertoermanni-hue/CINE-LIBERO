package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class NavigatorTest {
    @Test fun menuSectionKeepsHomeUnderneath() {
        val n = Navigator("home")
        n.goRoot("generi")
        n.go("poliziesco")
        assertEquals(listOf("home", "generi", "poliziesco"), n.stack)
        assertTrue(n.back()); assertTrue(n.back())
        assertEquals("home", n.current)
        assertFalse(n.back()) // dalla home: Indietro vuol dire uscire
    }

    @Test fun goRootToHomeDoesNotDuplicateHome() {
        val n = Navigator("home")
        n.goRoot("generi"); n.goRoot("home")
        assertEquals(listOf("home"), n.stack)
    }

    @Test fun positionRememberedAcrossDetailAndBack() {
        val n = Navigator("home")
        n.goRoot("lista")
        n.savePosition("lista", 300, "tmdb:movie:42")
        n.go("dettaglio")
        n.back()
        assertEquals(Navigator.Position(300, "tmdb:movie:42"), n.position("lista"))
    }

    @Test fun reopeningSectionFromMenuStartsAtTop() {
        val n = Navigator("home")
        n.goRoot("lista")
        n.savePosition("lista", 300, "x")
        n.goRoot("lista")
        assertNull(n.position("lista"))
    }

    @Test fun exitNeedsTwoPressesWithinTwoSeconds() {
        val g = ExitGuard(windowMs = 2000)
        assertFalse(g.pressed(nowMs = 1_000))
        assertTrue(g.pressed(nowMs = 2_500))
        assertFalse(g.pressed(nowMs = 10_000))
        assertFalse(g.pressed(nowMs = 13_000)) // troppo tardi: ricomincia
    }
}

class NavigatorClearTest {
    @Test fun clearPositionForgetsSavedFocus() {
        val n = Navigator("home")
        n.savePosition("cerca", 3, "x")
        n.clearPosition("cerca")
        assertNull(n.position("cerca"))
    }
}
