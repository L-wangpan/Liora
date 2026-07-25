package com.lwangpan.liora.build

import java.nio.file.Files
import java.nio.file.Path
import kotlin.io.path.readText
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DependencyCatalogStructureTest {

    private val projectRoot: Path = generateSequence(Path.of("").toAbsolutePath()) { it.parent }
        .first { Files.exists(it.resolve("settings.gradle.kts")) }

    @Test
    fun catalogDeclaresTheExistingPluginsAndLibraries() {
        val catalog = projectRoot.resolve("gradle/libs.versions.toml")

        assertTrue("Version Catalog must exist at $catalog", Files.exists(catalog))

        val content = catalog.readText()
        listOf(
            """androidCompileSdk = "35"""",
            """androidMinSdk = "23"""",
            """androidTargetSdk = "35"""",
            """androidGradlePlugin = "8.7.3"""",
            """kotlin = "2.0.21"""",
            """desugarJdkLibs = "2.1.5"""",
            """codeLocator = "2.0.4"""",
            """junit4 = "4.13.2"""",
            """androidxTestCore = "1.6.1"""",
            """androidxTestJunit = "1.2.1"""",
            """androidxTestEspresso = "3.6.1"""",
            """androidxActivity = "1.10.1"""",
            """androidxLifecycle = "2.8.7"""",
            """kotlinxCoroutines = "1.9.0"""",
            """android-application = { id = "com.android.application", version.ref = "androidGradlePlugin" }""",
            """android-library = { id = "com.android.library", version.ref = "androidGradlePlugin" }""",
            """kotlin-android = { id = "org.jetbrains.kotlin.android", version.ref = "kotlin" }""",
            """desugar-jdk-libs = { module = "com.android.tools:desugar_jdk_libs", version.ref = "desugarJdkLibs" }""",
            """code-locator = { module = "com.bytedance.tools.codelocator:codelocator-core", version.ref = "codeLocator" }""",
            """junit4 = { module = "junit:junit", version.ref = "junit4" }""",
            """androidx-test-core = { module = "androidx.test:core-ktx", version.ref = "androidxTestCore" }""",
            """androidx-test-junit = { module = "androidx.test.ext:junit", version.ref = "androidxTestJunit" }""",
            """androidx-test-espresso-core = { module = "androidx.test.espresso:espresso-core", version.ref = "androidxTestEspresso" }""",
            """androidx-activity = { module = "androidx.activity:activity-ktx", version.ref = "androidxActivity" }""",
            """androidx-lifecycle-runtime = { module = "androidx.lifecycle:lifecycle-runtime-ktx", version.ref = "androidxLifecycle" }""",
            """androidx-lifecycle-viewmodel = { module = "androidx.lifecycle:lifecycle-viewmodel-ktx", version.ref = "androidxLifecycle" }""",
            """kotlinx-coroutines-android = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-android", version.ref = "kotlinxCoroutines" }""",
            """kotlinx-coroutines-test = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-test", version.ref = "kotlinxCoroutines" }""",
        ).forEach { declaration ->
            assertTrue("Catalog is missing: $declaration", content.contains(declaration))
        }
    }

    @Test
    fun buildScriptsUseCatalogAliasesWithoutHardcodedThirdPartyCoordinates() {
        val scripts = listOf(
            projectRoot.resolve("build.gradle.kts"),
            projectRoot.resolve("app/build.gradle.kts"),
            projectRoot.resolve("feature/family-hub/build.gradle.kts"),
        ).associateWith(Path::readText)

        val rootScript = scripts.getValue(projectRoot.resolve("build.gradle.kts"))
        assertTrue(rootScript.contains("alias(libs.plugins.android.application) apply false"))
        assertTrue(rootScript.contains("alias(libs.plugins.android.library) apply false"))
        assertTrue(rootScript.contains("alias(libs.plugins.kotlin.android) apply false"))

        val appScript = scripts.getValue(projectRoot.resolve("app/build.gradle.kts"))
        val familyHubScript = scripts.getValue(projectRoot.resolve("feature/family-hub/build.gradle.kts"))
        assertTrue(appScript.contains("compileSdk = libs.versions.androidCompileSdk.get().toInt()"))
        assertTrue(appScript.contains("minSdk = libs.versions.androidMinSdk.get().toInt()"))
        assertTrue(appScript.contains("targetSdk = libs.versions.androidTargetSdk.get().toInt()"))
        assertTrue(familyHubScript.contains("compileSdk = libs.versions.androidCompileSdk.get().toInt()"))
        assertTrue(familyHubScript.contains("minSdk = libs.versions.androidMinSdk.get().toInt()"))

        listOf(
            Regex("""id\("com\.android\.(application|library)"\)\s+version"""),
            Regex("""id\("org\.jetbrains\.kotlin\.android"\)\s+version"""),
            Regex(""""(com\.android\.tools|com\.bytedance\.tools|junit|androidx\.|org\.jetbrains\.kotlinx)[^"]*:[^"]+:[^"]+""""),
        ).forEach { hardcodedValue ->
            scripts.forEach { (path, content) ->
                assertFalse("$path still contains $hardcodedValue", hardcodedValue.containsMatchIn(content))
            }
        }

        listOf(
            Regex("""compileSdk\s*=\s*\d+"""),
            Regex("""minSdk\s*=\s*\d+"""),
            Regex("""targetSdk\s*=\s*\d+"""),
        ).forEach { hardcodedSdk ->
            scripts
                .filterKeys { it != projectRoot.resolve("build.gradle.kts") }
                .forEach { (path, content) ->
                    assertFalse("$path still contains $hardcodedSdk", hardcodedSdk.containsMatchIn(content))
                }
        }
    }
}
