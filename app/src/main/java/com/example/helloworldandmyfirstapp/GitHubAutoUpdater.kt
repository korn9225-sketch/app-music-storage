package com.example.helloworldandmyfirstapp

import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.os.Build
import android.util.Log
import androidx.core.content.FileProvider
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.withContext
import org.json.JSONArray
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

internal data class UpdateVersion(val parts: List<Int>) : Comparable<UpdateVersion> {
    override fun compareTo(other: UpdateVersion): Int {
        for (index in 0 until maxOf(parts.size, other.parts.size)) {
            val comparison = parts.getOrElse(index) { 0 }.compareTo(other.parts.getOrElse(index) { 0 })
            if (comparison != 0) return comparison
        }
        return 0
    }

    companion object {
        fun parse(value: String): UpdateVersion? {
            val version = value.removePrefix("v").removePrefix("V")
            if (!version.matches(Regex("[0-9]+(\\.[0-9]+)*"))) return null
            val parts = version.split(".").map { it.toIntOrNull() ?: return null }
            return UpdateVersion(parts)
        }
    }
}

internal fun validateUpdate(
    installedPackage: String,
    installedCode: Long,
    installedVersion: String,
    apkPackage: String,
    apkCode: Long,
    apkVersion: String?,
    releaseTag: String?,
    allowReinstall: Boolean
) {
    require(apkPackage == installedPackage) { "Downloaded APK is for a different app." }
    val version = apkVersion?.let(UpdateVersion::parse)
        ?: throw IllegalArgumentException("Downloaded APK has an invalid version name.")
    val installed = UpdateVersion.parse(installedVersion)
        ?: throw IllegalArgumentException("Installed app has an invalid version name.")
    if (releaseTag != null) {
        val releaseVersion = UpdateVersion.parse(releaseTag)
        require(releaseVersion != null && version.compareTo(releaseVersion) == 0) {
            "The release tag does not match the APK version name."
        }
    }
    if (allowReinstall) {
        require(apkCode == installedCode && version.compareTo(installed) == 0) {
            "Reinstall requires an APK matching the installed version."
        }
    } else {
        require(apkCode > installedCode && version > installed) {
            "The APK version name and version code must both be newer than the installed app."
        }
    }
}

object GitHubAutoUpdater {
    private const val TAG = "GitHubAutoUpdater"
    private const val RELEASES_URL = "https://api.github.com/repos/korn9225-sketch/app-music-storage/releases"
    private val updateLock = Mutex()

    private data class Release(val tag: String, val version: UpdateVersion, val url: String)

    fun currentVersionTag(context: Context): String =
        "v${installedPackage(context).versionName ?: throw IllegalStateException("Installed app has no version name.")}"

    private fun installedPackage(context: Context): PackageInfo =
        context.packageManager.getPackageInfo(context.packageName, 0)

