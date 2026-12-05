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
            .putExtra(PlayerActivity.EXTRA_URL, step.url).putExtra(PlayerActivity.EXTRA_TITLE, title), from, ownTask)
        is LaunchStep.OpenIntentUri -> {
            // Collegamento diretto (da JustWatch) che apre l'app ufficiale sulla scheda del film.
            val intent = runCatching { Intent.parseUri(step.uri, Intent.URI_INTENT_SCHEME) }.getOrNull()
            intent != null && intent.apply { selector = null }.resolveActivity(context.packageManager) != null &&
                start(intent, from, ownTask)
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

    private fun start(intent: Intent, from: Context, ownTask: Boolean = false): Boolean = try {
        // Di norma la piattaforma si apre "sopra" CineLibero (stesso task, senza NEW_TASK):
        // con Indietro si torna a CineLibero, come verificato sulla TV dell'utente.
        // Eccezione (ownTask, es. Rakuten): task separato, altrimenti la riproduzione esce spostata.
        val external = intent.component?.packageName != from.packageName
        if (from !is android.app.Activity || (external && ownTask)) intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        else intent.flags = intent.flags and Intent.FLAG_ACTIVITY_NEW_TASK.inv()
        from.startActivity(intent)
        true
    } catch (e: ActivityNotFoundException) { false } catch (e: SecurityException) { false }

    private fun copy(text: String) {
        val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        cm.setPrimaryClip(ClipData.newPlainText("titolo", text))
    }

    private fun toast(msg: String) = Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
}
