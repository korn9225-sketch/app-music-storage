package com.example.helloworldandmyfirstapp

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class UpdateVersionTest {
    @Test
    fun comparesNumericVersionsAndRejectsUnsupportedTags() {
        assertTrue(UpdateVersion.parse("v2.10")!! > UpdateVersion.parse("v2.2")!!)
        assertEquals(0, UpdateVersion.parse("V2.0.0")!!.compareTo(UpdateVersion.parse("2.0")!!))
        assertNull(UpdateVersion.parse("v2.0beta"))
        assertNull(UpdateVersion.parse("v2..1"))
    }

    @Test
    fun acceptsOnlyNewerMatchingApkForAutomaticUpdate() {
        validateUpdate("app", 2, "2.0", "app", 3, "2.1", "v2.1.0", false)
        assertThrows(IllegalArgumentException::class.java) {
            validateUpdate("app", 2, "2.0", "other", 3, "2.1", "v2.1", false)
        }
        assertThrows(IllegalArgumentException::class.java) {
            validateUpdate("app", 2, "2.0", "app", 2, "2.1", "v2.1", false)
        }
        assertThrows(IllegalArgumentException::class.java) {
            validateUpdate("app", 2, "2.0", "app", 3, "2.0", "v2.1", false)
        }
    }

    @Test
    fun reinstallRequiresSamePackageAndVersion() {
        validateUpdate("app", 2, "2.0", "app", 2, "2.0.0", null, true)
        assertThrows(IllegalArgumentException::class.java) {
            validateUpdate("app", 2, "2.0", "app", 1, "1.3", null, true)
        }
        assertThrows(IllegalArgumentException::class.java) {
            validateUpdate("app", 2, "2.0", "app", 3, "2.1", null, true)
        }
    }
}
