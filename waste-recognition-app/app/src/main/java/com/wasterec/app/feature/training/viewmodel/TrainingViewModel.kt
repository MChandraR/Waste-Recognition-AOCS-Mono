package com.wasterec.app.feature.training.viewmodel

import android.app.Application
import android.content.Context
import android.graphics.Bitmap
import android.os.BatteryManager
import android.os.Build
import android.widget.Toast
import androidx.annotation.RequiresApi
import androidx.compose.runtime.MutableIntState
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.application
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavHostController
import com.patrykandpatrick.vico.core.cartesian.data.CartesianChartModelProducer
import com.patrykandpatrick.vico.core.cartesian.data.lineSeries
import com.wasterec.app.feature.anotate.viewmodel.AnnotateViewModel
import com.wasterec.app.helper.InternalServerErrorException
import com.wasterec.app.helper.NoConnectivityException
import com.wasterec.app.manager.ClassifierWeightFileManager
import com.wasterec.app.manager.DatasetManager
import com.wasterec.app.manager.EfficientNetB0
import com.wasterec.app.manager.FileManager
import com.wasterec.app.manager.JsonFileManager
import com.wasterec.app.manager.TrainingWorkerManager
import com.wasterec.app.model.ClassifierWeightModel
import com.wasterec.app.model.Destination
import com.wasterec.app.model.ModelConfiguration
import com.wasterec.app.model.api_request.AOCSNormRequest
import com.wasterec.app.model.globalmodel.GlobalWeightModel
import com.wasterec.app.repositories.AOCSRepository
import com.wasterec.app.repositories.DatasetUploadRepository
import com.wasterec.app.repositories.GlobalModelRepository
import com.wasterec.app.services.SharedPreferenceService
import com.wasterec.app.utils.encodeWeightsToBase64
import com.wasterec.app.utils.floatArrayToBase64
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.util.Locale
import kotlin.math.abs

