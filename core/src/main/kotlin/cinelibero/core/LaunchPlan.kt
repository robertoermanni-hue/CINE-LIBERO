package cinelibero.core

/** Cosa fare, in ordine, per avviare una fonte. L'app prova un passo dopo l'altro finché uno riesce. */
sealed interface LaunchStep {
    /** Nome leggibile del metodo, per la diagnostica "Mostra come si apre". */
    val label: String

    data class PlayInApp(val url: String) : LaunchStep { override val label get() = "lettore di CineLibero" }
    data class OpenIntentUri(val uri: String) : LaunchStep { override val label get() = "collegamento diretto" }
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
        if (s.isDirect) return listOf(LaunchStep.PlayInApp(s.url))
        val query = s.query ?: title
        if (s.platform == "youtube") {
            val pkg = listOf(if (tv) YT_TV else YT_PHONE, YT_TV, YT_PHONE).firstOrNull { it in installed }
            return listOfNotNull(pkg?.let { LaunchStep.OpenUrl(s.url, it) }, LaunchStep.OpenUrl(s.url, null)).distinct()
        }
        val platform = c.platforms[s.platform]
        val name = c.platformName(s.platform)
        val method = platform?.method ?: "auto"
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

    fun findInstalled(expectedPkg: String?, name: String, installed: Map<String, String>): String? {
        if (!expectedPkg.isNullOrBlank() && expectedPkg in installed) return expectedPkg
        val wanted = normalize(name).replace(" ", "")
        if (wanted.isEmpty()) return null
        return installed.entries.firstOrNull { normalize(it.value).replace(" ", "") == wanted }?.key
            ?: installed.entries.firstOrNull { normalize(it.value).replace(" ", "").startsWith(wanted) }?.key
    }
}
