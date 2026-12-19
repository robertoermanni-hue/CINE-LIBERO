package cinelibero.core

import kotlin.test.Test
import kotlin.test.assertEquals

class LaunchPlanTest {
    private val c = sample()
    private fun src(id: String, i: Int = 0) = c.titles.first { it.id == id }.sources[i]
    private val apps = mapOf("it.rai.tv" to "RaiPlay", "com.plexapp.android" to "Plex",
        "com.google.android.youtube.tv" to "YouTube")

    @Test fun directPlaysInApp() {
        assertEquals(listOf(LaunchStep.PlayInApp("https://archive.org/download/x/x.mp4")),
            LaunchPlan.steps(src("tmdb:movie:2"), c, apps, tv = true))
    }

    @Test fun directCarriesSubtitleFilesToPlayer() {
        val s = Source(platform = "archive", family = "direct", url = "https://archive.org/download/d/d.mp4",
            subFiles = mapOf("it" to "https://archive.org/download/d/d_ita.srt"))
        assertEquals(listOf(LaunchStep.PlayInApp(s.url, mapOf("it" to "https://archive.org/download/d/d_ita.srt"))),
            LaunchPlan.steps(s, c, apps, tv = true))
    }

    @Test fun youtubeOpensUrlInYoutubeApp() {
        assertEquals(listOf(
            LaunchStep.OpenUrl("https://www.youtube.com/playlist?list=PL1", "com.google.android.youtube.tv"),
            LaunchStep.OpenUrl("https://www.youtube.com/playlist?list=PL1", null)),
            LaunchPlan.steps(src("yt:PL1"), c, apps, tv = true))
    }

    @Test fun installedPlatformFoundByLabelEvenWithOtherPackage() {
        assertEquals(listOf(
            LaunchStep.SearchInApp("it.rai.tv", "Indagine su un cittadino al di sopra di ogni sospetto"),
            LaunchStep.OpenApp("it.rai.tv", "Indagine su un cittadino al di sopra di ogni sospetto")),
            LaunchPlan.steps(src("tmdb:movie:1"), c, apps, tv = true))
    }

    @Test fun missingPlatformGoesToStore() {
        assertEquals(listOf(LaunchStep.OpenStore("it.rainet.androidtv", "RaiPlay")),
            LaunchPlan.steps(src("tmdb:movie:1"), c, emptyMap(), tv = true))
    }

    @Test fun phoneUsesPhoneYoutubePackage() {
        val phoneApps = mapOf("com.google.android.youtube" to "YouTube")
        assertEquals(LaunchStep.OpenUrl("https://www.youtube.com/playlist?list=PL1", "com.google.android.youtube"),
            LaunchPlan.steps(src("yt:PL1"), c, phoneApps, tv = false).first())
    }
}

class DeepLinkTest {
    private val c = sample()
    private val rai = Source(platform = "raiplay", url = "https://www.raiplay.it/programmi/indagine",
        deeplinkTv = "intent://androidtv.rainet.it/x#Intent;scheme=raiplaytv;end",
        deeplinkPhone = "intent://raiplay/x#Intent;scheme=raiplay;end", query = "Indagine")
    private val apps = mapOf("it.rainet.androidtv" to "RaiPlay")

    @Test fun tvUsesTvDeeplinkFirstThenWebPageInAppThenSearch() {
        assertEquals(listOf(
            LaunchStep.OpenIntentUri("intent://androidtv.rainet.it/x#Intent;scheme=raiplaytv;end"),
            LaunchStep.OpenUrl("https://www.raiplay.it/programmi/indagine", "it.rainet.androidtv"),
            LaunchStep.SearchInApp("it.rainet.androidtv", "Indagine"),
            LaunchStep.OpenApp("it.rainet.androidtv", "Indagine")),
            LaunchPlan.steps(rai, c, apps, tv = true))
    }

    @Test fun phoneUsesPhoneDeeplinkAndBrowserBeforeOpeningAppHome() {
        assertEquals(listOf(
            LaunchStep.OpenIntentUri("intent://raiplay/x#Intent;scheme=raiplay;end"),
            LaunchStep.OpenUrl("https://www.raiplay.it/programmi/indagine", "it.rainet.androidtv"),
            LaunchStep.OpenUrl("https://www.raiplay.it/programmi/indagine", null),
            LaunchStep.SearchInApp("it.rainet.androidtv", "Indagine"),
            LaunchStep.OpenApp("it.rainet.androidtv", "Indagine")),
            LaunchPlan.steps(rai, c, apps, tv = false))
    }

