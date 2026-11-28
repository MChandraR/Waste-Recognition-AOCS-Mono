from pydantic import BaseModel

class UserResponse(BaseModel):
    id : str 
    username : str
    role : str
    email : str
    is_assigned : bool