from pydantic import BaseModel

class WeightEntryModel(BaseModel):
    id : str
    num_data: int
    label_count : list[int]
    weights: str
    bias : str
    created_at : str
    status : str