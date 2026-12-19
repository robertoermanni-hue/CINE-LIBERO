package cinelibero.core

/** Le righe di testo della scheda, uguali su telefono e TV. */
object Texts {
    private val ADS = mapOf("none" to "nessuna pubblicità", "short" to "pubblicità breve", "breaks" to "pubblicità")

    fun sourceLine(s: Source, c: Catalog): String {
        val parts = mutableListOf("~${s.startS}s", ADS[s.ads] ?: "pubblicità")
        if (s.login) parts += "login gratuito"
        if (s.downloadable) parts += "scaricabile"
        if (s.audio.isNotEmpty()) parts += "audio " + s.audio.take(3).mapNotNull(::langName).joinToString("/")
        when {
            "it" in s.subs -> parts += "sottotitoli italiani"
            "multi" in s.subs -> parts += "sottotitoli multilingua"
        }
        return "${name(s, c)}  ${parts.joinToString(" · ")}"
    }

    fun sourcesShort(t: Title, c: Catalog): String =
        t.sources.joinToString(" · ") { "${name(it, c)} ${it.startS}s" }

    /** ↗ = apre direttamente il film (collegamento diretto o pagina del film), non solo la piattaforma. */
    private fun name(s: Source, c: Catalog): String {
        val direct = !s.isDirect && (s.deeplinkTv != null || s.deeplinkPhone != null || s.filmPage != null)
        return c.platformName(s.platform) + if (direct) " ↗" else ""
    }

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

    private val LANG = mapOf(
        "it" to "italiano", "en" to "inglese", "fr" to "francese", "de" to "tedesco", "es" to "spagnolo",
        "pt" to "portoghese", "ru" to "russo", "ja" to "giapponese", "zh" to "cinese", "cn" to "cantonese",
        "ko" to "coreano", "hi" to "hindi", "bn" to "bengalese", "sv" to "svedese", "da" to "danese",
        "no" to "norvegese", "nb" to "norvegese", "fi" to "finlandese", "nl" to "olandese", "pl" to "polacco",
        "cs" to "ceco", "hu" to "ungherese", "el" to "greco", "tr" to "turco", "ar" to "arabo", "fa" to "persiano",
        "he" to "ebraico", "ro" to "rumeno", "sr" to "serbo", "hr" to "croato", "uk" to "ucraino", "ka" to "georgiano",
        "ca" to "catalano", "th" to "thailandese", "id" to "indonesiano",
    )

    fun langName(code: String?): String? = code?.lowercase()?.let { LANG[it] ?: it.uppercase() }

    /** Titolo originale, solo se diverso da quello italiano. */
    fun originalTitle(t: Title): String? =
        t.originalTitle?.takeIf { it.isNotBlank() && it.trim().lowercase() != t.title.trim().lowercase() }

    /**
     * Lingua in breve: audio italiano se c'è, altrimenti lingua originale e sottotitoli.
     * Es. "Audio italiano", "Giapponese · sottotitoli italiani", "Inglese · sottotitoli non indicati".
     */
    fun langLine(t: Title): String {
        val audio = t.sources.flatMap { it.audio }.toSet()
        val subs = t.sources.flatMap { it.subs }.toSet()
        val orig = langName(t.origLang)
        if ("it" in audio) {
            val other = (audio - "it").firstOrNull() ?: t.origLang?.takeIf { it != "it" }
            return "Audio italiano" + (langName(other)?.let { " · originale $it" } ?: "")
        }
        val subLine = when {
            "it" in subs -> "sottotitoli italiani"
            "multi" in subs -> "sottotitoli in più lingue"
            subs.isNotEmpty() -> "sottotitoli " + subs.take(3).mapNotNull(::langName).joinToString(", ")
            else -> null
        }
        // Audio dichiarato (es. YouTube, Archive, Rakuten): lo si scrive come audio.
        audio.firstOrNull()?.let(::langName)?.let { return listOfNotNull("Audio $it", subLine).joinToString(" · ") }
        // Audio non dichiarato (es. Plex, Pluto): si dice solo la lingua originale, senza far credere che sia l'audio.
        val o = orig ?: return subLine?.replaceFirstChar { it.uppercase() } ?: ""
        return listOf("Originale $o", subLine ?: "audio e sottotitoli non indicati").joinToString(" · ")
    }

    /** Lingua che dà il colore alla testina: l'italiano se c'è, poi l'audio dichiarato, poi l'originale. */
    fun langCode(t: Title): String? {
        val audio = t.sources.flatMap { it.audio }
        return when {
            "it" in audio -> "it"
            audio.isNotEmpty() -> audio.first()
            else -> t.origLang
        }?.lowercase()
    }

    /** "Lo capisco": audio italiano, sottotitoli italiani o sottotitoli inglesi. */
    fun understandable(t: Title): Boolean =
        t.sources.any { "it" in it.audio || it.subs.any { l -> l == "it" || l == "en" || l == "multi" } }

    /** Vero se il film si può seguire in italiano (audio o sottotitoli). */
    fun italianFriendly(t: Title): Boolean = t.sources.any { "it" in it.audio || "it" in it.subs }
}
