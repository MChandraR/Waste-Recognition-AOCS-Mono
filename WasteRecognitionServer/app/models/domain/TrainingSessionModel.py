from pydantic import BaseModel

from app.utils.DateTimeUtil import get_current_timestamp

class TrainingSessionModel(BaseModel):
    session_id: str
    user_id: str
    weight_id : str
    num_data : int
    label_count : list[int]
    init_loss : float
    training_loss : list[float]
    final_loss : float
    created_at: str
    status: str
    memory_usage : list[int]
    training_time : int
    energy_usage : list[int]
    model_version : str = "-"
    init_accuracy : float
    final_accuracy : float
    local_accuracy : float
    created_at : int = get_current_timestamp()