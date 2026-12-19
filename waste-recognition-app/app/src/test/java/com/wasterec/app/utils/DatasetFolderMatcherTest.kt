package com.wasterec.app.utils

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DatasetFolderMatcherTest {

    @Test
    fun resolveLabelIndex_matchesIndonesianNamesWithCountsAndCaseVariations() {
        assertEquals(DatasetFolderMatcher.LABEL_PLASTIK, DatasetFolderMatcher.resolveLabelIndex("Plastik (20)"))
        assertEquals(DatasetFolderMatcher.LABEL_PLASTIK, DatasetFolderMatcher.resolveLabelIndex("PLASTIK"))
        assertEquals(DatasetFolderMatcher.LABEL_KERTAS, DatasetFolderMatcher.resolveLabelIndex("kertas (15)"))
        assertEquals(DatasetFolderMatcher.LABEL_KACA, DatasetFolderMatcher.resolveLabelIndex("KACA 12"))
        assertEquals(DatasetFolderMatcher.LABEL_LOGAM, DatasetFolderMatcher.resolveLabelIndex("Logam (18)"))
        assertEquals(DatasetFolderMatcher.LABEL_KARDUS, DatasetFolderMatcher.resolveLabelIndex("Kardus (25)"))
        assertEquals(DatasetFolderMatcher.LABEL_SAMPAH, DatasetFolderMatcher.resolveLabelIndex("Sampah (10)"))
        assertEquals(DatasetFolderMatcher.LABEL_SAMPAH, DatasetFolderMatcher.resolveLabelIndex("Lainnya (8)"))
    }

    @Test
    fun resolveLabelIndex_matchesEnglishFallbackNames() {
        assertEquals(DatasetFolderMatcher.LABEL_PLASTIK, DatasetFolderMatcher.resolveLabelIndex("plastic (20)"))
        assertEquals(DatasetFolderMatcher.LABEL_KERTAS, DatasetFolderMatcher.resolveLabelIndex("PAPER_15"))
        assertEquals(DatasetFolderMatcher.LABEL_KACA, DatasetFolderMatcher.resolveLabelIndex("Glass (12)"))
        assertEquals(DatasetFolderMatcher.LABEL_LOGAM, DatasetFolderMatcher.resolveLabelIndex("METAL (18)"))
        assertEquals(DatasetFolderMatcher.LABEL_KARDUS, DatasetFolderMatcher.resolveLabelIndex("Cardboard (25)"))
        assertEquals(DatasetFolderMatcher.LABEL_SAMPAH, DatasetFolderMatcher.resolveLabelIndex("Trash (10)"))
        assertEquals(DatasetFolderMatcher.LABEL_SAMPAH, DatasetFolderMatcher.resolveLabelIndex("other (5)"))
        assertEquals(DatasetFolderMatcher.LABEL_SAMPAH, DatasetFolderMatcher.resolveLabelIndex("Sampah/Trash (12)"))
    }

    @Test
    fun resolveLabelIndex_prioritizesSpecificLabelOverGenericWasteKeyword() {
        assertEquals(DatasetFolderMatcher.LABEL_PLASTIK, DatasetFolderMatcher.resolveLabelIndex("sampah plastik (20)"))
        assertEquals(DatasetFolderMatcher.LABEL_KACA, DatasetFolderMatcher.resolveLabelIndex("glass_waste (10)"))
    }

    @Test
    fun resolveLabelIndex_returnsNullForUnknownOrBlankFolder() {
        assertNull(DatasetFolderMatcher.resolveLabelIndex(null))
        assertNull(DatasetFolderMatcher.resolveLabelIndex(""))
        assertNull(DatasetFolderMatcher.resolveLabelIndex("   "))
        assertNull(DatasetFolderMatcher.resolveLabelIndex("random_folder"))
    }

    @Test
    fun isImageFile_validatesMimeAndExtension() {
        assertTrue(DatasetFolderMatcher.isImageFile("img1.jpg", "image/jpeg"))
        assertTrue(DatasetFolderMatcher.isImageFile("photo.PNG", null))
        assertTrue(DatasetFolderMatcher.isImageFile("sample.webp", "application/octet-stream"))
        assertFalse(DatasetFolderMatcher.isImageFile("notes.txt", "text/plain"))
        assertFalse(DatasetFolderMatcher.isImageFile(".DS_Store", null))
    }
}
