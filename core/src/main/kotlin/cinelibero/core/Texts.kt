package cinelibero.core

/** Le righe di testo della scheda, uguali su telefono e TV. */
object Texts {
    private val ADS = mapOf("none" to "nessuna pubblicità", "short" to "pubblicità breve", "breaks" to "pubblicità")

    fun sourceLine(s: Source, c: Catalog): String {
        val parts = mutableListOf("~${s.startS}s", ADS[s.ads] ?: "pubblicità")
        if (s.login) parts += "login gratuito"
        if (s.downloadable) parts += "scaricabile"
        when {
            "it" in s.subs -> parts += "sottotitoli italiani"
            "multi" in s.subs -> parts += "sottotitoli multilingua"
        }
        return "${c.platformName(s.platform)}  ${parts.joinToString(" · ")}"
    }

    fun sourcesShort(t: Title, c: Catalog): String =
        t.sources.joinToString(" · ") { "${c.platformName(it.platform)} ${it.startS}s" }

    fun infoLine(t: Title): String {
        val parts = mutableListOf<String>()
        if (t.directors.isNotEmpty()) parts += t.directors.take(2).joinToString(", ")
        val place = listOfNotNull(t.countries.take(2).joinToString(" ").ifBlank { null }, t.year?.toString())
        if (place.isNotEmpty()) parts += place.joinToString(" ")
        t.runtimeMin?.let { parts += "$it'" }
        t.episodes?.let { e ->
            parts += buildString {
                append("ep. ${e.from}-${e.to}")
                e.total?.let { append(" di $it"); if (it == e.to) append(" · completa") }
            }
        }
        return parts.joinToString(" · ")
    }

    fun genresLine(t: Title): String = when {
        t.genres.isNotEmpty() -> t.genres.joinToString(" · ")
        t.kind == "tv" -> "Serie"
        else -> "Film"
    }

    fun castLine(t: Title): String = t.cast.take(3).joinToString(", ")
}
