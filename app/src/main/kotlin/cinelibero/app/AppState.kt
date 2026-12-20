package cinelibero.app

import android.app.Application
import android.content.Context
import android.content.Context as Ctx
import androidx.compose.foundation.lazy.grid.LazyGridState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import cinelibero.core.ExitGuard
import cinelibero.core.Library
import cinelibero.core.Navigator
import cinelibero.core.LaunchPlan
import cinelibero.core.LaunchStep
import cinelibero.core.Source
import cinelibero.core.Texts
import cinelibero.core.Title
import cinelibero.core.Watchlist
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface Section {
    data object All : Section
    data object ToWatch : Section
    data object Seen : Section
    data object Starred : Section
    data object WatchNow : Section
    data object Archives : Section
    data object Italian : Section
    data object Watching : Section
    data class Genre(val name: String) : Section
    data class Director(val name: String) : Section
    data class Actor(val name: String) : Section
    data class Collection(val name: String) : Section
}

sealed interface Screen {
    data class Titles(val label: String, val section: Section) : Screen
    data class Names(val label: String, val kind: NameKind) : Screen
    data class Detail(val id: String) : Screen
    data object Search : Screen
    data object Settings : Screen
    data object Bench : Screen
}

enum class NameKind { Directors, Actors, Genres, Collections }

val HOME: Screen = Screen.Titles("Tutti", Section.All)

class AppState(app: Application) : AndroidViewModel(app) {
    private val repo = CatalogRepository(app)
    private val prefs = app.getSharedPreferences("cinelibero", Context.MODE_PRIVATE)
    val launcher = Launcher(app)

    var library by mutableStateOf<Library?>(null); private set
    var status by mutableStateOf("Carico il catalogo…"); private set
    var watchlist by mutableStateOf(Watchlist.fromJson(prefs.getString("watchlist", "") ?: "")); private set
    var density by mutableStateOf(prefs.getInt("density", 8)); private set
    /** Diagnostica: mostra con quale metodo si è aperta la piattaforma. */
    var showHow by mutableStateOf(prefs.getBoolean("show_how", false)); private set
    fun setShowHowValue(v: Boolean) { showHow = v; prefs.edit().putBoolean("show_how", v).apply() }
    /** Filtro "Lo capisco": solo film con audio italiano o sottotitoli italiani/inglesi. */
    var onlyUnderstood by mutableStateOf(prefs.getBoolean("only_understood", false)); private set
    fun toggleUnderstood() { onlyUnderstood = !onlyUnderstood; prefs.edit().putBoolean("only_understood", onlyUnderstood).apply() }
    /** Menu laterale (TV): aperto con le scritte, si riduce solo a comando. */
    var menuOpen by mutableStateOf(prefs.getBoolean("menu_open", true)); private set
    fun toggleMenu() { menuOpen = !menuOpen; prefs.edit().putBoolean("menu_open", menuOpen).apply() }
    var query by mutableStateOf("")
    var splashShown = false // la schermata d'avvio non si ripete tornando da un'altra app

    // Navigazione: la home ("Tutti") resta sempre sotto; da lì Indietro esce (con conferma).
    private val nav = Navigator<Screen>(HOME)
    var current by mutableStateOf<Screen>(HOME); private set
    val exitGuard = ExitGuard(2000)
    // Scorrimento di ogni lista, conservato mentre si apre un dettaglio o un'altra app.
    private val gridStates = HashMap<Screen, LazyGridState>()

    init {
        viewModelScope.launch {
            // 1) cache: si vede subito
            val cached = withContext(Dispatchers.IO) { repo.cached() }
            if (cached != null) {
                library = withContext(Dispatchers.Default) { Library(cached) }
                status = ""
            }
            refresh(silent = cached != null)
        }
    }

    fun refresh(silent: Boolean = false) {
        viewModelScope.launch {
            if (!silent) status = "Controllo aggiornamenti…"
            try {
                val fresh = repo.refresh()
                if (fresh != null) {
                    library = withContext(Dispatchers.Default) { Library(fresh) }
                    status = ""
                } else if (!silent) status = "Il catalogo è già aggiornato"
            } catch (e: Exception) {
                status = if (library == null) "Catalogo non disponibile: ${e.message}" else ""
            }
        }
    }

    fun titles(section: Section): List<Title> {
        val lib = library ?: return emptyList()
        val list = when (section) {
            Section.All -> lib.catalog.titles
            Section.Starred -> lib.byIds(watchlist.starred)
            Section.ToWatch -> lib.byIds(watchlist.toWatch)
            Section.Seen -> lib.byIds(watchlist.seen)
            Section.Watching -> lib.byIds(watchlist.watching)
            Section.WatchNow -> lib.watchNow()
            Section.Archives -> lib.archives()
            Section.Italian -> lib.italian
            is Section.Genre -> lib.byGenre(section.name)
            is Section.Director -> lib.byDirector(section.name)
            is Section.Actor -> lib.byActor(section.name)
            is Section.Collection -> lib.byCollection(section.name)
        }
        // Vale anche su Da vedere e Con stella: lì si sceglie all'ultimo momento cosa guardare.
        if (section == Section.Watching) return list // nell'ordine in cui li hai aperti, senza filtri
        val shown = if (onlyUnderstood && section != Section.Seen)
            list.filter { Texts.understandable(it) } else list
        return watchlist.highlight(shown) // le stelle dell'utente in cima
    }

