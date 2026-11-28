from pydantic import BaseModel
class TrainingStatusResponseModel(BaseModel):
    isopen: bool
