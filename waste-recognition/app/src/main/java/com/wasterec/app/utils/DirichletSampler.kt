package com.wasterec.app.utils

import org.apache.commons.math3.distribution.GammaDistribution
import org.apache.commons.math3.random.MersenneTwister

class DirichletSampler(private val alpha: Double) {
    private val random = MersenneTwister()

    fun sample(k: Int): DoubleArray {

        val gamma = GammaDistribution(random, alpha, 1.0)

        val samples = DoubleArray(k) { gamma.sample() }
        val sum = samples.sum()

        // Normalisasi agar totalnya menjadi 1.0
        return samples.map { it / sum }.toDoubleArray()
    }
}