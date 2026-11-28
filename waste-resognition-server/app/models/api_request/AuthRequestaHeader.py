from pydantic import BaseModel

class AuthRequestaHeader(BaseModel):
    authToken : str