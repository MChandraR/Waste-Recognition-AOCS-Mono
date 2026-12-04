package com.wasterec.app.services

import com.wasterec.app.model.api_request.AOCSNormRequest
import com.wasterec.app.model.api_response.ResponseBody
import com.wasterec.app.model.api_response.aocs.AOCSClientStatusResponse
import com.wasterec.app.model.api_response.aocs.AOCSNormSubmitResponse
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST

interface AOCSService {
    @POST("aocs/norm")
    suspend fun submitNorm(
        @Body request: AOCSNormRequest
    ): Response<ResponseBody<AOCSNormSubmitResponse>>

    @GET("aocs/status")
    suspend fun getStatus(): Response<ResponseBody<AOCSClientStatusResponse>>
}
