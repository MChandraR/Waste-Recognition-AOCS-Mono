package com.wasterec.app.services

import com.wasterec.app.model.api_request.MobileLogRequest
import retrofit2.Call
import retrofit2.http.Body
import retrofit2.http.POST

interface MobileLogService {
    @POST("logs/mobile")
    fun sendMobileLog(@Body request: MobileLogRequest): Call<Unit>
}
