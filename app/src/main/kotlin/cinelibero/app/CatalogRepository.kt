package cinelibero.app

import android.content.Context
import cinelibero.core.Catalog
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.Request
import java.io.File
import java.util.zip.GZIPInputStream

/**
 * Catalogo: si mostra subito quello in cache, poi si controlla se su GitHub ce n'è uno nuovo.
 * Il controllo è una sola chiamata leggera: si scarica il file solo se la data dell'allegato è cambiata.
 */
class CatalogRepository(context: Context) {
    private val file = File(context.filesDir, "catalogo.json")
    private val version = File(context.filesDir, "catalogo.versione")

    fun cached(): Catalog? =
        if (file.exists()) runCatching { Catalog.parse(file.readText()) }.getOrNull() else null

    /** @return il nuovo catalogo, oppure null se quello in cache è già il più recente. */
    suspend fun refresh(): Catalog? = withContext(Dispatchers.IO) {
        val token = BuildConfig.CATALOG_TOKEN
        check(token.isNotBlank()) { "Token del catalogo mancante: ricompilare l'app con il secret CATALOG_TOKEN" }
        val release = get("https://api.github.com/repos/${BuildConfig.CATALOG_REPO}/releases/tags/catalogo",
            token, "application/vnd.github+json").decodeToString()
        val asset = Json.parseToJsonElement(release).jsonObject["assets"]!!.jsonArray
            .map { it.jsonObject }
            .first { it["name"]!!.jsonPrimitive.content == "catalogo.json.gz" }
        val stamp = asset["updated_at"]!!.jsonPrimitive.content
        if (file.exists() && version.exists() && version.readText() == stamp) return@withContext null
        val gz = get(asset["url"]!!.jsonPrimitive.content, token, "application/octet-stream")
        val text = GZIPInputStream(gz.inputStream()).bufferedReader().readText()
        val catalog = Catalog.parse(text) // se è rotto, non sostituisce la cache
        val tmp = File(file.path + ".tmp")
        tmp.writeText(text)
        tmp.renameTo(file)
        version.writeText(stamp)
        catalog
    }

    private fun get(url: String, token: String, accept: String): ByteArray {
        val req = Request.Builder().url(url)
            .header("Authorization", "Bearer $token")
            .header("Accept", accept)
            .header("X-GitHub-Api-Version", "2022-11-28")
            .build()
        CineApp.http.newCall(req).execute().use { r ->
            check(r.isSuccessful) { "GitHub ha risposto ${r.code}" }
            return r.body!!.bytes()
        }
    }
}
