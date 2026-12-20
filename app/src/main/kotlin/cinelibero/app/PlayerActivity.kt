package cinelibero.app

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.annotation.OptIn
import android.net.Uri
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.okhttp.OkHttpDataSource
import androidx.media3.exoplayer.DefaultLoadControl
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.ui.PlayerView

/** Lettore interno per i film "Guarda subito", tarato per partire il prima possibile. */
@OptIn(UnstableApi::class)
class PlayerActivity : ComponentActivity() {
    private var player: ExoPlayer? = null
    private var position = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        position = savedInstanceState?.getLong("pos")
            ?: intent.getStringExtra(EXTRA_URL)?.let { resumePosition(it) } ?: 0L
    }

    override fun onStart() {
        super.onStart()
        val url = intent.getStringExtra(EXTRA_URL) ?: return finish()
        // Parte con mezzo secondo di video in memoria invece dei 2,5 s predefiniti.
        val loadControl = DefaultLoadControl.Builder()
            .setBufferDurationsMs(5_000, 50_000, 500, 1_500)
            .build()
        val p = ExoPlayer.Builder(this)
            .setLoadControl(loadControl)
            .setMediaSourceFactory(DefaultMediaSourceFactory(OkHttpDataSource.Factory(CineApp.http)))
            .build()
        val view = PlayerView(this).apply {
            this.player = p
            keepScreenOn = true
            setShowBuffering(PlayerView.SHOW_BUFFERING_WHEN_PLAYING)
        }
        setContentView(view)
        val langs = intent.getStringArrayExtra(EXTRA_SUB_LANGS).orEmpty()
        val urls = intent.getStringArrayExtra(EXTRA_SUB_URLS).orEmpty()
        val subtitles = langs.zip(urls).map { (lang, subUrl) ->
            MediaItem.SubtitleConfiguration.Builder(Uri.parse(subUrl))
                .setMimeType(if (subUrl.lowercase().endsWith(".vtt")) MimeTypes.TEXT_VTT else MimeTypes.APPLICATION_SUBRIP)
                .setLanguage(lang)
                .setLabel(LANG_LABEL[lang] ?: lang)
                .setSelectionFlags(if (lang == "it") C.SELECTION_FLAG_DEFAULT else 0)
                .build()
        }
        if (subtitles.isNotEmpty()) {
            // Sottotitoli accesi: prima l'italiano, poi l'inglese. Si cambiano col tasto "CC" del lettore.
            p.trackSelectionParameters = p.trackSelectionParameters.buildUpon()
                .setPreferredTextLanguages("it", "en")
                .build()
            view.setShowSubtitleButton(true)
        }
        val item = MediaItem.Builder().setUri(url).setSubtitleConfigurations(subtitles).build()
        p.setMediaItem(item, position)
        p.playWhenReady = true
        p.prepare()
        view.requestFocus()
        player = p
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putLong("pos", player?.currentPosition ?: position)
    }

    override fun onStop() {
        super.onStop()
        position = player?.currentPosition ?: position
        intent.getStringExtra(EXTRA_URL)?.let { savePosition(it, position, player?.duration ?: C.TIME_UNSET) }
        player?.release()
        player = null
    }

    /** Punto in cui eri rimasto, con 5 secondi di margine per riprendere il filo. */
    private fun resumePosition(url: String): Long =
        (getSharedPreferences(POSITIONS, MODE_PRIVATE).getLong(url, 0L) - 5_000L).coerceAtLeast(0L)

    /** Si ricorda solo dopo il primo minuto; a film quasi finito si dimentica (la prossima volta riparte da capo). */
    private fun savePosition(url: String, pos: Long, duration: Long) {
        val nearEnd = duration > 0 && pos > duration * 95 / 100
        getSharedPreferences(POSITIONS, MODE_PRIVATE).edit().apply {
            if (pos < 60_000L || nearEnd) remove(url) else putLong(url, pos)
        }.apply()
    }

    companion object {
        private const val POSITIONS = "player_positions"
        const val EXTRA_URL = "url"
        const val EXTRA_TITLE = "title"
        const val EXTRA_SUB_LANGS = "sub_langs"
        const val EXTRA_SUB_URLS = "sub_urls"
        private val LANG_LABEL = mapOf("it" to "Italiano", "en" to "Inglese", "fr" to "Francese",
            "es" to "Spagnolo", "de" to "Tedesco", "pt" to "Portoghese")
    }
}