class TrainingViewModel(
    val app: Application,
    val navHostController: NavHostController,
    val annotateViewModel: AnnotateViewModel,
    val datasetManager: MutableState<DatasetManager>
) : AndroidViewModel(app) {
    var efficientNetB0: EfficientNetB0? = null
    val modelProducer: MutableState<CartesianChartModelProducer> = mutableStateOf(
        CartesianChartModelProducer()
    )
    var currentEpoch: MutableState<Int> = mutableIntStateOf(0)
    var currentLoss: MutableState<Float> = mutableFloatStateOf(0f)
    val lossList = mutableStateListOf<Float>()
    val backgroundLossList = mutableStateListOf<Float>()
    val classifierWeightFileManager: ClassifierWeightFileManager = ClassifierWeightFileManager(app.baseContext)
    val totalDatasetCount: MutableIntState = mutableIntStateOf(0)
    val datasetRepository: DatasetUploadRepository = DatasetUploadRepository(app.baseContext) { handleAPIException(it) }
    val fileManager: FileManager = FileManager(app.baseContext)
    val totalLabelCount: MutableList<Int> = mutableListOf(0, 0, 0, 0, 0, 0)
    val label = arrayOf("Plastik", "Kertas", "Kaca", "Logam", "Kardus", "Sampah")
    val modelAccuracy = mutableIntStateOf(0)
    val globalModelRepository = GlobalModelRepository(app.baseContext) { handleExceptionAPI() }
    val aocsRepository = AOCSRepository(app.baseContext)
    val sharedPreferenceService = SharedPreferenceService(app.baseContext)
    var isTraining = mutableStateOf(false)
    var aocsStatusMessage: MutableState<String> = mutableStateOf("")
    var listOfPendingTrainingData = mutableListOf<GlobalWeightModel>()

    var modelConfig = mutableStateOf(
        ModelConfiguration(
            learningRate = 0.01f,
            epoch = 5,
            batchSize = 16
        )
    )

    fun splitTrainingData() {
        annotateViewModel.datasetManager
    }

    fun getModelAccuracy(): Int {
        val total = annotateViewModel.totalDataCount.intValue
        if (total <= 0) return 0
        val accuracy = annotateViewModel.rightLabelCount.intValue.toFloat() / total.toFloat()
        return (accuracy * 100).toInt()
    }

    @RequiresApi(Build.VERSION_CODES.O)
    fun reInit(): Boolean {
        if (!TrainingWorkerManager.canStartNewTraining()) {
            isTraining.value = TrainingWorkerManager.isTrainingRunning()
            return false
        }

        val started = TrainingWorkerManager.startTrainingIfIdle {
            try {
                withContext(Dispatchers.Main) {
                    isTraining.value = true
                    currentEpoch.value = 0
                    aocsStatusMessage.value = ""
                    listOfPendingTrainingData.clear()
                    backgroundLossList.clear()
                    lossList.clear()
                    modelProducer.value = CartesianChartModelProducer()
                    modelAccuracy.intValue = getModelAccuracy()
                    totalDatasetCount.intValue = datasetManager.value.getDataSize()
                    datasetManager.value.getEachLabelCount().forEachIndexed { idx, value ->
                        totalLabelCount[idx] = value
                    }
                }

                val backboneModelFile = File(app.baseContext.filesDir, "Backbone.ptl")
                if (backboneModelFile.exists()) {
                    efficientNetB0 = EfficientNetB0(app.baseContext, "Backbone.ptl")
                }

                val newClassifierParam: ClassifierWeightModel? = classifierWeightFileManager.loadClassifierParamFromFile()
                newClassifierParam?.let { newParam ->
                    efficientNetB0?.setClassifierWeightAndBias(newParam.weights, newParam.bias)
                }
                startLocalTraining()
                modelProducer.value.runTransaction { }
            } catch (e: Exception) {
                println("Error dalam global training worker: ${e.message}")
                updateAOCSMessage("Terjadi kesalahan saat training: ${e.message}")
            } finally {
                datasetManager.value.lockTrainingDataFromPreprocessing = false
                withContext(Dispatchers.Main) {
                    isTraining.value = false
                }
            }
        }

        if (started) {
            isTraining.value = true
        }
        return started
    }

    fun savePendingTrainingData(globalWeight: List<GlobalWeightModel>) {
        viewModelScope.launch {
            val jsonFileManager = JsonFileManager<MutableList<GlobalWeightModel>>(
                app.baseContext,
                "PendingTrainingData.json"
            )

            val pendingList: MutableList<GlobalWeightModel> =
                jsonFileManager.loadJsonFile<MutableList<GlobalWeightModel>>() ?: mutableListOf()

            pendingList.addAll(globalWeight)
            jsonFileManager.saveJsonFiles(pendingList)
            pendingList.clear()
        }
    }

    fun storeUnSentDataset() {
        println("Menyimpan dataset ke offline folder")
        val dataset: List<Bitmap> = annotateViewModel.datasetManager.value.getData().map { it.Input }
        dataset.toList().chunked(25).forEachIndexed { idx, data ->
            fileManager.convertBitmapToZipFile(
                data,
                File(app.baseContext.dataDir, "dataset/${System.currentTimeMillis()}_${idx}.zip")
            )
        }
    }

    fun handleAPIException(e: Exception) {
        when (e) {
            is InternalServerErrorException -> storeUnSentDataset()
            is NoConnectivityException -> storeUnSentDataset()
            else -> {}
        }
    }

    fun updateLossChartData() {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                modelProducer.value.runTransaction {
                    lineSeries {
                        series(
                            x = lossList.indices.toList(),
                            y = lossList
                        )
                    }
                }
            } catch (e: Exception) {
                println("Error updating chart data : ${e.message}")
            }
        }
    }

    fun clearTrainingData() {
        annotateViewModel.datasetManager.value.clearAlLData()
        annotateViewModel.trainingData.clear()
    }

    fun navigateToFinishTrainingView() {
        clearTrainingData()
        navHostController.navigate(Destination.FinishTraining)
    }

    fun clearNavigationPathToHome() {
        if (!isTraining.value && !TrainingWorkerManager.isTrainingRunning()) {
            TrainingWorkerManager.resetSessionForNextTraining()
            CoroutineScope(Dispatchers.Main).launch {
                navHostController.navigate(Destination.Home) {
                    popUpTo(Destination.Home) {
                        inclusive = true
                    }
                    launchSingleTop = true
                }
            }
        } else {
            Toast.makeText(app.baseContext, "Harap tunggu proses training selesai", Toast.LENGTH_LONG).show()
        }
    }

    @RequiresApi(Build.VERSION_CODES.O)
    suspend fun startLocalTraining() {
        withContext(Dispatchers.Main) {
            isTraining.value = true
            aocsStatusMessage.value = "Menjalankan training lokal..."
        }
        val startTrainingTime = System.currentTimeMillis()
        datasetManager.value.lockTrainingDataFromPreprocessing = true
        val batteryManager = application.baseContext.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val energyUsageStart = batteryManager.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER)
        val listOfMemoryUsage = mutableListOf<Long>()
        val listOfEnergyUsage = mutableListOf<Long>()

        efficientNetB0?.loadClassifierParams {
            efficientNetB0?.setClassifierWeight(it.first)
            efficientNetB0?.setClassifierBias(it.second)
        }

        // Snapshot parameter global x^k sebelum local SGD untuk menghitung delta Δy_i^k = x^k - y_{i,R}^k
        val initWeightsSnapshot = efficientNetB0?.snapshotClassifierWeights()
        val initBiasSnapshot = efficientNetB0?.snapshotClassifierBias()

        val dataset = Pair(datasetManager.value.getTrainingData(), datasetManager.value.getValidationData())

        val evaluate = efficientNetB0?.evaluate(dataset.second)
        val initLoss = evaluate?.second ?: 0f
        val initAccuracy = evaluate?.first ?: 0f

        println("Total Data Training : ${dataset.first.size} (TARGET: ${datasetManager.value.getDataSize()})")
        println("Total Data Validasi : ${dataset.second.size}")

        var finishedPayload: Pair<Int, Map<String, Any>?>? = null

        efficientNetB0?.train(
            config = modelConfig.value,
            dataset = dataset.first,
            onProgressUpdate = { epoch, loss ->
                val currentMemory = Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()
                listOfMemoryUsage.add(currentMemory)
                val currentEnergyUsage = batteryManager.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER)
                listOfEnergyUsage.add(abs(currentEnergyUsage - energyUsageStart))
                backgroundLossList.add(loss)

                viewModelScope.launch {
                    currentEpoch.value = epoch + 1
                    currentLoss.value = loss
                    if (!loss.isNaN()) {
                        lossList.add(loss)
                        updateLossChartData()
                    }
                }
            },
            onFinished = { completedEpochs, data ->
                finishedPayload = Pair(completedEpochs, data)
            }
        )

        val result = finishedPayload ?: return
        val completedEpochs = result.first
        val data = result.second

        datasetManager.value.lockTrainingDataFromPreprocessing = false
        withContext(Dispatchers.Main) {
            modelConfig.value.epoch = completedEpochs
            currentEpoch.value = completedEpochs
        }

        val finalEvaluation = efficientNetB0?.evaluate(dataset.second)
        val finalLoss = finalEvaluation?.second ?: 0f
        val finalAccuracy = finalEvaluation?.first ?: 0f
        val endTrainingTime = System.currentTimeMillis()
        val trainingDuration = endTrainingTime - startTrainingTime

        val finalWeights = data?.get("weights") as Array<FloatArray>
        val finalBias = data.getValue("bias") as FloatArray

        // Hitung L2-norm update delta ||Δy_i^k||_2
        val updateNorm = if (initWeightsSnapshot != null && initBiasSnapshot != null) {
            efficientNetB0?.computeUpdateNorm(
                initWeights = initWeightsSnapshot,
                initBias = initBiasSnapshot,
                finalWeights = finalWeights,
                finalBias = finalBias
            ) ?: 0f
        } else {
            0f
        }

        executeAOCSOrDirectUpload(
            finalWeights = finalWeights,
            finalBias = finalBias,
            updateNorm = updateNorm,
            initLoss = initLoss,
            finalLoss = finalLoss,
            initAccuracy = initAccuracy,
            finalAccuracy = finalAccuracy,
            trainingDuration = trainingDuration,
            memoryUsage = listOfMemoryUsage.toList(),
            energyUsage = listOfEnergyUsage.toList()
        )
    }

    private suspend fun executeAOCSOrDirectUpload(
        finalWeights: Array<FloatArray>,
        finalBias: FloatArray,
        updateNorm: Float,
        initLoss: Float,
        finalLoss: Float,
        initAccuracy: Float,
        finalAccuracy: Float,
        trainingDuration: Long,
        memoryUsage: List<Long>,
        energyUsage: List<Long>
    ) {
        val numSample = annotateViewModel.datasetManager.value.getDataSize()
        val labelCount = annotateViewModel.datasetManager.value.getEachLabelCount()
        val modelVersion = sharedPreferenceService.getStringValue("model_version") ?: "-"

        // Cek apakah server mengaktifkan AOCS
        val preStatus = try {
            aocsRepository.getStatusSync()
        } catch (e: Exception) {
            null
        }

        if (preStatus != null && !preStatus.enable_aocs) {
            // Mode Standard FedAvg (fallback backward-compatible)
            uploadFullWeights(
                numSample = numSample,
                labelCount = labelCount,
                finalWeights = finalWeights,
                finalBias = finalBias,
                initLoss = initLoss,
                finalLoss = finalLoss,
                initAccuracy = initAccuracy,
                finalAccuracy = finalAccuracy,
                trainingDuration = trainingDuration,
                memoryUsage = memoryUsage,
                energyUsage = energyUsage,
                roundId = null,
                samplingProb = null,
                clientWeight = null,
                updateNorm = updateNorm
            )
            return
        }

        // Tahap 1 AOCS: Kirim norm update saja (1 float + metadata ringan)
        updateAOCSMessage(
            String.format(Locale.US, "Mengirim norm update AOCS (||Δy||=%.4f)...", updateNorm)
        )

        val normResponse = try {
            aocsRepository.submitNormSync(
                AOCSNormRequest(
                    num_sample = numSample,
                    update_norm = updateNorm,
                    model_version = modelVersion,
                    label_count = labelCount,
                    init_loss = initLoss,
                    final_loss = finalLoss,
                    training_loss = backgroundLossList.toList(),
                    training_time = trainingDuration,
                    memory_usage = memoryUsage,
                    energy_usage = energyUsage,
                    init_accuracy = initAccuracy,
                    final_accuracy = finalAccuracy,
                    local_accuracy = annotateViewModel.localAccuracy.value,
                    learning_rate = modelConfig.value.learningRate
                )
            )
        } catch (e: Exception) {
            println("Gagal mengirim norm AOCS: ${e.message}")
            null
        }

        if (normResponse == null) {
            updateAOCSMessage("Gagal mengirim norm AOCS, beralih ke unggah langsung...")
            uploadFullWeights(
                numSample = numSample,
                labelCount = labelCount,
                finalWeights = finalWeights,
                finalBias = finalBias,
                initLoss = initLoss,
                finalLoss = finalLoss,
                initAccuracy = initAccuracy,
                finalAccuracy = finalAccuracy,
                trainingDuration = trainingDuration,
                memoryUsage = memoryUsage,
                energyUsage = energyUsage,
                roundId = null,
                samplingProb = null,
                clientWeight = null,
                updateNorm = updateNorm
            )
            return
        }

        var selected: Boolean? = normResponse.selected
        var samplingProb: Float? = normResponse.sampling_prob
        var clientWeight: Float? = normResponse.client_weight
        val roundId: String = normResponse.round_id

        // Tahap 2 AOCS: Polling status seleksi jika server masih menunggu norm client lain
        var pollAttempt = 0
        val maxPollAttempts = 30
        while (selected == null && pollAttempt < maxPollAttempts) {
            pollAttempt++
            updateAOCSMessage(
                "Menunggu seleksi AOCS round #${normResponse.round_number} " +
                    "(${normResponse.submitted_norm_count}/${normResponse.target_participant_count} client)..."
            )
            delay(2000L)
            val status = try {
                aocsRepository.getStatusSync()
            } catch (e: Exception) {
                null
            }
            if (status != null && status.round_id == roundId && status.selected != null) {
                selected = status.selected
                samplingProb = status.sampling_prob
                clientWeight = status.client_weight
                break
            }
        }

        // Tahap 3 AOCS: Tetap unggah bobot penuh apa pun status AOCS (true / false / null)
        when (selected) {
            true -> {
                updateAOCSMessage(
                    String.format(
                        Locale.US,
                        "Terpilih AOCS (p=%.2f) — mengunggah bobot classifier...",
                        samplingProb ?: 1f
                    )
                )
            }
            false -> {
                updateAOCSMessage(
                    String.format(
                        Locale.US,
                        "Tidak terpilih AOCS (p=%.2f) — tetap mengunggah bobot classifier...",
                        samplingProb ?: 0f
                    )
                )
            }
            null -> {
                updateAOCSMessage(
                    "Status AOCS round #${normResponse.round_number} masih pending — tetap mengunggah bobot classifier..."
                )
            }
        }
        uploadFullWeights(
            numSample = numSample,
            labelCount = labelCount,
            finalWeights = finalWeights,
            finalBias = finalBias,
            initLoss = initLoss,
            finalLoss = finalLoss,
            initAccuracy = initAccuracy,
            finalAccuracy = finalAccuracy,
            trainingDuration = trainingDuration,
            memoryUsage = memoryUsage,
            energyUsage = energyUsage,
            roundId = roundId,
            samplingProb = samplingProb,
            clientWeight = clientWeight,
            updateNorm = updateNorm
        )
    }

    private suspend fun uploadFullWeights(
        numSample: Int,
        labelCount: IntArray,
        finalWeights: Array<FloatArray>,
        finalBias: FloatArray,
        initLoss: Float,
        finalLoss: Float,
        initAccuracy: Float,
        finalAccuracy: Float,
        trainingDuration: Long,
        memoryUsage: List<Long>,
        energyUsage: List<Long>,
        roundId: String?,
        samplingProb: Float?,
        clientWeight: Float?,
        updateNorm: Float?
    ) {
        println("SENDING CLASSIFIER WEIGHT (roundId=$roundId, p=$samplingProb, w=$clientWeight)")
        val newGlobalWeight = GlobalWeightModel(
            num_sample = numSample,
            label_count = labelCount,
            weights = encodeWeightsToBase64(finalWeights),
            bias = floatArrayToBase64(finalBias),
            init_loss = initLoss,
            training_loss = backgroundLossList.toList(),
            final_loss = finalLoss,
            training_time = trainingDuration,
            learning_rate = modelConfig.value.learningRate,
            memory_usage = memoryUsage,
            energy_usage = energyUsage,
            init_accuracy = initAccuracy,
            final_accuracy = finalAccuracy,
            local_accuracy = annotateViewModel.localAccuracy.value,
            round_id = roundId,
            sampling_prob = samplingProb,
            client_weight = clientWeight,
            update_norm = updateNorm
        )

        withContext(Dispatchers.Main) {
            listOfPendingTrainingData.add(newGlobalWeight)
        }
        val uploadDone = CompletableDeferred<Unit>()
        globalModelRepository.uploadModelWeight(
            globalWeightModel = newGlobalWeight,
            onFailed = {
                println("Gagal mengupload param training")
                updateAOCSMessage("Gagal mengunggah bobot ke server.")
                isTraining.value = false
                uploadDone.complete(Unit)
            },
            onSuccess = {
                println("Berhasil mengunggah training data ke server !!")
                updateAOCSMessage("Bobot berhasil diunggah ke server.")
                isTraining.value = false
                uploadDone.complete(Unit)
            }
        )
        uploadDone.await()
    }

    private fun updateAOCSMessage(message: String) {
        CoroutineScope(Dispatchers.Main).launch {
            aocsStatusMessage.value = message
        }
    }

    fun handleExceptionAPI() {
        savePendingTrainingData(listOfPendingTrainingData)
    }
}
