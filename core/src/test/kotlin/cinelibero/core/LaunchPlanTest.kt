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
