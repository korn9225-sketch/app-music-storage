import org.jetbrains.kotlin.gradle.tasks.KotlinCompile
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.example.helloworldandmyfirstapp"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.example.helloworldandmyfirstapp"
        minSdk = 24
        targetSdk = 37
        versionCode = 4
        versionName = "2.2"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            optimization {
                enable = false
            }
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    buildFeatures {
        compose = true
    }
}

abstract class CodeStatsTask : DefaultTask() {
    @get:InputDirectory
    abstract val sourceDir: DirectoryProperty

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @get:Input
    abstract val versionName: Property<String>

    @TaskAction
    fun generate() {
        val src = sourceDir.get().asFile
        var totalLines = 0
        if (src.exists()) {
            src.walkTopDown()
                .filter { it.extension == "kt" && !it.name.equals("CodeStats.kt") }
                .forEach { file ->
                    totalLines += file.readLines().size
                }
        }
        val formattedCount = String.format("%,d", totalLines)
        val now = Date()
        val dateStamp = SimpleDateFormat("MMddyyyy", Locale.US).format(now)
        val timeStamp = SimpleDateFormat("hh:mm a", Locale.US).format(now)
        val versionTag = "v${versionName.get()}"
        val fullVersionInfo = "$versionTag ZuneBeta$dateStamp $timeStamp"

        val outFile = outputDir.file("com/example/helloworldandmyfirstapp/BuildInfo.kt").get().asFile
        outFile.parentFile.mkdirs()
        outFile.writeText("""
            package com.example.helloworldandmyfirstapp
            
            object BuildInfo {
                const val LINE_COUNT = "${formattedCount} LINES OF CODE"
                const val FULL_VERSION_INFO = "$fullVersionInfo"
            }
        """.trimIndent())
    }
}

val generateCodeStats = tasks.register<CodeStatsTask>("generateCodeStats") {
    sourceDir.set(layout.projectDirectory.dir("src/main/java"))
    versionName.set(android.defaultConfig.versionName ?: error("App versionName is required"))
    outputDir.set(layout.buildDirectory.dir("generated/source/buildInfo"))
    outputs.upToDateWhen { false }
}

androidComponents {
    onVariants { variant ->
        variant.sources.kotlin?.addGeneratedSourceDirectory(generateCodeStats, CodeStatsTask::outputDir)
    }
}

tasks.named("preBuild") {
    dependsOn(generateCodeStats)
}

tasks.withType<KotlinCompile>().configureEach {
    dependsOn(generateCodeStats)
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.material.icons.extended)
    implementation(libs.androidx.media3.exoplayer)
    implementation(libs.androidx.media3.session)
    implementation(libs.androidx.media3.ui)
    implementation(libs.coil.compose)
    implementation(libs.androidx.compose.ui.text.google.fonts)
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.playServicesWearable)
    testImplementation(libs.junit)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.junit)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    implementation(libs.androidx.compose.ui.tooling)
}
