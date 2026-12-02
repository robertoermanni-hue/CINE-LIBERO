package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals

class TextsTest {
    private val c = sample()
    private fun t(id: String) = c.titles.first { it.id == id }

    @Test fun sourceLineFull() {
        assertEquals("RaiPlay  ~10s · pubblicità · login gratuito", Texts.sourceLine(t("tmdb:movie:1").sources[0], c))
        assertEquals("Internet Archive  ~2s · nessuna pubblicità · scaricabile",
            Texts.sourceLine(t("tmdb:movie:2").sources[0], c))
        assertEquals("YouTube  ~5s · pubblicità breve · sottotitoli multilingua",
            Texts.sourceLine(t("yt:PL1").sources[0], c))
    }

    @Test fun sourcesShortLine() {
        assertEquals("Internet Archive 2s · Plex 8s", Texts.sourcesShort(t("tmdb:movie:2"), c))
    }

    @Test fun infoLine() {
        assertEquals("Elio Petri · IT 1970 · 115'", Texts.infoLine(t("tmdb:movie:1")))
        assertEquals("JP 1975 · 24' · ep. 1-74 di 74 · completa", Texts.infoLine(t("tmdb:tv:3")))
        assertEquals("ep. 1-12", Texts.infoLine(t("yt:PL1")))
    }

    @Test fun genresLine() {
        assertEquals("Poliziesco · Drammatico", Texts.genresLine(t("tmdb:movie:1")))
        assertEquals("Serie", Texts.genresLine(t("yt:PL1")))
    }
}
