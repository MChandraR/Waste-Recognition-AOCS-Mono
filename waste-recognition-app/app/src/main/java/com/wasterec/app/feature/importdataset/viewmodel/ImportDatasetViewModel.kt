package com.wasterec.app.feature.importdataset.viewmodel

import android.app.Application
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Build
import android.provider.DocumentsContract
import android.widget.Toast
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.snapshots.SnapshotStateList
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavHostController
import com.wasterec.app.feature.importdataset.data.DatasetClass
import com.wasterec.app.manager.DatasetManager
import com.wasterec.app.model.Destination
import com.wasterec.app.model.TrainingModel
import com.wasterec.app.utils.DatasetFolderMatcher
import com.wasterec.app.utils.DirichletDistribution
import com.wasterec.app.utils.resizeWithEdgePadding
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class ImportDatasetViewModel(
    application : Application,
    val context: Context,
    val navHostController: NavHostController,
    val trainignDataset : SnapshotStateList<TrainingModel>,
    val selectedIndex : MutableState<Int>,
    val datasetManager : MutableState<DatasetManager>,
    val datasetClassList : SnapshotStateList<DatasetClass>,
    val selectedLabel : MutableState<DatasetClass>
) : AndroidViewModel(application = application) {

    var dirichletDistribution = DirichletDistribution(6, 200.0)
    var classCount : MutableList<Int> = mutableStateListOf(0,0,0,0,0,0)
    val isClassCountMeetRequirement : MutableState<Boolean> = mutableStateOf(false)
    val showCancelConfirmDialog = mutableStateOf(false)
    val isImportingFromFolder : MutableState<Boolean> = mutableStateOf(false)
    val importFolderStatus : MutableState<String> = mutableStateOf("")

    fun reInit() {
        datasetManager.value.loadData(trainignDataset.map { it.copy() }.toMutableList())
        datasetManager.value.lockTrainingDataFromPreprocessing = false

    }

    fun getTrainingDatasetCount():Int{
        return trainignDataset.size
    }

    fun getClassCount(){
        datasetManager.value.getEachLabelCount().forEachIndexed { idx, value ->
            classCount[idx] = value
        }
    }

    fun validateClassCount(){
        var isMeetMinMaxCount = true
        datasetManager.value.getEachLabelCount().forEachIndexed { idx, value ->
            println("Label ${datasetClassList[idx].className} : $value , minium : ${datasetClassList[idx].minimunCount}")
            if(value < datasetClassList[idx].minimunCount ){
                isMeetMinMaxCount = false
            }else if(value > datasetClassList[idx].maximumCount){
                isMeetMinMaxCount = false
            }
        }
        isClassCountMeetRequirement.value = isMeetMinMaxCount
    }

    fun importDatasetFromFolder(treeUri: Uri) {
        if (isImportingFromFolder.value) return

        viewModelScope.launch {
            isImportingFromFolder.value = true
            importFolderStatus.value = "Memindai folder dataset..."
            try {
                val (importedByLabel, matchedFolderCount) = withContext(Dispatchers.IO) {
                    readDatasetFromFolderTree(treeUri)
                }

                if (matchedFolderCount == 0) {
                    val msg = "Tidak ada subfolder label yang cocok (plastik/kertas/kaca/logam/kardus/sampah)."
                    importFolderStatus.value = msg
                    Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
                    return@launch
                }

                var totalImported = 0
                importedByLabel.forEach { (labelIdx, items) ->
                    if (labelIdx in 0 until datasetClassList.size) {
                        trainignDataset.removeAll { it.Label == labelIdx }
                        trainignDataset.addAll(items)
                        datasetClassList[labelIdx].currentCount = items.size
                        totalImported += items.size
                    }
                }

                reInit()
                getClassCount()
                validateClassCount()

                val msg = "Berhasil import $totalImported gambar dari $matchedFolderCount folder."
                importFolderStatus.value = msg
                Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
            } catch (e: Exception) {
                val msg = "Gagal import folder: ${e.message}"
                importFolderStatus.value = msg
                Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
            } finally {
                isImportingFromFolder.value = false
            }
        }
    }

    private fun readDatasetFromFolderTree(treeUri: Uri): Pair<Map<Int, List<TrainingModel>>, Int> {
        val resolver = context.contentResolver
        val treeDocId = DocumentsContract.getTreeDocumentId(treeUri)
        val rootChildrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, treeDocId)

        val projection = arrayOf(
            DocumentsContract.Document.COLUMN_DOCUMENT_ID,
            DocumentsContract.Document.COLUMN_DISPLAY_NAME,
            DocumentsContract.Document.COLUMN_MIME_TYPE
        )

        val matchedFolders = mutableListOf<Pair<String, Int>>()
        resolver.query(rootChildrenUri, projection, null, null, null)?.use { cursor ->
            val idCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
            val nameCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            val mimeCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)

            while (cursor.moveToNext()) {
                val docId = cursor.getString(idCol)
                val name = cursor.getString(nameCol)
                val mime = cursor.getString(mimeCol)

                if (mime == DocumentsContract.Document.MIME_TYPE_DIR) {
                    val labelIndex = DatasetFolderMatcher.resolveLabelIndex(name)
                    if (labelIndex != null) {
                        matchedFolders.add(docId to labelIndex)
                    }
                }
            }
        }

        val resultByLabel = mutableMapOf<Int, MutableList<TrainingModel>>()
        for ((folderDocId, labelIndex) in matchedFolders) {
            val folderChildrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, folderDocId)
            val labelItems = resultByLabel.getOrPut(labelIndex) { mutableListOf() }

            resolver.query(folderChildrenUri, projection, null, null, null)?.use { cursor ->
                val idCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
                val nameCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
                val mimeCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)

                while (cursor.moveToNext()) {
                    val fileDocId = cursor.getString(idCol)
                    val fileName = cursor.getString(nameCol)
                    val fileMime = cursor.getString(mimeCol)

                    if (fileMime == DocumentsContract.Document.MIME_TYPE_DIR) continue
                    if (!DatasetFolderMatcher.isImageFile(fileName, fileMime)) continue

                    val fileUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, fileDocId)
                    val decoded = decodeSampledBitmap(fileUri, targetSize = 224) ?: continue
                    val processed = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        resizeWithEdgePadding(decoded)
                    } else {
                        Bitmap.createScaledBitmap(decoded, 224, 224, true)
                    }
                    if (processed !== decoded && !decoded.isRecycled) {
                        decoded.recycle()
                    }
                    labelItems.add(TrainingModel(processed, labelIndex))
                }
            }
        }

        return Pair(resultByLabel, matchedFolders.size)
    }

    private fun decodeSampledBitmap(uri: Uri, targetSize: Int): Bitmap? {
        return try {
            val resolver = context.contentResolver
            val boundsOptions = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            resolver.openInputStream(uri)?.use { stream ->
                BitmapFactory.decodeStream(stream, null, boundsOptions)
            }

            var inSampleSize = 1
            val maxDim = maxOf(boundsOptions.outWidth, boundsOptions.outHeight)
            if (maxDim > targetSize * 2) {
                while ((maxDim / inSampleSize) > targetSize * 2) {
                    inSampleSize *= 2
                }
            }

            val decodeOptions = BitmapFactory.Options().apply {
                this.inSampleSize = inSampleSize
                inPreferredConfig = Bitmap.Config.ARGB_8888
            }
            resolver.openInputStream(uri)?.use { stream ->
                BitmapFactory.decodeStream(stream, null, decodeOptions)
            }
        } catch (e: Exception) {
            println("Gagal decode gambar $uri: ${e.message}")
            null
        }
    }

    fun resetState(){
        isClassCountMeetRequirement.value = false
    }

    fun confirmTrainingCancellation(){
        navigateToHome()
        showCancelConfirmDialog.value = false
    }

    fun cancelTrainingCancellation(){
        showCancelConfirmDialog.value = false
    }

    fun navigateToHome() {
        navHostController.navigate(Destination.Home) {
            // Pop semua rute di atas Home, tapi Home-nya sendiri tidak ikut dihapus (inclusive = false)
            popUpTo(Destination.Home) {
                inclusive = false
            }
            launchSingleTop = true
        }
    }

}