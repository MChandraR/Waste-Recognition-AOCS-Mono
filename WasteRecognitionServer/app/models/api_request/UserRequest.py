from pydantic import BaseModel

class UserRequest(BaseModel):
    id : str 
    username : str
    password : str
    role : str
    email : str
    is_assigned : bool