package com.wasterec.app.feature.aocs_status.viewmodel

import android.app.Application
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavHostController
import com.wasterec.app.model.Destination
import com.wasterec.app.model.api_response.aocs.AOCSClientStatusResponse
import com.wasterec.app.repositories.AOCSRepository
import kotlinx.coroutines.launch


class AOCSStatusViewModel(
    application: Application,
    val context: android.content.Context,
    val navHostController: NavHostController,
) : AndroidViewModel(application = application) {

    private val aocsRepository = AOCSRepository(context)

    // --- Status tampilan ---
    var clientId by mutableStateOf("")
    var roundNumber by mutableIntStateOf(0)
    var samplingProbability by mutableFloatStateOf(0f)
    var isSelected by mutableStateOf(false)
    var weightUploaded by mutableStateOf(false)
    var roundStatus by mutableStateOf("")
    var enableAOCS by mutableStateOf(true)
    var isLoading by mutableStateOf(true)
    var errorMessage by mutableStateOf("")

    fun loadAOCSStatus() {
        viewModelScope.launch {
            isLoading.value = true
            try {
                val status: AOCSClientStatusResponse? = aocsRepository.getStatusSync()
                if (status != null) {
                    clientId.value = status.round_id ?: "-"
                    roundNumber.value = status.round_number ?: 0
                    samplingProbability.value = status.sampling_prob ?: 0f
                    isSelected.value = status.selected ?: false
                    weightUploaded.value = status.weight_uploaded
                    roundStatus.value = status.round_status
                    enableAOCS.value = status.enable_aocs
                } else {
                    errorMessage.value = "Gagal memuat status AOCS dari server."
                }
            } catch (e: Exception) {
                errorMessage.value = "Error: ${e.message}"
            } finally {
                isLoading.value = false
            }
        }
    }

    fun navigateToFinishTraining() {
        navHostController.navigate(Destination.FinishTraining)
    }

    fun getProbabilityPercent(): Int {
        return (samplingProbability * 100).toInt()
    }
}