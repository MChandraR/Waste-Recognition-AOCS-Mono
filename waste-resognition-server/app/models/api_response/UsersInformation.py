from pydantic import BaseModel

class UsersInformation(BaseModel):
    total_users: int