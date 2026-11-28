from pydantic import BaseModel

class ClassifierParamModel(BaseModel):
    weights : list[list[float]]
    bias : list[float]