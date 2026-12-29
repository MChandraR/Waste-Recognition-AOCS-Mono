package com.wasterec.app.repositories

import android.util.Log
import com.wasterec.app.model.api_request.MobileLogRequest
import com.wasterec.app.services.ApiService
import com.wasterec.app.services.MobileLogService
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class MobileLogRepository(
    apiService: ApiService = ApiService()
) {
    private val service: MobileLogService? = apiService.retrofit?.create(MobileLogService::class.java)

    fun sendLogSync(request: MobileLogRequest): Boolean {
        return try {
            val response = service?.sendMobileLog(request)?.execute()
            response?.isSuccessful == true
        } catch (e: Exception) {
            Log.e(TAG, "Failed to send sync mobile log: ${e.message}")
            false
        }
    }

    fun sendLogAsync(request: MobileLogRequest) {
        try {
            service?.sendMobileLog(request)?.enqueue(object : Callback<Unit> {
                override fun onResponse(call: Call<Unit>, response: Response<Unit>) {
                    if (!response.isSuccessful) {
                        Log.w(TAG, "Mobile log rejected with status ${response.code()}")
                    }
                }

                override fun onFailure(call: Call<Unit>, t: Throwable) {
                    Log.e(TAG, "Failed to send async mobile log: ${t.message}")
                }
            })
        } catch (e: Exception) {
            Log.e(TAG, "Unexpected error enqueueing mobile log: ${e.message}")
        }
    }

    companion object {
        private const val TAG = "MobileLogRepository"
    }
}
