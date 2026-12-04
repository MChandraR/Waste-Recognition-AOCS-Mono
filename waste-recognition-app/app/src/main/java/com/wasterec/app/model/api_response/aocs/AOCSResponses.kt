package com.wasterec.app.model.api_response.aocs

data class AOCSNormSubmitResponse(
    val round_id: String,
    val round_number: Int,
    val round_status: String,
    val norm_submitted: Boolean = true,
    val selected: Boolean? = null,
    val sampling_prob: Float? = null,
    val client_weight: Float? = null,
    val submitted_norm_count: Int = 0,
    val target_participant_count: Int = 0
)

data class AOCSClientStatusResponse(
    val round_id: String? = null,
    val round_number: Int? = null,
    val round_status: String = "no_active_round",
    val enable_aocs: Boolean = true,
    val norm_submitted: Boolean = false,
    val selected: Boolean? = null,
    val sampling_prob: Float? = null,
    val client_weight: Float? = null,
    val weight_uploaded: Boolean = false,
    val expected_batch_size: Int? = null,
    val submitted_norm_count: Int = 0,
    val target_participant_count: Int = 0
)
