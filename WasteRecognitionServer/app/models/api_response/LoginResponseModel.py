from pydantic import BaseModel
from typing import Generic, TypeVar

class LoginResponseModel(BaseModel):
    userId : str
    authToken : str
    expiresAt : int 