    private fun versionCode(info: PackageInfo): Long =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) info.longVersionCode else {
            @Suppress("DEPRECATION")
            info.versionCode.toLong()
        }

    suspend fun checkAndInstall(
        context: Context,
        reportUpToDate: Boolean = false,
        onStatus: (String?) -> Unit
    ): String? {
        if (!updateLock.tryLock()) {
            onStatus("An update check is already in progress.")
            return null
        }
        try {
            val installed = installedPackage(context)
            val installedName = installed.versionName ?: throw IllegalStateException("Installed app has no version name.")
            val installedVersion = UpdateVersion.parse(installedName)
                ?: throw IllegalStateException("Installed app has an invalid version name: $installedName")
            val latest = withContext(Dispatchers.IO) { findLatestRelease() }
            if (latest == null) {
                onStatus("No numbered GitHub release with an APK was found.")
                return null
            }
            if (latest.version <= installedVersion) {
                if (reportUpToDate) onStatus("App is up to date (v$installedName). Latest APK release: ${latest.tag}.")
                return if (latest.version.compareTo(installedVersion) == 0) latest.url else null
            }
            onStatus("Update ${latest.tag} found. Downloading...")
            val apkFile = withContext(Dispatchers.IO) {
                downloadAndValidate(context, latest.url, latest.tag, allowReinstall = false)
            }
            openInstaller(context, apkFile)
            onStatus("Update downloaded. Confirm installation in Android's installer.")
            return null
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.e(TAG, "Update check or installation failed", e)
            onStatus("Update failed: ${e.localizedMessage ?: e.javaClass.simpleName}")
            return null
        } finally {
            updateLock.unlock()
        }
    }

    suspend fun reinstall(context: Context, url: String, onStatus: (String) -> Unit) {
        if (!updateLock.tryLock()) {
            onStatus("An update check is already in progress.")
            return
        }
        try {
            onStatus("Downloading APK...")
            val file = withContext(Dispatchers.IO) { downloadAndValidate(context, url, null, allowReinstall = true) }
            openInstaller(context, file)
            onStatus("APK downloaded. Confirm reinstall in Android's installer.")
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.e(TAG, "Reinstall failed", e)
            onStatus("Reinstall failed: ${e.localizedMessage ?: e.javaClass.simpleName}")
        } finally {
            updateLock.unlock()
        }
    }

    private fun findLatestRelease(): Release? {
        var latest: Release? = null
        var page = 1
        while (true) {
            val connection = openConnection(URL("$RELEASES_URL?per_page=100&page=$page"))
            val releases = try {
                if (connection.responseCode != 200) throw IOException("GitHub releases HTTP ${connection.responseCode}")
                JSONArray(connection.inputStream.bufferedReader().use { it.readText() })
            } finally {
                connection.disconnect()
            }
            for (i in 0 until releases.length()) {
                val release = releases.getJSONObject(i)
                if (release.optBoolean("draft") || release.optBoolean("prerelease")) continue
                val assets = release.optJSONArray("assets") ?: continue
                val apkAssets = (0 until assets.length()).map { assets.getJSONObject(it) }
                    .filter { it.optString("name").endsWith(".apk", ignoreCase = true) }
                if (apkAssets.isEmpty()) continue
                val tag = release.optString("tag_name")
                val version = UpdateVersion.parse(tag)
                    ?: throw IOException("APK release has an unsupported version tag: $tag")
                if (latest == null || version > latest.version) {
                    if (apkAssets.size != 1) throw IOException("Release $tag must contain exactly one APK.")
                    val url = apkAssets.single().optString("browser_download_url")
                    requireReleaseUrl(URL(url))
                    latest = Release(tag, version, url)
                }
            }
            if (releases.length() < 100) return latest
            page++
        }
    }

    private fun requireReleaseUrl(url: URL) {
        require(url.protocol == "https" && url.host == "github.com" &&
            url.path.startsWith("/korn9225-sketch/app-music-storage/releases/download/")) {
            "Untrusted APK release URL."
        }
    }

    private fun openConnection(url: URL): HttpURLConnection =
        (url.openConnection() as HttpURLConnection).apply {
            instanceFollowRedirects = false
            setRequestProperty("User-Agent", "ZuneMusicPlayer/1.0")
            setRequestProperty("Accept", "application/vnd.github+json")
            connectTimeout = 15000
            readTimeout = 30000
        }

    private fun downloadAndValidate(context: Context, downloadUrl: String, tag: String?, allowReinstall: Boolean): File {
        var url = URL(downloadUrl)
        requireReleaseUrl(url)
        val apkFile = File(context.cacheDir, "update.apk")
        for (redirect in 0..10) {
            require(url.protocol == "https" && url.host in setOf(
                "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"
            )) { "Untrusted APK download redirect." }
            val connection = openConnection(url)
            try {
                val code = connection.responseCode
                if (code in 300..399) {
                    if (redirect == 10) throw IOException("Too many APK download redirects.")
                    val location = connection.getHeaderField("Location")
                        ?: throw IOException("APK redirect has no destination.")
                    url = URL(url, location)
                    continue
                }
                if (code != 200) throw IOException("APK download HTTP $code")
                connection.inputStream.use { input -> apkFile.outputStream().use { input.copyTo(it) } }
                val installed = installedPackage(context)
                val archive = context.packageManager.getPackageArchiveInfo(apkFile.absolutePath, 0)
                    ?: throw IOException("Downloaded file is not a valid APK.")
                validateUpdate(
                    context.packageName, versionCode(installed),
                    installed.versionName ?: throw IOException("Installed app has no version name."),
                    archive.packageName, versionCode(archive), archive.versionName, tag, allowReinstall
                )
                return apkFile
            } finally {
                connection.disconnect()
            }
        }
        throw IOException("APK download failed.")
    }

    private fun openInstaller(context: Context, apkFile: File) {
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", apkFile)
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            flags = Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK
        }
        context.startActivity(intent)
    }
}
