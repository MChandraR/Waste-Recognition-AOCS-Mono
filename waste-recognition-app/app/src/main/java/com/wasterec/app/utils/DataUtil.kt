package com.wasterec.app.utils

import android.util.Base64
import java.nio.ByteBuffer
import java.nio.ByteOrder

fun weightsToBase64(weights: Array<FloatArray>): List<String> {
    return weights.map { floatArrayToBase64(it) }
}

fun floatArrayToBase64(data: FloatArray): String {
    // 1 Float = 4 Byte
    val buffer = ByteBuffer.allocate(data.size * 4)
    buffer.order(ByteOrder.LITTLE_ENDIAN) // Wajib sama dengan Decoder

    buffer.asFloatBuffer().put(data)

    return Base64.encodeToString(buffer.array(), Base64.NO_WRAP)
}

fun encodeWeightsToBase64(weights: Array<FloatArray>): String {
    if (weights.isEmpty()) return ""

    val rows = weights.size
    val cols = weights[0].size
    val totalFloats = rows * cols

    val buffer = ByteBuffer.allocate(totalFloats * 4)
    buffer.order(ByteOrder.LITTLE_ENDIAN)

    for (i in 0 until rows) {
        for (j in 0 until cols) {
            buffer.putFloat(weights[i][j])
        }
    }

    return Base64.encodeToString(buffer.array(), Base64.NO_WRAP)
}

fun decodeBase64ToFloatArray(base64String: String): FloatArray {

    val bytes = Base64.decode(base64String, Base64.DEFAULT)


    val floatBuffer = ByteBuffer.wrap(bytes)
        .order(ByteOrder.LITTLE_ENDIAN)
        .asFloatBuffer()

    val floatArray = FloatArray(floatBuffer.remaining())
    floatBuffer.get(floatArray)

    return floatArray
}

fun decodeBase64ToWeights(base64String: String, rows: Int, cols: Int): Array<FloatArray> {
    val flatArray = decodeBase64ToFloatArray(base64String)

    if (flatArray.size != rows * cols) {
        throw IllegalArgumentException("Size mismatch: Data ${flatArray.size} != Target ${rows * cols}")
    }

    return Array(rows) { rowIndex ->
        val start = rowIndex * cols
        val end = start + cols
        flatArray.sliceArray(start until end)
    }
}