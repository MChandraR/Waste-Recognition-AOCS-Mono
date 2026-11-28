package com.wasterec.app.model.api_response.training

data class TrainingDataResponse(
    val session_id : String,
    val user_id : String,
    val weight_id : String,
    val num_data : Int,
    val label_count : List<Int>,
    val init_loss : Float,
    val training_loss : List<Float>,
    val final_loss : Float,
    val created_at : Long,
    val status : String,
    val memory_usage : List<Int>,
    val training_time : Int,
    val energy_usage : List<Int>,
    val model_version : String,
    val init_accuracy : Float,
    val final_accuracy : Float,
    val local_accuracy : Float,
)
