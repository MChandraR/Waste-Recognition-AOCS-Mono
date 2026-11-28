from pydantic import BaseModel

class RegisterRequestModel(BaseModel):
    username : str
    password : str 
    role : str
    email : str
    is_assigned : bool