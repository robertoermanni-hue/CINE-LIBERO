package cinelibero.core

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

private val json = Json { ignoreUnknownKeys = true; explicitNulls = false; coerceInputValues = true }

@Serializable
data class Platform(
    val name: String = "",
    @SerialName("android_package") val androidPackage: String = "",
    @SerialName("new_task") val newTask: Boolean = false, // true: si apre "per conto suo" (es. Rakuten)
    val method: String = "auto", // "auto" | "pagina" (salta il collegamento diretto) | "app" (solo ricerca/app)
)

@Serializable
data class Episodes(val from: Int = 1, val to: Int = 0, val total: Int? = null)

@Serializable
data class Source(
    val platform: String,
    val family: String = "platform", // "direct" | "platform"
    val url: String = "",
    @SerialName("start_s") val startS: Int = 15,
    val ads: String = "breaks", // "none" | "short" | "breaks"
    val login: Boolean = false,
    val lang: String = "",
    val subs: List<String> = emptyList(),
    val downloadable: Boolean = false,
    val query: String? = null,
    @SerialName("deeplink_tv") val deeplinkTv: String? = null,
    @SerialName("deeplink_phone") val deeplinkPhone: String? = null,
    val audio: List<String> = emptyList(), // lingue dell'audio, se note (es. ["en", "it"])
    @SerialName("sub_files") val subFiles: Map<String, String> = emptyMap(), // lingua -> .srt/.vtt
) {
    val isDirect get() = family == "direct"

    /** Pagina del film sulla piattaforma (non la pagina generica di TMDB). */
    val filmPage: String? get() = url.takeIf { it.startsWith("https://") && "themoviedb.org" !in it }
}

@Serializable
data class Title(
    val id: String,
    val kind: String = "movie",
    val title: String,
    @SerialName("original_title") val originalTitle: String? = null,
    val year: Int? = null,
    val directors: List<String> = emptyList(),
    val cast: List<String> = emptyList(),
    val countries: List<String> = emptyList(),
    @SerialName("runtime_min") val runtimeMin: Int? = null,
    val genres: List<String> = emptyList(),
    val subject: String = "",
    @SerialName("subject_source") val subjectSource: String = "",
    val favorite: Boolean = false,
    val priority: Int = 0,
    val collections: List<String> = emptyList(),
    val episodes: Episodes? = null,
    @SerialName("orig_lang") val origLang: String? = null,
    val sources: List<Source> = emptyList(),
)

@Serializable
data class People(
    val registi: List<String> = emptyList(),
    val attori: List<String> = emptyList(),
    val prioritari: List<String> = emptyList(),
)

@Serializable
data class Catalog(
    val version: Int = 1,
    @SerialName("generated_at") val generatedAt: String = "",
    val attribution: String = "",
    val platforms: Map<String, Platform> = emptyMap(),
    val collections: List<String> = emptyList(),
    val genres: List<String> = emptyList(), // ordine delle categorie scelto dall'utente
    val people: People = People(),
    val titles: List<Title> = emptyList(),
) {
    fun platformName(key: String) = platforms[key]?.name?.takeIf { it.isNotBlank() } ?: key

    companion object {
        fun parse(text: String): Catalog = json.decodeFromString(serializer(), text)
    }
}
