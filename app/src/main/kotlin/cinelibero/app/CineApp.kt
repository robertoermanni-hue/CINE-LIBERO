package cinelibero.app

import android.app.Application
import okhttp3.Call
import okhttp3.Callback
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import java.io.IOException
import java.util.concurrent.TimeUnit

class CineApp : Application() {
    companion object {
        /** Un solo client per tutta l'app: le connessioni aperte in anticipo vengono riusate dal lettore. */
        val http: OkHttpClient by lazy {
            OkHttpClient.Builder()
                .connectTimeout(10, TimeUnit.SECONDS)
                .readTimeout(30, TimeUnit.SECONDS)
                .retryOnConnectionFailure(true)
                .build()
        }

        private var lastWarm: String? = null

        /**
         * Apre in anticipo la connessione (DNS + TLS + redirect) verso un file "Guarda subito"
         * quando il cursore si ferma sulla scheda: al clic il video parte prima.
         */
        fun warmUp(url: String) {
            if (url == lastWarm) return
            lastWarm = url
            val req = Request.Builder().url(url).head().build()
            http.newCall(req).enqueue(object : Callback {
                override fun onFailure(call: Call, e: IOException) {}
                override fun onResponse(call: Call, response: Response) = response.close()
            })
        }
    }
}
