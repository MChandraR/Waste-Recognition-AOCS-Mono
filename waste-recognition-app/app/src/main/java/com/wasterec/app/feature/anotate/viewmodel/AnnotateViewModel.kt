package com.wasterec.app.feature.anotate.viewmodel

import android.app.Application
import android.content.Context
import android.graphics.Bitmap
import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.runtime.MutableIntState
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.snapshots.SnapshotStateList
import androidx.lifecycle.AndroidViewModel
import androidx.navigation.NavHostController
import com.wasterec.app.manager.DatasetManager
import com.wasterec.app.manager.EfficientNetB0
import com.wasterec.app.model.Destination
import com.wasterec.app.model.TrainingModel
import com.wasterec.app.utils.forceSoftwareBitmap
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

class AnnotateViewModel(application : Application, val context: Context, val navHostController: NavHostController, val trainingData : SnapshotStateList<TrainingModel>, val datasetManager: MutableState<DatasetManager>): AndroidViewModel(application = application) {
    var currentAnnotateIndex : MutableState<Int> = mutableIntStateOf(0)
    var showLabelSelectionMenu : MutableState<Boolean> = mutableStateOf(false)
    var predictResult : MutableState<String> = mutableStateOf("")
    var confidentLevel : MutableState<Float> = mutableFloatStateOf(0f)
    var predictedLabel : MutableState<Int> = mutableIntStateOf(0)
    var currentBitmap : MutableState<Bitmap?> = mutableStateOf(null)
    var efficientNetB0 : EfficientNetB0? = null
    val label = arrayOf("Plastik", "Kertas", "Kaca",  "Logam", "Kardus", "Sampah")
    var isModelLoading : MutableState<Boolean> = mutableStateOf(true)
    var rightLabelCount : MutableIntState = mutableIntStateOf(0)
    var totalDataCount : MutableIntState = mutableIntStateOf(0)
    var isOnInference : MutableState<Boolean> = mutableStateOf(false)
    val isRedirected : MutableState<Boolean> = mutableStateOf(false)
    var showCancellationConfirmationDialog : MutableState<Boolean> = mutableStateOf(false)
    val localAccuracy : MutableState<Float> = mutableStateOf(0f)

    //Deklarasikan ulang semua nilai variabel
    @RequiresApi(Build.VERSION_CODES.O)
    fun reInit(){
        totalDataCount.value = datasetManager.value.getDataSize()
        isRedirected.value = false
        isOnInference.value = false
        rightLabelCount.intValue = 0
        isModelLoading.value = true
        currentBitmap.value = null
        currentAnnotateIndex.value = 0
        showLabelSelectionMenu.value = false
        predictResult.value = ""
        confidentLevel.value = 0f
        predictedLabel.value = 0
        datasetManager.value.loadData(trainingData.map { it.copy() }.toMutableList())
        currentBitmap.value = null
        val globalModelFile = File(context.filesDir, "Backbone.ptl")
        if(globalModelFile.exists()){
            println("Ada file ${globalModelFile.absolutePath}")
            efficientNetB0 = EfficientNetB0(context, "Backbone.ptl")
            this.currentBitmap.value?.let { bmp ->
                this.classifyImage(bmp)
            }
        }
        isModelLoading.value = false
    }



    fun goToPreviousData(){
        if (currentAnnotateIndex.value > 0){
            currentAnnotateIndex.value -= 1
        }
    }

    @RequiresApi(Build.VERSION_CODES.O)
    fun getAcc(){
        CoroutineScope(Dispatchers.IO).launch{
            var totalLabelCorrect = 0
            datasetManager.value.getData().forEach { trainingModel ->
                val bmp = forceSoftwareBitmap(trainingModel.Input)
                efficientNetB0?.let { efficientNetB0 ->
                        withContext(Dispatchers.IO) {
                            val output = efficientNetB0.backbonePredict(
                                bmp.copy(Bitmap.Config.ARGB_8888, false)
                            )
                            val outputIdx = output.first
                            val labelResult = label.getOrNull(outputIdx)
                            totalLabelCorrect += if(outputIdx == trainingModel.Label) 1 else 0
                        }
                    }
            }
            CoroutineScope(Dispatchers.Main).launch {
                rightLabelCount.intValue = totalLabelCorrect
                localAccuracy.value = totalLabelCorrect.toFloat() / datasetManager.value.getDataSize().toFloat()
                navHostController.navigate(
                    Destination.Preprocess)
            }

        }

    }

    fun goToNextData(){
        if ( currentAnnotateIndex.value + 1 < datasetManager.value.trainingDataset.size){
            currentAnnotateIndex.value += 1
        }
    }

    @RequiresApi(Build.VERSION_CODES.O)
    fun classifyImage(bmp : Bitmap ){
        isOnInference.value = true
        confidentLevel.value = 0f
        currentBitmap.value = bmp
        efficientNetB0?.let { efficientNetB0 ->
            CoroutineScope(Dispatchers.IO).launch{
                predictResult.value = "Loading..."
                withContext(Dispatchers.IO) {
                    val output = efficientNetB0.backbonePredict(
                        bmp.copy(Bitmap.Config.ARGB_8888, false)
                    )
                    val outputIdx = output.first
                    val labelResult = label.getOrNull(outputIdx)
                    withContext(Dispatchers.Main) {
                        isOnInference.value = false
                        predictResult.value = labelResult ?: "Unknown"
//                        println("Label : " + labelResult)
//                        println("Index Label : " + outputIdx)
                        confidentLevel.value = output.second
                        if (confidentLevel.value == 0.0f) {
                            predictResult.value = "Unknown"
                        }
                        predictedLabel.value = outputIdx
                    }
                }
            }
        }
    }

    fun getConfidentLevelString() : Float{
        return ((confidentLevel.value.times(100f)))
    }

    fun navigateBack(){
        navHostController.popBackStack()
    }
}