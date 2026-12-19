package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class TextsTest {
    private val c = sample()
    private fun t(id: String) = c.titles.first { it.id == id }

    @Test fun sourceLineFull() {
        assertEquals("RaiPlay  ~10s · pubblicità · login gratuito", Texts.sourceLine(t("tmdb:movie:1").sources[0], c))
        assertEquals("Internet Archive  ~2s · nessuna pubblicità · scaricabile",
            Texts.sourceLine(t("tmdb:movie:2").sources[0], c))
        assertEquals("YouTube ↗  ~5s · pubblicità breve · sottotitoli multilingua",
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

class DirectMarkTest {
    private val c = sample()

    @Test fun sourceWithFilmLinkIsMarked() {
        val s = Source(platform = "raiplay", url = "https://www.raiplay.it/programmi/x", startS = 10, ads = "breaks", login = true)
        assertEquals("RaiPlay ↗  ~10s · pubblicità · login gratuito", Texts.sourceLine(s, c))
    }

    @Test fun shortLineMarksDirectLinks() {
        val t = Title(id = "a", title = "A", sources = listOf(
            Source(platform = "raiplay", url = "https://www.raiplay.it/x", startS = 10),
            Source(platform = "plex", url = "u", startS = 8)))
        assertEquals("RaiPlay ↗ 10s · Plex 8s", Texts.sourcesShort(t, c))
    }

    private fun lt(orig: String?, vararg src: Source) = Title(id = "x", title = "Cane randagio", originalTitle = "野良犬", origLang = orig, sources = src.toList())

    @Test fun understandableAndLangCode() {
        assertTrue(Texts.understandable(lt("ja", Source("plex", audio = listOf("ja"), subs = listOf("en")))))
        assertTrue(Texts.understandable(lt("fr", Source("youtube", subs = listOf("multi")))))
        assertTrue(Texts.understandable(lt("en", Source("raiplay", audio = listOf("it")))))
        assertFalse(Texts.understandable(lt("ru", Source("youtube", audio = listOf("ru"), subs = listOf("de")))))
        assertEquals("it", Texts.langCode(lt("en", Source("rai", audio = listOf("en", "it")))))
        assertEquals("fr", Texts.langCode(lt("ja", Source("arte", audio = listOf("fr")))))
        assertEquals("ja", Texts.langCode(lt("ja", Source("plex"))))
    }

    @Test fun langLine() {
        assertEquals("Audio italiano · originale giapponese", Texts.langLine(lt("ja", Source("raiplay", audio = listOf("it")))))
        assertEquals("Audio italiano · originale inglese", Texts.langLine(lt("en", Source("rakuten", audio = listOf("en", "it"), subs = listOf("it")))))
        assertEquals("Originale giapponese · sottotitoli italiani", Texts.langLine(lt("ja", Source("plex", subs = listOf("it")))))
        assertEquals("Originale giapponese · audio e sottotitoli non indicati", Texts.langLine(lt("ja", Source("plex"))))
        assertEquals("Audio inglese", Texts.langLine(lt("en", Source("archive", audio = listOf("en")))))
        assertEquals("Audio italiano", Texts.langLine(lt("it", Source("plex", audio = listOf("it")))))
        assertEquals("", Texts.langLine(lt(null, Source("plex"))))
        assertEquals("野良犬", Texts.originalTitle(lt("ja", Source("plex"))))
    }
}
