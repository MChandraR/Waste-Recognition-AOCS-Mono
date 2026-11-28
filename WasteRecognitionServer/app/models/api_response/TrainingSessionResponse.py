from pydantic import BaseModel

class TrainingSessionResponse(BaseModel):
    session_id: str
    user_id: str
    weight_id : str
    num_data : int
    label_count : list[int]
    init_loss : float
    training_loss : list[float]
    final_loss : float
    status: str
    training_time : int
    memory_usage : list[int]
    energy_usage : list[int]
    model_version : str
    init_accuracy : float
    final_accuracy : float
    local_accuracy : float
    created_at: int