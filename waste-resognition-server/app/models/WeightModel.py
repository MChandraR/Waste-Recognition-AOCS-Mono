from pydantic import BaseModel

class WeightModel(BaseModel):
    weights: str
    bias : str