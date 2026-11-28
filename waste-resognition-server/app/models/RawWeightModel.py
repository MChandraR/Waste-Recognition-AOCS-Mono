from pydantic import BaseModel

class RawWeightModel(BaseModel):
    weights: list[list[float]]
    bias : list[float]