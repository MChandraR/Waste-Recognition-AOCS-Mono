package com.wasterec.app.manager

import android.graphics.Bitmap
import android.os.Build
import androidx.annotation.RequiresApi
import com.wasterec.app.model.DataTypeModel
import com.wasterec.app.model.TrainingModel
import com.wasterec.app.utils.applyRandomCrop
import com.wasterec.app.utils.flipHorizontal
import com.wasterec.app.utils.flipVertical
import com.wasterec.app.utils.forceSoftwareBitmap
import com.wasterec.app.utils.resizeWithEdgePadding
import com.wasterec.app.utils.rotateBitmap
import kotlin.random.Random

class DatasetManager (
    var trainingDataset : MutableList<TrainingModel>
){
    private var validationData: MutableList<TrainingModel> = mutableListOf()

    var lockTrainingDataFromPreprocessing = false
    var resizedCount = 0
    var rotatedCount = 0
    var horizontallyFlippedCount = 0
    var verticallyFlippedCount = 0
    var randomCropCount = 0

    fun loadData(trainingData : MutableList<TrainingModel>){
        this.trainingDataset.clear()
        this.validationData.clear()
        this.trainingDataset = trainingData
    }

    fun clearAlLData(){
        this.trainingDataset = mutableListOf()
        this.validationData = mutableListOf()
    }

    fun getTrainingData() : MutableList<TrainingModel>{
        return this.trainingDataset
    }

    fun getValidationData(): MutableList<TrainingModel> {
        return this.validationData
    }

    fun splitDataTrainingVal(ratio: Float = 0.8f): Pair<List<TrainingModel>, List<TrainingModel>> {
        val trainingList = mutableListOf<TrainingModel>()
        val valList = mutableListOf<TrainingModel>()

        val groupedByLabel = trainingDataset.groupBy { it.Label }

        groupedByLabel.forEach { (_, dataPerLabel) ->
            val shuffledData = dataPerLabel.shuffled()
            val trainCount = (shuffledData.size * ratio).toInt()

            trainingList.addAll(shuffledData.subList(0, trainCount))
            valList.addAll(shuffledData.subList(trainCount, shuffledData.size))
        }

        return Pair(trainingList.shuffled(), valList.shuffled())
    }

    fun getData() : MutableList<TrainingModel>{
        return this.trainingDataset
    }

    fun getDataSize(): Int {
        return this.trainingDataset.size + this.validationData.size
    }

    fun setLabelForImage(dataIndex : Int, labelIndex : Int){
        if(dataIndex >= 0 && dataIndex < trainingDataset.size){
            trainingDataset[dataIndex].Label = labelIndex
        }
    }

    fun getEachLabelCount(): IntArray {
        val labelOfLabelCount = IntArray(6)
        val allData = trainingDataset + validationData
        allData.forEach {
            if (it.Label in 0 until 6) {
                labelOfLabelCount[it.Label] = labelOfLabelCount[it.Label] + 1
            }
        }
        return labelOfLabelCount
    }

    fun getImageDataBitmap(index : Int) : Bitmap?{
        if(index >= 0 && index < trainingDataset.size){
            return trainingDataset[index].Input
        }
        return null
    }

    @RequiresApi(Build.VERSION_CODES.O)
    fun preProcessTrainingData(resizeImage: Boolean = false, onProgress : (progress:Float)->Unit, onResult : ((dataType : List<Int> )->Unit)? = null): DatasetManager {
        if(lockTrainingDataFromPreprocessing) {
            onProgress(1f)
            return this
        }

        // Reset hitungan counter
        resizedCount = 0
        rotatedCount = 0
        horizontallyFlippedCount = 0
        verticallyFlippedCount = 0
        randomCropCount = 0

        val finalTrainingList = mutableListOf<TrainingModel>()
        val finalValidationList = mutableListOf<TrainingModel>()

        // 1. Grouping berdasarkan label terlebih dahulu agar proporsi per label terjaga presisi 2x lipat
        val groupedByLabel = trainingDataset.groupBy { it.Label }

        var totalAugmentasiDibuat = 0
        // Hitung total augmentasi yang dibutuhkan secara keseluruhan untuk progress bar
        val totalTargetGlobal = (2 * trainingDataset.size)
        val totalValGlobal = groupedByLabel.map { (_, data) -> data.size - (data.size * 0.8f).toInt() }.sum()
        val totalAugmentasiDibutuhkanGlobal = totalTargetGlobal - totalValGlobal - (trainingDataset.size - totalValGlobal)

        groupedByLabel.forEach { (label, dataPerLabel) ->
            val totalAwalLabel = dataPerLabel.size
            val shuffledData = dataPerLabel.shuffled()

            // Split 80:20 per label
            val trainCount = (shuffledData.size * 0.8f).toInt()
            val labelTrainAsli = shuffledData.subList(0, trainCount)
            val labelValAsli = shuffledData.subList(trainCount, shuffledData.size)

            // --- PERUBAHAN DISINI: Memproses data validasi dengan hanya menggunakan Random Crop ---
            val processedLabelValAsli = labelValAsli.map { item ->
                var img = forceSoftwareBitmap(item.Input)
                val currentTypes = item.Type.toMutableList()

                // Gunakan random crop untuk menjaga kualitas data lapangan asli
                img = applyRandomCrop(img)
                currentTypes += DataTypeModel.RANDOM_CROP
                randomCropCount++

                TrainingModel(img, item.Label, currentTypes.toTypedArray())
            }
            finalValidationList.addAll(processedLabelValAsli)

            // Target per label: 2 * total awal - data val
            val targetTrainingSizeLabel = (2 * totalAwalLabel) - labelValAsli.size
            val augmentasiDibutuhkanLabel = targetTrainingSizeLabel - labelTrainAsli.size

            // Jalankan resize pada data training asli (jika diaktifkan)
            val processedLabelTrainAsli = labelTrainAsli.map { item ->
                var img = forceSoftwareBitmap(item.Input)
                val currentTypes = item.Type.toMutableList()
                if (resizeImage && !(img.width == 224 && img.height == 224)) {
                    img = resizeWithEdgePadding(img)
                    currentTypes += DataTypeModel.RESIZED
                    resizedCount++
                }
                TrainingModel(img, item.Label, currentTypes.toTypedArray())
            }
            finalTrainingList.addAll(processedLabelTrainAsli)

            // Buat augmentasi khusus untuk label ini agar jumlahnya pas berkali lipat
            if (processedLabelTrainAsli.isNotEmpty() && augmentasiDibutuhkanLabel > 0) {
                for (i in 0 until augmentasiDibutuhkanLabel) {
                    val baseItem = processedLabelTrainAsli[i % processedLabelTrainAsli.size]
                    var augmentedImg = forceSoftwareBitmap(baseItem.Input)
                    val augmentedTypes = baseItem.Type.toMutableList()

                    when (Random.nextInt(0, 4)) {
                        0 -> {
                            val angles = listOf(30f, 60f, 90f, 120f, 150f, 180f, 210f, 240f, 270f, 300f, 330f)
                            augmentedImg = rotateBitmap(augmentedImg, angles.random())
                            augmentedTypes += DataTypeModel.ROTATED
                            rotatedCount++
                        }
                        1 -> {
                            augmentedImg = flipHorizontal(augmentedImg)
                            augmentedTypes += DataTypeModel.FLIPPED_HORIZONTALLY
                            horizontallyFlippedCount++
                        }
                        2 -> {
                            augmentedImg = flipVertical(augmentedImg)
                            augmentedTypes += DataTypeModel.FLIPPED_VERTICALLY
                            verticallyFlippedCount++
                        }
                        3 -> {
                            augmentedImg = applyRandomCrop(augmentedImg)
                            augmentedTypes += DataTypeModel.RANDOM_CROP
                            randomCropCount++
                        }
                    }

                    finalTrainingList.add(TrainingModel(augmentedImg, label, augmentedTypes.toTypedArray()))

                    totalAugmentasiDibuat++
                    if (totalAugmentasiDibutuhkanGlobal > 0) {
                        onProgress(totalAugmentasiDibuat.toFloat() / totalAugmentasiDibutuhkanGlobal)
                    }
                }
            }
        }

        if (totalAugmentasiDibutuhkanGlobal <= 0) {
            onProgress(1f)
        }

        // 2. Simpan hasil akhir ke variabel global
        this.validationData = finalValidationList.toMutableList()
        this.trainingDataset = finalTrainingList.shuffled().toMutableList()

        onProgress(1f)

        // Invoke hasil count ke callback
        onResult?.invoke(listOf(resizedCount, rotatedCount, horizontallyFlippedCount, verticallyFlippedCount, randomCropCount))

        println("--- HASIL AKHIR PER LABEL ---")
        val finalTrainGrouped = this.trainingDataset.groupBy { it.Label }
        val finalValGrouped = this.validationData.groupBy { it.Label }

        groupedByLabel.keys.forEach { label ->
            val awal = groupedByLabel[label]?.size ?: 0
            val trainAkhir = finalTrainGrouped[label]?.size ?: 0
            val valAkhir = finalValGrouped[label]?.size ?: 0
            println("Label $label -> Awal: $awal, Train Akhir: $trainAkhir, Val: $valAkhir | Total (Train+Val): ${trainAkhir + valAkhir} (Harus 2x lipat dari $awal -> ${awal * 2})")
        }

        return this
    }
}