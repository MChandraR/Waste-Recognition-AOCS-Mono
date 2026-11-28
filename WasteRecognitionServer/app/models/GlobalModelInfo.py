from typing import Annotated, Any
from pydantic import BaseModel, Field, BeforeValidator

# Helper untuk mengubah ObjectId menjadi string
PyObjectId = Annotated[str, BeforeValidator(str)]

class GlobalModelInfo(BaseModel):
    id: PyObjectId = Field(alias="_id")
    model_name: str
    model_version: str
    last_updated : str