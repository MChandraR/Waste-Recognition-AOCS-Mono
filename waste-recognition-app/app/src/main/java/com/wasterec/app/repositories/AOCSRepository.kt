package com.wasterec.app.repositories

import android.content.Context
import com.wasterec.app.model.api_request.AOCSNormRequest
import com.wasterec.app.model.api_response.aocs.AOCSClientStatusResponse
import com.wasterec.app.model.api_response.aocs.AOCSNormSubmitResponse
import com.wasterec.app.services.AOCSService
import com.wasterec.app.services.ApiService
import com.wasterec.app.services.SharedPreferenceService
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class AOCSRepository(
    val context: Context? = null,
    val onException: (exception: Exception) -> Unit = {}
) : ApiService() {

    private fun getAOCSService(request: suspend (service: AOCSService) -> Unit) {
        context?.let {
            val authToken = SharedPreferenceService(it).getStringValue("authToken")
            authToken?.let { token -> addAuthorizationBerer(token) }
        }
        this.retrofit?.create(AOCSService::class.java)?.let { service ->
            CoroutineScope(Dispatchers.IO).launch {
                try {
                    request(service)
                } catch (e: Exception) {
                    onException(e)
                    println("AOCSRepository Exception: ${e.message}")
                }
            }
        }
    }

    suspend fun submitNormSync(request: AOCSNormRequest): AOCSNormSubmitResponse? {
        context?.let {
            val authToken = SharedPreferenceService(it).getStringValue("authToken")
            authToken?.let { token -> addAuthorizationBerer(token) }
        }
        val service = this.retrofit?.create(AOCSService::class.java) ?: return null
        val response = service.submitNorm(request)
        return if (response.isSuccessful) response.body()?.data else null
    }

    suspend fun getStatusSync(): AOCSClientStatusResponse? {
        context?.let {
            val authToken = SharedPreferenceService(it).getStringValue("authToken")
            authToken?.let { token -> addAuthorizationBerer(token) }
        }
        val service = this.retrofit?.create(AOCSService::class.java) ?: return null
        val response = service.getStatus()
        return if (response.isSuccessful) response.body()?.data else null
    }

    fun submitNorm(
        request: AOCSNormRequest,
        onSuccess: (AOCSNormSubmitResponse?) -> Unit = {},
        onFailed: (String) -> Unit = {}
    ) {
        getAOCSService { service ->
            val response = service.submitNorm(request)
            if (response.isSuccessful) {
                onSuccess(response.body()?.data)
            } else {
                onFailed(response.errorBody()?.string() ?: "Failed to submit AOCS norm")
            }
        }
    }

    fun getStatus(
        onSuccess: (AOCSClientStatusResponse?) -> Unit = {},
        onFailed: (String) -> Unit = {}
    ) {
        getAOCSService { service ->
            val response = service.getStatus()
            if (response.isSuccessful) {
                onSuccess(response.body()?.data)
            } else {
                onFailed(response.errorBody()?.string() ?: "Failed to fetch AOCS status")
            }
        }
    }
}
