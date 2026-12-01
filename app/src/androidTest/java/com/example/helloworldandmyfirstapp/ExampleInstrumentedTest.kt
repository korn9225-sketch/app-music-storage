package com.example.helloworldandmyfirstapp

import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.ext.junit.runners.AndroidJUnit4

import org.junit.Test
import org.junit.runner.RunWith

import org.junit.Assert.*

/**
 * Instrumented test, which will execute on an Android device.
 *
 * See [testing documentation](http://d.android.com/tools/testing).
 */
@RunWith(AndroidJUnit4::class)
class ExampleInstrumentedTest {
    @Test
    fun useAppContext() {
        // Context of the app under test.
        val appContext = InstrumentationRegistry.getInstrumentation().targetContext
        assertEquals("com.example.helloworldandmyfirstapp", appContext.packageName)
    }

    @Test
    fun settingsBuildLabelUsesInstalledVersionAndBuildDate() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val version = context.packageManager.getPackageInfo(context.packageName, 0).versionName
        val expectedLabel = Regex("^v${Regex.escape(version!!)} ZuneBeta\\d{8} \\d{2}:\\d{2} [AP]M$")
        assertTrue(BuildInfo.FULL_VERSION_INFO, expectedLabel.matches(BuildInfo.FULL_VERSION_INFO))
    }
}