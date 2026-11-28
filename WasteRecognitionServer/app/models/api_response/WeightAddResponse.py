from pydantic import BaseModel

class WeightAddResponse(BaseModel):
    weight_id : str
    training_id : str