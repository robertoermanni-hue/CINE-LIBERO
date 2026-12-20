package cinelibero.app

import android.app.SearchManager
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.widget.Toast
import cinelibero.core.LaunchPlan
import cinelibero.core.LaunchStep

/** Esegue i passi di LaunchPlan finché uno riesce. */
class Launcher(private val context: Context) {
    val isTv: Boolean = context.packageManager.hasSystemFeature(PackageManager.FEATURE_LEANBACK)

    /** App installate visibili nel launcher: pacchetto -> nome. Calcolato una volta per apertura. */
    fun installedApps(): Map<String, String> {
        val pm = context.packageManager
        val out = LinkedHashMap<String, String>()
        for (category in listOf(Intent.CATEGORY_LEANBACK_LAUNCHER, Intent.CATEGORY_LAUNCHER)) {
            val intent = Intent(Intent.ACTION_MAIN).addCategory(category)
            for (ri in pm.queryIntentActivities(intent, 0)) {
                val pkg = ri.activityInfo.packageName
                out.putIfAbsent(pkg, ri.loadLabel(pm).toString())
            }
        }
        return out
    }

    /** [from] = l'Activity visibile: la piattaforma si apre "sopra" CineLibero. Non viene conservata. */
    /** [ownTask] = true per le piattaforme che vanno aperte "per conto loro" (es. Rakuten: niente banda nera). */
    /** @return il metodo che ha funzionato (per la diagnostica), oppure null. */
    fun run(steps: List<LaunchStep>, title: String, from: Context, ownTask: Boolean = false): LaunchStep? {
        // ownTask = la piattaforma va aperta nel suo task (es. Rakuten, che altrimenti mostra la banda nera).
        for (step in steps) if (tryStep(step, title, from, ownTask)) return step
        toast("Impossibile aprire «$title»")
        return null
    }

    private fun tryStep(step: LaunchStep, title: String, from: Context, ownTask: Boolean): Boolean = when (step) {
        is LaunchStep.PlayInApp -> start(Intent(context, PlayerActivity::class.java)
            .putExtra(PlayerActivity.EXTRA_URL, step.url).putExtra(PlayerActivity.EXTRA_TITLE, title)
            .putExtra(PlayerActivity.EXTRA_SUB_LANGS, step.subs.keys.toTypedArray())
            .putExtra(PlayerActivity.EXTRA_SUB_URLS, step.subs.values.toTypedArray()), from, ownTask)
        is LaunchStep.OpenIntentUri -> {
            // Collegamento diretto (da JustWatch) che apre l'app ufficiale sulla scheda del film.
            val intent = runCatching { Intent.parseUri(step.uri, Intent.URI_INTENT_SCHEME) }.getOrNull()
            if (intent != null && step.fresh) intent.flags = 0 // app "ripulita": niente flag ereditati dal collegamento
            intent != null && intent.apply { selector = null }.resolveActivity(context.packageManager) != null &&
                start(intent, from, ownTask, fresh = step.fresh)
        }
        is LaunchStep.OpenUrl -> start(Intent(Intent.ACTION_VIEW, Uri.parse(step.url)).apply {
            step.pkg?.let { setPackage(it) }
        }, from, ownTask)
        is LaunchStep.SearchInApp -> {
            val intent = Intent(Intent.ACTION_SEARCH).setPackage(step.pkg)
                .putExtra(SearchManager.QUERY, step.query).putExtra("query", step.query)
            if (intent.resolveActivity(context.packageManager) != null && start(intent, from, ownTask)) {
                copy(step.query); true
            } else false
        }
        is LaunchStep.OpenApp -> {
            val pm = context.packageManager
            val intent = pm.getLeanbackLaunchIntentForPackage(step.pkg) ?: pm.getLaunchIntentForPackage(step.pkg)
            if (intent != null && start(intent, from, ownTask)) {
                copy(step.query)
                toast("Cerca «${step.query}» (titolo copiato)")
                true
            } else false
        }
        is LaunchStep.OpenStore -> {
            val market = if (step.pkg.isNotBlank()) "market://details?id=${step.pkg}"
            else "market://search?q=${Uri.encode(step.name)}"
            toast("${step.name} non è installata: aprila dal Play Store")
            start(Intent(Intent.ACTION_VIEW, Uri.parse(market)), from, ownTask)
        }
    }

    /** Banco di prova: prova un solo metodo. */
    fun runOne(step: LaunchStep, title: String, from: Context, ownTask: Boolean): Boolean = tryStep(step, title, from, ownTask)

    /** Banco di prova: la TV ha un'app capace di gestire questo metodo? (senza aprirla) */
    fun canHandle(step: LaunchStep): Boolean = runCatching {
        val pm = context.packageManager
        when (step) {
            is LaunchStep.OpenIntentUri -> Intent.parseUri(step.uri, Intent.URI_INTENT_SCHEME).apply { selector = null }.resolveActivity(pm) != null
            is LaunchStep.OpenUrl -> Intent(Intent.ACTION_VIEW, Uri.parse(step.url)).apply { step.pkg?.let { setPackage(it) } }.resolveActivity(pm) != null
            is LaunchStep.SearchInApp -> Intent(Intent.ACTION_SEARCH).setPackage(step.pkg).resolveActivity(pm) != null
            is LaunchStep.OpenApp -> (pm.getLeanbackLaunchIntentForPackage(step.pkg) ?: pm.getLaunchIntentForPackage(step.pkg)) != null
            else -> true
        }
    }.getOrDefault(false)

    /** Banco di prova: app installate il cui nome tecnico ricorda una piattaforma (per scoprire le varianti Fire TV). */
    fun platformPackages(): List<String> {
        val keys = listOf("rai", "wuaki", "rakuten", "plex", "pluto", "mediaset", "la7", "youtube", "arte", "serially", "chili")
        return installedApps().entries.filter { (p, l) -> keys.any { k -> p.lowercase().contains(k) || l.lowercase().contains(k) } }
            .map { "${it.value} — ${it.key}" }
    }

    private fun start(intent: Intent, from: Context, ownTask: Boolean = false, fresh: Boolean = false): Boolean = try {
        if (fresh) {
            // Come dalla home della TV: task nuovo e azzerato.
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
            from.startActivity(intent)
        } else {
        // Di norma la piattaforma si apre "sopra" CineLibero (stesso task, senza NEW_TASK):
        // con Indietro si torna a CineLibero, come verificato sulla TV dell'utente.
        // Eccezione (ownTask, es. Rakuten): task separato, altrimenti la riproduzione esce spostata.
        val external = intent.component?.packageName != from.packageName
        if (from !is android.app.Activity || (external && ownTask)) intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        else intent.flags = intent.flags and Intent.FLAG_ACTIVITY_NEW_TASK.inv()
        from.startActivity(intent)
        }
        true
    } catch (e: ActivityNotFoundException) { false } catch (e: SecurityException) { false }

    /** Apre la pagina "Info app" di una piattaforma (Impostazioni → App), dove c'è Forza interruzione. */
    fun openAppSettings(configured: String?, from: Context) {
        val pkg = LaunchPlan.findInstalled(configured ?: "", "Rakuten TV", installedApps()) ?: configured
        if (pkg.isNullOrBlank()) return toast("Rakuten non è installata")
        val intent = Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:$pkg"))
        if (!start(intent, from)) start(Intent(android.provider.Settings.ACTION_APPLICATION_SETTINGS), from)
    }

    private fun copy(text: String) {
        val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        cm.setPrimaryClip(ClipData.newPlainText("titolo", text))
    }

    private fun toast(msg: String) = Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
}
