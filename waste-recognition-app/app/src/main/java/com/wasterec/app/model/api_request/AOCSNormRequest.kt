package com.wasterec.app.model.api_request

data class AOCSNormRequest(
    val num_sample: Int,
    val update_norm: Float,
    val model_version: String = "-",
    val label_count: IntArray = intArrayOf(),
    val init_loss: Float = 0f,
    val final_loss: Float = 0f,
    val training_loss: List<Float> = emptyList(),
    val training_time: Long = 0L,
    val memory_usage: List<Long> = emptyList(),
    val energy_usage: List<Long> = emptyList(),
    val init_accuracy: Float = 0f,
    val final_accuracy: Float = 0f,
    val local_accuracy: Float = 0f,
    val learning_rate: Float = 0.001f
)
