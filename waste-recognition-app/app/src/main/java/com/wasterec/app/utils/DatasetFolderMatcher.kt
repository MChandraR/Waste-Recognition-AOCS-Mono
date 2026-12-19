package com.wasterec.app.utils

import java.util.Locale

/**
 * Resolves a dataset subfolder name into the corresponding label index (0..5)
 * matching [com.wasterec.app.MainActivity] datasetClassList order:
 * 0 = Plastik, 1 = Kertas, 2 = Kaca, 3 = Logam, 4 = Kardus, 5 = Sampah.
 *
 * Uses lowercase normalization and wildcard (substring) matching with both
 * Indonesian and English fallback names (e.g., "Plastik (20)", "GLASS_15",
 * "Kardus (10)", "Sampah/Trash (12)", "Lainnya (5)").
 */
object DatasetFolderMatcher {

    const val LABEL_PLASTIK = 0
    const val LABEL_KERTAS = 1
    const val LABEL_KACA = 2
    const val LABEL_LOGAM = 3
    const val LABEL_KARDUS = 4
    const val LABEL_SAMPAH = 5

    private val labelRules: List<Pair<Int, List<String>>> = listOf(
        LABEL_PLASTIK to listOf("plastik", "plastic"),
        LABEL_KERTAS to listOf("kertas", "paper"),
        LABEL_KACA to listOf("kaca", "glass"),
        LABEL_LOGAM to listOf("logam", "metal", "besi"),
        LABEL_KARDUS to listOf("kardus", "cardboard", "karton"),
        LABEL_SAMPAH to listOf("sampah", "trash", "lainnya", "other", "garbage", "waste")
    )

    private val imageExtensions = setOf("jpg", "jpeg", "png", "webp", "bmp")

    fun resolveLabelIndex(folderName: String?): Int? {
        if (folderName.isNullOrBlank()) return null
        val normalized = folderName.trim().lowercase(Locale.ROOT)
        for ((labelIndex, keywords) in labelRules) {
            if (keywords.any { keyword -> normalized.contains(keyword) }) {
                return labelIndex
            }
        }
        return null
    }

    fun isImageFile(displayName: String?, mimeType: String?): Boolean {
        if (!mimeType.isNullOrBlank() && mimeType.lowercase(Locale.ROOT).startsWith("image/")) {
            return true
        }
        if (displayName.isNullOrBlank()) return false
        val ext = displayName.substringAfterLast('.', "").lowercase(Locale.ROOT)
        return ext in imageExtensions
    }
}
