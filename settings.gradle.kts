pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        maven("https://jitpack.io") {
            content {
                includeGroup("com.github.ChickenHook")
            }
        }
    }
}

rootProject.name = "Liora"
include(":app")
include(":feature:family-hub")
include(":feature:nanobanana")
include(":feature:deepseek-chat")
include(":core:network")
include(":core:image")
include(":service:utility-navigation-api")
