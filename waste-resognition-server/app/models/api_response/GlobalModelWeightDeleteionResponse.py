from pydantic import BaseModel

class GlobalModelWeightDeletionResponse(BaseModel):
    id : str
    deleted_count : int