    @Test fun phoneWithoutAppOpensFilmPageInBrowser() {
        assertEquals(listOf(
            LaunchStep.OpenIntentUri("intent://raiplay/x#Intent;scheme=raiplay;end"),
            LaunchStep.OpenUrl("https://www.raiplay.it/programmi/indagine", null),
            LaunchStep.OpenStore("it.rainet.androidtv", "RaiPlay")),
            LaunchPlan.steps(rai, c, emptyMap(), tv = false))
    }

    @Test fun tmdbPageIsNotAFilmPage() {
        val s = rai.copy(url = "https://www.themoviedb.org/movie/1/watch?locale=IT", deeplinkTv = null, deeplinkPhone = null)
        assertEquals(listOf(LaunchStep.SearchInApp("it.rainet.androidtv", "Indagine"),
            LaunchStep.OpenApp("it.rainet.androidtv", "Indagine")), LaunchPlan.steps(s, c, apps, tv = true))
    }

    @Test fun catalogParsesDeeplinks() {
        val cat = Catalog.parse("""{"titles":[{"id":"a","title":"A","sources":[{"platform":"raiplay",
            "deeplink_tv":"intent://tv","deeplink_phone":"intent://ph"}]}]}""")
        assertEquals("intent://tv", cat.titles[0].sources[0].deeplinkTv)
        assertEquals("intent://ph", cat.titles[0].sources[0].deeplinkPhone)
    }
}

class MethodOverrideTest {
    private val rk = Source(platform = "rakuten", url = "https://www.rakuten.tv/it/movies/x",
        deeplinkTv = "intent://rakuten.tv/movies/x#Intent;end", query = "X")
    private fun cat(method: String) = Catalog.parse(
        """{"platforms":{"rakuten":{"name":"Rakuten TV","android_package":"tv.wuaki.apptv","method":"$method"}}}""")
    private val apps = mapOf("tv.wuaki.apptv" to "Rakuten TV")

    @Test fun methodAppSkipsDeeplinkAndPage() {
        assertEquals(listOf(LaunchStep.SearchInApp("tv.wuaki.apptv", "X"), LaunchStep.OpenApp("tv.wuaki.apptv", "X")),
            LaunchPlan.steps(rk, cat("app"), apps, tv = true))
    }

    @Test fun methodPageSkipsDeeplinkOnly() {
        assertEquals(LaunchStep.OpenUrl("https://www.rakuten.tv/it/movies/x", "tv.wuaki.apptv"),
            LaunchPlan.steps(rk, cat("pagina"), apps, tv = true).first())
    }

    @Test fun methodAutoKeepsDeeplinkFirst() {
        assertEquals(LaunchStep.OpenIntentUri("intent://rakuten.tv/movies/x#Intent;end"),
            LaunchPlan.steps(rk, cat("auto"), apps, tv = true).first())
    }

    @Test fun stepLabelsForDiagnostics() {
        assertEquals("collegamento diretto", LaunchStep.OpenIntentUri("u").label)
        assertEquals("app (titolo copiato)", LaunchStep.OpenApp("p", "q").label)
    }
}

class VariantsTest {
    private val c = sample()
    private val rk = Source(platform = "raiplay", url = "https://www.raiplay.it/programmi/x",
        deeplinkTv = "intent://tv#Intent;end", deeplinkPhone = "https://www.raiplay.it/programmi/x", query = "X")

    @Test fun allVariantsListedInOrder() {
        val v = LaunchPlan.variants(rk, c, "it.rai.tv")
        assertEquals(listOf("tv", "tv_pulito", "telefono", "pagina", "pagina_libera", "ricerca", "app"), v.map { it.first })
        assertEquals(LaunchStep.OpenIntentUri("intent://tv#Intent;end", fresh = true), v[1].second)
    }

    @Test fun missingDataSkipsVariants() {
        val bare = Source(platform = "raiplay", url = "u", query = "X")
        assertEquals(listOf("ricerca", "app"), LaunchPlan.variants(bare, c, "it.rai.tv").map { it.first })
    }

    @Test fun preferredMethodGoesFirstThenTheRest() {
        val cat = Catalog.parse("""{"platforms":{"raiplay":{"name":"RaiPlay","method":"tv_pulito"}}}""")
        val steps = LaunchPlan.steps(rk, cat, mapOf("it.rai.tv" to "RaiPlay"), tv = true)
        assertEquals(LaunchStep.OpenIntentUri("intent://tv#Intent;end", fresh = true), steps.first())
        assertEquals(LaunchStep.OpenApp("it.rai.tv", "X"), steps.last())
    }
}
