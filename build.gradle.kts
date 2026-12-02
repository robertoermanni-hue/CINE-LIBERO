// Il plugin Android deve stare nello stesso classloader del plugin Kotlin:
// lo carichiamo qui, ma solo dove c'è l'SDK (GitHub Actions), perché in locale Google Maven non è raggiungibile.
buildscript {
    if (System.getenv("ANDROID_HOME") != null || System.getenv("ANDROID_SDK_ROOT") != null) {
        repositories {
            google()
            mavenCentral()
        }
        dependencies { classpath("com.android.tools.build:gradle:8.7.3") }
    }
}

plugins {
    kotlin("jvm") version "2.0.21" apply false
    kotlin("plugin.serialization") version "2.0.21" apply false
    kotlin("plugin.compose") version "2.0.21" apply false
}
