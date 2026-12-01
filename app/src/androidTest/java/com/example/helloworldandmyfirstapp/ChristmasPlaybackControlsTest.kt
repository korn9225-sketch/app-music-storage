package com.example.helloworldandmyfirstapp

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.toPixelMap
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.performClick
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class ChristmasPlaybackControlsTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun noseReflectsPlaybackStateAndTogglesPlayback() {
        var playing by mutableStateOf(false)
        compose.setContent {
            RudolphNosePlayPauseButton(isPlaying = playing, onClick = { playing = !playing })
        }

        val pausedNode = compose.onNodeWithContentDescription("Play")
        pausedNode
            .assert(SemanticsMatcher.expectValue(SemanticsProperties.StateDescription, "Paused"))
        val pausedImage = pausedNode.captureToImage().toPixelMap()
        val pausedRed = pausedImage[pausedImage.width / 2, pausedImage.height / 2].red
        pausedNode.performClick()
        val playingNode = compose.onNodeWithContentDescription("Pause")
        playingNode
            .assert(SemanticsMatcher.expectValue(SemanticsProperties.StateDescription, "Playing"))
        val playingImage = playingNode.captureToImage().toPixelMap()
        val playingRed = playingImage[playingImage.width / 2, playingImage.height / 2].red
        assertTrue("The nose should be brighter while playing", playingRed > pausedRed + 0.1f)
        playingNode.performClick()
        compose.onNodeWithContentDescription("Play")
            .assert(SemanticsMatcher.expectValue(SemanticsProperties.StateDescription, "Paused"))
    }

    @Test
    fun peppermintButtonsInvokeTheCorrectSkipAction() {
        var previousClicks = 0
        var nextClicks = 0
        compose.setContent {
            androidx.compose.foundation.layout.Row {
                ChristmasSkipButton(isPrevious = true, onClick = { previousClicks++ })
                ChristmasSkipButton(isPrevious = false, onClick = { nextClicks++ })
            }
        }

        compose.onNodeWithContentDescription("Previous track").performClick()
        compose.onNodeWithContentDescription("Next track").performClick()
        compose.runOnIdle {
            assertEquals(1, previousClicks)
            assertEquals(1, nextClicks)
        }
    }
}
