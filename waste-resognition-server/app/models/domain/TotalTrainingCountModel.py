from pydantic import BaseModel

class TotalTrainingCountModel(BaseModel):
    total_pending : int
    total_trained : int