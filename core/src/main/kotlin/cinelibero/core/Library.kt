package cinelibero.core

/** Indici calcolati una volta sola: aprire una sezione non costa niente. */
class Library(val catalog: Catalog) {
    private val titles = catalog.titles
    private val genreIndex = titles.flatMap { t -> t.genres.map { it to t } }.groupBy({ it.first }, { it.second })
    private val directorIndex = index { it.directors }
    private val actorIndex = index { it.cast }
    private val collectionIndex = titles.flatMap { t -> t.collections.map { it to t } }
        .groupBy({ it.first }, { it.second })
    private val searchText = titles.associate { t ->
        t.id to normalize(listOfNotNull(t.title, t.originalTitle, *t.directors.toTypedArray(),
            *t.cast.toTypedArray()).joinToString(" "))
    }
    private val nameText = titles.associate { t ->
        t.id to listOfNotNull(t.title, t.originalTitle).map { normalize(it) }
    }
    private val watchNow = titles.filter { t -> t.sources.any { it.isDirect } }
    private val archives = titles.filter { (it.year ?: 9999) <= ARCHIVE_YEAR }
    /** Nell'ordine scelto dall'utente (config/generi.yaml); quelli non elencati dopo, i più numerosi prima. */
    val genres: List<String> = catalog.genres.filter { it in genreIndex } +
        genreIndex.keys.filter { it !in catalog.genres }.sortedByDescending { genreIndex[it]!!.size }

    private fun index(people: (Title) -> List<String>) =
        titles.flatMap { t -> people(t).map { normalize(it) to t } }.groupBy({ it.first }, { it.second })

    fun byGenre(genre: String) = genreIndex[genre].orEmpty()
    fun byDirector(name: String) = directorIndex[normalize(name)].orEmpty()
    fun byActor(name: String) = actorIndex[normalize(name)].orEmpty()
    fun byCollection(name: String) = collectionIndex[name].orEmpty()
    fun watchNow() = watchNow
    fun archives() = archives
    /** Sezione "In italiano": audio o sottotitoli italiani. */
    val italian: List<Title> by lazy { catalog.titles.filter { Texts.italianFriendly(it) } }
    fun byIds(ids: List<String>): List<Title> {
        val byId = titles.associateBy { it.id }
        return ids.mapNotNull { byId[it] }
    }

    fun search(query: String): List<Title> {
        val words = normalize(query).split(" ").filter { it.isNotBlank() }
        if (words.isEmpty()) return emptyList()
        val q = words.joinToString(" ")
        // Prima chi si chiama esattamente così ("Red"), poi chi comincia così, poi le parole intere
        // nel titolo, infine chi lo contiene altrove (regista, attori, "Fred"...).
        // I titoli normalizzati sono pronti in [nameText]: con una sola lettera i risultati sono migliaia.
        fun rank(t: Title): Int {
            val names = nameText[t.id]!!
            return when {
                names.any { it == q } -> 0
                names.any { it.startsWith("$q ") } -> 1
                names.any { n -> words.all { w -> " $n ".contains(" $w ") } } -> 2
                names.any { n -> n.contains(q) } -> 3
                else -> 4
            }
        }
        return titles.asSequence()
            .filter { t -> words.all { w -> searchText[t.id]!!.contains(w) } }
            .map { it to rank(it) }
            .sortedBy { it.second } // ordinamento stabile: a parità resta l'ordine del catalogo
            .map { it.first }
            .toList()
    }

    /** Le liste dell'utente, saltando chi oggi non ha titoli gratuiti nel catalogo. */
    fun favoriteDirectors(): List<String> = catalog.people.registi.filter { byDirector(it).isNotEmpty() }
    fun favoriteActors(): List<String> =
        (catalog.people.prioritari + catalog.people.attori).distinct().filter { byActor(it).isNotEmpty() }

    companion object { const val ARCHIVE_YEAR = 1970 }
}
