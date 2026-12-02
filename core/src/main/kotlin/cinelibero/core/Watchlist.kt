package cinelibero.core

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** "Da vedere" e "Già visti": immutabile, salvata come JSON. */
@Serializable
data class Watchlist(
    val toWatch: List<String> = emptyList(),
    val seen: List<String> = emptyList(),
    val starred: List<String> = emptyList(), // stelle messe dall'utente
) {
    fun add(id: String) = if (id in toWatch) this else copy(toWatch = toWatch + id)
    fun markSeen(id: String) = copy(toWatch = toWatch - id, seen = if (id in seen) seen else listOf(id) + seen)
    fun remove(id: String) = copy(toWatch = toWatch - id)
    fun unsee(id: String) = copy(seen = seen - id)
    fun isSeen(id: String) = id in seen
    fun isToWatch(id: String) = id in toWatch
    fun star(id: String) = if (id in starred) this else copy(starred = starred + id)
    fun unstar(id: String) = copy(starred = starred - id)
    fun isStarred(id: String) = id in starred

    /** I titoli con la stella in cima, il resto nell'ordine di prima. */
    fun highlight(titles: List<Title>): List<Title> {
        if (starred.isEmpty()) return titles
        val set = starred.toSet()
        return titles.sortedBy { it.id !in set }
    }
    fun toJson(): String = Json.encodeToString(serializer(), this)

    companion object {
        fun fromJson(text: String): Watchlist =
            runCatching { Json { ignoreUnknownKeys = true }.decodeFromString(serializer(), text) }.getOrElse { Watchlist() }
    }
}
