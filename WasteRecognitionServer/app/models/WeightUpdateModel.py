from pydantic import BaseModel

class WeightUpdateModel(BaseModel):
    num_sample: int
    label_count : list[int]
    weights: str
    bias : str
    init_loss : float
    final_loss : float
    training_loss : list[float]
    training_time : int
    memory_usage : list[int]
    energy_usage : list[int]
    init_accuracy : float
    final_accuracy : float
    local_accuracy : float
    learning_rate : float


