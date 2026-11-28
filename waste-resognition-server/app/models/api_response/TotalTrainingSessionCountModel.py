from pydantic import BaseModel

class TotalTrainingSessionCountModel(BaseModel):
    total_pending : int
    total_trained : int