    fun names(kind: NameKind): List<Pair<String, Int>> {
        val lib = library ?: return emptyList()
        return when (kind) {
            NameKind.Directors -> lib.favoriteDirectors().map { it to lib.byDirector(it).size }
            NameKind.Actors -> lib.favoriteActors().map { it to lib.byActor(it).size }
            NameKind.Genres -> lib.genres.map { it to lib.byGenre(it).size }
            NameKind.Collections -> lib.catalog.collections.map { it to lib.byCollection(it).size }
        }
    }

    fun title(id: String): Title? = library?.catalog?.titles?.firstOrNull { it.id == id }

    fun go(screen: Screen) { nav.go(screen); current = nav.current }
    fun goRoot(screen: Screen) {
        gridStates.remove(screen) // voce del menu: la sezione riparte dall'inizio
        nav.goRoot(screen); current = nav.current
    }
    /** @return false se si è sulla home: allora Indietro significa uscire. */
    fun back(): Boolean = nav.back().also { current = nav.current }

    fun gridState(screen: Screen): LazyGridState = gridStates.getOrPut(screen) { LazyGridState() }
    fun savePosition(screen: Screen, index: Int, id: String) = nav.savePosition(screen, index, id)
    fun savedFocus(screen: Screen): String? = nav.position(screen)?.focusedId

    /** Nuova ricerca: si riparte dall'inizio dei risultati. */
    fun updateQuery(text: String) {
        query = text
        nav.clearPosition(Screen.Search)
        gridStates.remove(Screen.Search)
    }

    /** [from] = l'Activity visibile: la piattaforma si apre sopra CineLibero e Indietro ci riporta qui. */
    fun open(t: Title, s: Source, from: Ctx) {
        val lib = library ?: return
        val ownTask = lib.catalog.platforms[s.platform]?.newTask == true
        val used = launcher.run(LaunchPlan.steps(s, lib.catalog, launcher.installedApps(), launcher.isTv, t.title), t.title, from, ownTask)
        if (used != null) saveWatchlist(watchlist.startWatching(t.id))
        if (showHow && used != null) {
            val pkg = when (used) { is LaunchStep.OpenUrl -> used.pkg; is LaunchStep.SearchInApp -> used.pkg; is LaunchStep.OpenApp -> used.pkg; else -> null }
            android.widget.Toast.makeText(getApplication(), "${lib.catalog.platformName(s.platform)}: ${used.label}" +
                (pkg?.let { " · $it" } ?: ""), android.widget.Toast.LENGTH_LONG).show()
        }
    }

    /** Banco di prova: per ogni piattaforma, l'app trovata e un film d'esempio con tutti i metodi possibili. */
    data class BenchRow(val platform: String, val name: String, val pkg: String?, val title: Title?,
                        val variants: List<Triple<String, LaunchStep, Boolean>>)

    fun benchRows(): List<BenchRow> {
        val lib = library ?: return emptyList()
        val installed = launcher.installedApps()
        return lib.catalog.platforms.entries.filter { it.key !in setOf("archive", "youtube") }.map { (key, p) ->
            val pkg = LaunchPlan.findInstalled(p.androidPackage, p.name, installed)
            val sample = lib.catalog.titles.firstOrNull { t -> t.sources.any { it.platform == key && (it.deeplinkTv != null || it.filmPage != null) } }
                ?: lib.catalog.titles.firstOrNull { t -> t.sources.any { it.platform == key } }
            val src = sample?.sources?.first { it.platform == key }
            val vars = src?.let { LaunchPlan.variants(it, lib.catalog, pkg).map { (k, st) -> Triple(k, st, launcher.canHandle(st)) } }.orEmpty()
            BenchRow(key, p.name, pkg, sample, vars)
        }
    }

    fun tryVariant(row: BenchRow, step: LaunchStep, from: Ctx) {
        val t = row.title ?: return
        val ownTask = library?.catalog?.platforms?.get(row.platform)?.newTask == true
        if (!launcher.runOne(step, t.title, from, ownTask))
            android.widget.Toast.makeText(getApplication(), "Questo metodo non è accettato dalla TV", android.widget.Toast.LENGTH_SHORT).show()
    }

    fun warmUp(t: Title) {
        t.sources.firstOrNull { it.isDirect }?.let { CineApp.warmUp(it.url) }
    }

    fun addToWatch(id: String) = saveWatchlist(watchlist.add(id))
    fun markSeen(id: String) = saveWatchlist(watchlist.markSeen(id))
    fun removeToWatch(id: String) = saveWatchlist(watchlist.remove(id))
    fun unsee(id: String) = saveWatchlist(watchlist.unsee(id))
    fun stopWatching(id: String) = saveWatchlist(watchlist.stopWatching(id))
    fun clearWatching() = saveWatchlist(watchlist.clearWatching())
    fun star(id: String) = saveWatchlist(watchlist.star(id))
    fun unstar(id: String) = saveWatchlist(watchlist.unstar(id))

    private fun saveWatchlist(w: Watchlist) {
        watchlist = w
        prefs.edit().putString("watchlist", w.toJson()).apply()
    }

    fun setDensityValue(value: Int) {
        density = value
        prefs.edit().putInt("density", value).apply()
    }
}
