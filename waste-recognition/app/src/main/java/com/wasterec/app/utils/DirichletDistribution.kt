package com.wasterec.app.utils

import org.apache.commons.math3.distribution.GammaDistribution
import org.apache.commons.math3.random.MersenneTwister
import kotlin.math.floor

class DirichletDistribution(
    private val nClasses: Int,
    private val alphaValue: Double,
    private val rng: MersenneTwister = MersenneTwister()
) {


    fun sampleDiscrete(totalSamples: Int): IntArray {
        val gammaSamples = DoubleArray(nClasses)
        var totalGamma = 0.0

        for (c in 0 until nClasses) {
            val gammaDist = GammaDistribution(rng, alphaValue, 1.0)
            gammaSamples[c] = gammaDist.sample()
            totalGamma += gammaSamples[c]
        }

        val exactCounts = DoubleArray(nClasses)
        val roundedCounts = IntArray(nClasses)
        var currentTotal = 0

        for (c in 0 until nClasses) {
            val probability = gammaSamples[c] / totalGamma
            exactCounts[c] = probability * totalSamples
            roundedCounts[c] = floor(exactCounts[c]).toInt()
            currentTotal += roundedCounts[c]
        }

        var remainder = totalSamples - currentTotal

        while (remainder > 0) {
            val randomIndex = rng.nextInt(nClasses)
            roundedCounts[randomIndex]++
            remainder--
        }

        while (remainder < 0) {
            val randomIndex = rng.nextInt(nClasses)
            if (roundedCounts[randomIndex] > 0) {
                roundedCounts[randomIndex]--
                remainder++
            }
        }

        return roundedCounts
    }
}