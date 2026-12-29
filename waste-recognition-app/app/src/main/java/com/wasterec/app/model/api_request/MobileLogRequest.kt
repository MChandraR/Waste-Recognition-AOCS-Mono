package com.wasterec.app.model.api_request

import com.google.gson.annotations.SerializedName

data class MobileLogRequest(
    @SerializedName("log_type") val logType: String,
    @SerializedName("message") val message: String,
    @SerializedName("stack_trace") val stackTrace: String? = null,
    @SerializedName("device_info") val deviceInfo: Map<String, Any>? = null,
    @SerializedName("app_version") val appVersion: String? = null,
    @SerializedName("user_id") val userId: String? = null,
    @SerializedName("screen") val screen: String? = null,
    @SerializedName("timestamp") val timestamp: Long = System.currentTimeMillis()
)
