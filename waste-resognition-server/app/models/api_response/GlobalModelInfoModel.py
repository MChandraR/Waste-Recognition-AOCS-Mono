from pydantic import BaseModel
from typing import Optional


class GlobalModelInfoModel(BaseModel):
    model_name: str = "EfficientNet-B0"
    model_version: str = "1.0.0"
    accuracy: str = "0"
    f1_score: str = "0"
    error_rate: str = "0"
    last_updated: str = "0"
    id: Optional[str] = ""
