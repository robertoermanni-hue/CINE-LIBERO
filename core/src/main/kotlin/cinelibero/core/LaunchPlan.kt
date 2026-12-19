package cinelibero.core

/** Cosa fare, in ordine, per avviare una fonte. L'app prova un passo dopo l'altro finché uno riesce. */
sealed interface LaunchStep {
    /** Nome leggibile del metodo, per la diagnostica "Mostra come si apre". */
    val label: String

    /** [subs] = sottotitoli da caricare nel lettore: lingua -> file .srt/.vtt. */
    data class PlayInApp(val url: String, val subs: Map<String, String> = emptyMap()) : LaunchStep {
        override val label get() = "lettore di CineLibero"
    }
    /** [fresh] = l'app di destinazione parte "ripulita" (task nuovo e azzerato), come aperta dalla home. */
    data class OpenIntentUri(val uri: String, val fresh: Boolean = false) : LaunchStep {
        override val label get() = if (fresh) "collegamento diretto (app ripulita)" else "collegamento diretto"
    }
    data class OpenUrl(val url: String, val pkg: String?) : LaunchStep {
        override val label get() = if (pkg != null) "pagina del film nell'app" else "pagina del film nel browser"
    }
    data class SearchInApp(val pkg: String, val query: String) : LaunchStep { override val label get() = "ricerca nell'app" }
    data class OpenApp(val pkg: String, val query: String) : LaunchStep { override val label get() = "app (titolo copiato)" }
    data class OpenStore(val pkg: String, val name: String) : LaunchStep { override val label get() = "Play Store" }
}

object LaunchPlan {
    private const val YT_TV = "com.google.android.youtube.tv"
    private const val YT_PHONE = "com.google.android.youtube"

    /**
     * @param installed app installate: pacchetto -> nome visibile (dal launcher).
     * L'app ufficiale si riconosce dal pacchetto atteso oppure dal nome (es. "RaiPlay"),
     * così funziona anche se il pacchetto reale è diverso da quello in configurazione.
     */
    fun steps(s: Source, c: Catalog, installed: Map<String, String>, tv: Boolean, title: String = ""): List<LaunchStep> {
        if (s.isDirect) return listOf(LaunchStep.PlayInApp(s.url, s.subFiles))
        val query = s.query ?: title
        if (s.platform == "youtube") {
            val pkg = listOf(if (tv) YT_TV else YT_PHONE, YT_TV, YT_PHONE).firstOrNull { it in installed }
            return listOfNotNull(pkg?.let { LaunchStep.OpenUrl(s.url, it) }, LaunchStep.OpenUrl(s.url, null)).distinct()
        }
        val platform = c.platforms[s.platform]
        val name = c.platformName(s.platform)
        val method = platform?.method ?: "auto"
        // Metodo preferito scelto col banco di prova (es. "tv_pulito"): va per primo, poi gli altri come riserva.
        if (method !in setOf("auto", "pagina", "app")) {
            val pkg0 = findInstalled(platform?.androidPackage, name, installed)
            val preferred = variants(s, c, pkg0).firstOrNull { it.first == method }?.second
            val rest = steps(s, c.copy(platforms = c.platforms + (s.platform to (platform ?: Platform(name)).copy(method = "auto"))),
                installed, tv, title)
            return listOfNotNull(preferred) + rest.filter { it != preferred }
        }
        val deeplink = (if (tv) s.deeplinkTv else s.deeplinkPhone).takeIf { method == "auto" }
        val page = s.filmPage.takeIf { method != "app" }
        val pkg = findInstalled(platform?.androidPackage, name, installed)
        val steps = mutableListOf<LaunchStep>()
        // 1) collegamento diretto all'app ufficiale, già sulla scheda del film
        deeplink?.let { steps += LaunchStep.OpenIntentUri(it) }
        // 2) pagina del film aperta dall'app ufficiale; 3) sul telefono anche nel browser
        if (page != null && pkg != null) steps += LaunchStep.OpenUrl(page, pkg)
        if (page != null && !tv) steps += LaunchStep.OpenUrl(page, null)
        // 4) ultima risorsa: ricerca nell'app, oppure app aperta col titolo copiato
        if (pkg != null) {
            steps += LaunchStep.SearchInApp(pkg, query)
            steps += LaunchStep.OpenApp(pkg, query)
        } else {
            steps += LaunchStep.OpenStore(platform?.androidPackage.orEmpty(), name)
        }
        return steps
    }

    /** Tutti i modi possibili di aprire una fonte, in ordine, per il banco di prova e per il metodo preferito. */
    fun variants(s: Source, c: Catalog, pkg: String?): List<Pair<String, LaunchStep>> {
        val out = mutableListOf<Pair<String, LaunchStep>>()
        s.deeplinkTv?.let { out += "tv" to LaunchStep.OpenIntentUri(it); out += "tv_pulito" to LaunchStep.OpenIntentUri(it, fresh = true) }
        s.deeplinkPhone?.let {
            out += "telefono" to (if (it.startsWith("intent:")) LaunchStep.OpenIntentUri(it) else LaunchStep.OpenUrl(it, pkg))
        }
        s.filmPage?.let { page ->
            if (pkg != null) out += "pagina" to LaunchStep.OpenUrl(page, pkg)
            out += "pagina_libera" to LaunchStep.OpenUrl(page, null)
        }
        val query = s.query ?: ""
        if (pkg != null) {
            out += "ricerca" to LaunchStep.SearchInApp(pkg, query)
            out += "app" to LaunchStep.OpenApp(pkg, query)
        }
        return out
    }

    fun findInstalled(expectedPkg: String?, name: String, installed: Map<String, String>): String? {
        if (!expectedPkg.isNullOrBlank() && expectedPkg in installed) return expectedPkg
        val wanted = normalize(name).replace(" ", "")
        if (wanted.isEmpty()) return null
        return installed.entries.firstOrNull { normalize(it.value).replace(" ", "") == wanted }?.key
            ?: installed.entries.firstOrNull { normalize(it.value).replace(" ", "").startsWith(wanted) }?.key
    }
}
