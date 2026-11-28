from pydantic import BaseModel
from typing import Generic, TypeVar, Optional

T = TypeVar('T')

class ResponseBody(BaseModel, Generic[T]):
    status : int
    message : str
    data : Optional[T] = None

