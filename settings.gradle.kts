// L'app Android (e il repository Google) solo dove c'è l'SDK: GitHub Actions.
val hasAndroid = System.getenv("ANDROID_HOME") != null || System.getenv("ANDROID_SDK_ROOT") != null

pluginManagement {
    val android = System.getenv("ANDROID_HOME") != null || System.getenv("ANDROID_SDK_ROOT") != null
    repositories {
        if (android) google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositories {
        if (hasAndroid) google()
        mavenCentral()
    }
}
rootProject.name = "cinelibero"
include(":core")
if (hasAndroid) include(":app")
