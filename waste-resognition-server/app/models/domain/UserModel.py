from pydantic import BaseModel
from typing import Optional

class UserModel(BaseModel):
    id : Optional[str] 
    username : str
    password : str 
    role : str
    email : str
    is_assigned : Optional[bool]