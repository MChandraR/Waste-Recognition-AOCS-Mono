from pydantic import BaseModel
from typing import Optional

class GlobalModelInfoModel(BaseModel):
    model_name : str
    model_version : str
    accuracy : str
    f1_score : str = "_"
    error_rate : str = "-"
    last_updated : str
    id : Optional[str]