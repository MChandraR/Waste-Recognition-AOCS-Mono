from pydantic import BaseModel
from typing import TypeVar, Generic, Optional

T = TypeVar('T')

class ServiceResult(BaseModel, Generic[T]):
    status : int
    message : str
    data : Optional[T] = None